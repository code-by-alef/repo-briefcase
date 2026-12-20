import re
from collections import Counter
from dataclasses import dataclass
from typing import Annotated
from urllib.parse import quote, urlencode, urlsplit

import httpx
from pydantic import BaseModel, Field, StringConstraints, TypeAdapter


GITHUB_API = "https://api.github.com"
LOGIN_PATTERN = r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$"
Login = Annotated[str, StringConstraints(pattern=LOGIN_PATTERN)]
Count = Annotated[int, Field(ge=0, strict=True)]


class Profile(BaseModel):
    login: Login
    public_repos: Count

    @property
    def url(self) -> str:
        return f"https://github.com/{self.login}"


class Repository(BaseModel):
    name: str
    fork: bool
    stargazers_count: Count
    language: str | None

    def url(self, profile: Profile) -> str:
        return f"{profile.url}/{quote(self.name, safe='')}"


REPOSITORIES = TypeAdapter(list[Repository])


class RepositoryOwner(BaseModel):
    login: Login


class SearchRepository(Repository):
    owner: RepositoryOwner

    @property
    def project_url(self) -> str:
        return f"https://github.com/{self.owner.login}/{quote(self.name, safe='')}"


class ProjectSearch(BaseModel):
    items: list[SearchRepository]
    incomplete_results: bool = False


@dataclass(frozen=True)
class Report:
    profile: Profile
    top_repositories: list[Repository]
    languages: list[tuple[str, int]]


class ReportError(Exception):
    def __init__(self, message: str, status_code: int):
        super().__init__(message)
        self.status_code = status_code


def get_json(client: httpx.Client, url: str, *, missing: str | None = None):
    try:
        response = client.get(url)
    except httpx.RequestError as error:
        raise ReportError("Falha de conexão com o GitHub. Tente novamente.", 503) from error

    if missing and response.status_code == 404:
        raise ReportError(missing, 404)
    if response.status_code == 429 or (
        response.status_code == 403 and (
            response.headers.get("x-ratelimit-remaining") == "0"
            or "retry-after" in response.headers
            or "rate limit" in response.text.casefold()
        )
    ):
        raise ReportError("Limite de consultas do GitHub atingido. Aguarde e tente novamente.", 429)
    if not response.is_success:
        raise ReportError("Não foi possível concluir o relatório. O GitHub retornou um erro.", 502)
    try:
        return response.json(), response.links.get("next", {}).get("url")
    except ValueError as error:
        raise ReportError("O GitHub retornou dados inválidos.", 502) from error


def github_path(value: str) -> list[str] | None:
    if value.lower().startswith(("github.com/", "www.github.com/")):
        value = f"https://{value}"
    if "://" not in value:
        return None
    try:
        link = urlsplit(value)
    except ValueError as error:
        raise ReportError("Informe um link válido do GitHub.", 400) from error
    if link.scheme not in {"http", "https"} or link.netloc.lower() not in {"github.com", "www.github.com"}:
        raise ReportError("Informe um link válido do GitHub.", 400)
    return link.path.strip("/").split("/")


def valid_login(value: str) -> bool:
    return re.fullmatch(LOGIN_PATTERN, value, re.ASCII) is not None and "--" not in value


def profile_login(value: str) -> str:
    parts = github_path(value)
    if parts is not None and len(parts) == 1 and valid_login(parts[0]):
        return parts[0]
    if parts is None and valid_login(value):
        return value
    raise ReportError("Informe um nome de usuário ou um link de perfil válido do GitHub.", 400)


def search_projects(client: httpx.Client, value: str) -> ProjectSearch:
    parts = github_path(value)
    try:
        if parts is not None:
            if len(parts) != 2 or not valid_login(parts[0]) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", parts[1]) or parts[1] in {".", ".."}:
                raise ReportError("Informe um link de repositório no formato github.com/dono/projeto.", 400)
            owner, name = parts
            data, _ = get_json(client, f"{GITHUB_API}/repos/{owner}/{quote(name, safe='')}", missing="Repositório público não encontrado.")
            return ProjectSearch(items=[SearchRepository.model_validate(data)])
        if not re.fullmatch(r"[A-Za-z0-9_. -]{1,100}", value) or not re.search(r"[A-Za-z0-9]", value):
            raise ReportError("Informe o nome do projeto ou um link de repositório do GitHub.", 400)
        params = urlencode({"q": f'"{value}" in:name is:public', "per_page": 10})
        data, _ = get_json(client, f"{GITHUB_API}/search/repositories?{params}")
        return ProjectSearch.model_validate(data)
    except ValueError as error:
        raise ReportError("O GitHub retornou dados inválidos para a busca de projetos.", 502) from error


def collect_report(client: httpx.Client, username: str) -> Report:
    username = profile_login(username)

    try:
        data, _ = get_json(client, f"{GITHUB_API}/users/{username}", missing="Perfil público não encontrado.")
        profile = Profile.model_validate(data)
        page = f"{GITHUB_API}/users/{profile.login}/repos?per_page=100"
        seen_pages = set()
        repositories = []
        while page:
            url = httpx.URL(page)
            origin = (url.scheme, url.host, url.port)
            if origin != ("https", "api.github.com", None) or url.userinfo or url in seen_pages:
                raise ReportError("A paginação do GitHub retornou um endereço inválido.", 502)
            seen_pages.add(url)
            data, page = get_json(client, str(url))
            repositories.extend(repo for repo in REPOSITORIES.validate_python(data) if not repo.fork)
    except (ValueError, httpx.InvalidURL) as error:
        raise ReportError("O GitHub retornou dados inválidos para o relatório.", 502) from error

    repositories.sort(key=lambda repo: (-repo.stargazers_count, repo.name.casefold(), repo.name))
    counts = Counter(repo.language for repo in repositories if repo.language)
    languages = sorted(counts.items(), key=lambda item: (-item[1], item[0].casefold(), item[0]))
    return Report(profile, repositories[:3], languages)
