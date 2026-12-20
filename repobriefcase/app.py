import base64
import html
import re
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .github import Report, ReportError, collect_report


HERE = Path(__file__).resolve().parent
app = FastAPI(title="RepoBriefcase", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")


def github_client():
    with httpx.Client(
        timeout=8,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "RepoBriefcase"},
    ) as client:
        yield client


def markdown_text(value: str) -> str:
    return re.sub(r"([\\`*_\[\]])", r"\\\1", html.escape(" ".join(value.split()), quote=False))


def render_markdown(report: Report) -> str:
    profile = report.profile
    lines = [
        f"# Portfólio de {profile.login}", "", f"[Perfil no GitHub]({profile.url})", "",
        f"Repositórios públicos: {profile.public_repos}", "", "## Repositórios em destaque", "",
    ]
    lines.extend(
        f"- [{markdown_text(repo.name)}]({repo.url(profile)}) · {repo.stargazers_count} estrelas"
        for repo in report.top_repositories
    )
    if not report.top_repositories:
        lines.append("Nenhum repositório próprio encontrado.")
    lines.extend(["", "## Linguagens mais frequentes", ""])
    lines.extend(f"- {markdown_text(language)} · {count}" for language, count in report.languages)
    if not report.languages:
        lines.append("Nenhuma linguagem principal identificada.")
    return "\n".join([*lines, ""])


@app.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    client: Annotated[httpx.Client, Depends(github_client)],
    username: str | None = None,
):
    context = {"username": (username or "").strip()}
    status_code = 200
    if username is not None:
        try:
            report = collect_report(client, context["username"])
        except ReportError as error:
            context["error"] = str(error)
            status_code = error.status_code
        else:
            encoded = base64.b64encode(render_markdown(report).encode("utf-8")).decode("ascii")
            context.update(report=report, markdown_url=f"data:text/markdown;charset=utf-8;base64,{encoded}")
    return templates.TemplateResponse(request, "index.html", context, status_code=status_code)
