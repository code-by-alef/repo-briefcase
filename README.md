# RepoBriefcase

[![CI](https://github.com/code-by-alef/repo-briefcase/actions/workflows/ci.yml/badge.svg)](https://github.com/code-by-alef/repo-briefcase/actions/workflows/ci.yml)
[Português](#português) · [English](#english)

![Relatório do RepoBriefcase com dados fictícios / RepoBriefcase report with synthetic data](docs/preview.png)

## Português

Revise um portfólio público do GitHub em uma página local. Em **Perfil**, informe o nome de usuário ou cole o link do perfil. Confira a quantidade de repositórios públicos, os três repositórios sem fork com mais estrelas e as linguagens principais mais frequentes. Baixe o relatório exibido em **PDF** ou **Markdown**, sem outra consulta ao GitHub.

Selecione **Projeto** quando souber o nome ou o link de um repositório. A busca por nome exibe até dez resultados públicos com o respectivo dono. Use **Ver perfil** para abrir o relatório de um deles. [Busca de repositórios do GitHub](https://docs.github.com/en/rest/search/search#search-repositories)

### Executar no Windows

Baixe ou clone a pasta completa do projeto. Com **Python 3.11 ou superior** instalado, dê dois cliques em **`RepoBriefcase.bat`**. Na primeira abertura, ele instala as dependências em `.venv/launcher`. O navegador abre após a inicialização, e o endereço local também aparece na janela do lançador. Pressione `Ctrl+C` nessa janela para encerrar. A instalação inicial e as consultas ao GitHub precisam de acesso à internet.

Para desenvolvimento, você também pode iniciar pelo PowerShell, na raiz do projeto.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn repobriefcase.app:app --host 127.0.0.1
```

Abra [a página local](http://127.0.0.1:8000/) e consulte um nome de usuário, como `octocat`. Com a aplicação em execução, a consulta precisa de acesso à Internet. Para Linux ou macOS, use `.venv/bin/python` no lugar do executável da venv do Windows.

O total público vem do perfil do GitHub e pode incluir forks. As linguagens contam quantos repositórios sem fork usam cada linguagem como principal. O relatório percorre toda a listagem e informa quando um erro impede concluir a consulta. Empates são ordenados pelo nome. O servidor usa FastAPI e Jinja2. A consulta usa a [API REST pública do GitHub](https://docs.github.com/en/rest/repos/repos#list-repositories-for-a-user), que tem [limites para requisições sem autenticação](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api).

### Testar

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Os testes usam respostas simuladas para verificar paginação, forks, perfis vazios, falhas, interpretação de links, busca de projetos e exportação.
No Windows, execute `RepoBriefcase.bat --check` para validar que o lançador inicia o servidor e serve a página sem abrir o navegador.

Código distribuído sob a [licença MIT](LICENSE).

## English

Review a public GitHub portfolio on a local page. In **Perfil**, enter a username or paste a profile URL. See the public repository count, the three most-starred repositories that are not forks, and the most frequent primary languages. Download the current report as **PDF** or **Markdown** without another GitHub request.

Select **Projeto** to look up a repository by name or URL. Name searches show up to ten public results and their owners. Use **Ver perfil** to view an owner's report. [GitHub repository search](https://docs.github.com/en/rest/search/search#search-repositories)

### Run on Windows

Download or clone the complete project folder. With **Python 3.11 or later** installed, double-click **`RepoBriefcase.bat`**. On the first run, it installs the dependencies in `.venv/launcher`. The browser opens after startup, and the launcher window also shows the local address. Press `Ctrl+C` in that window to stop the application. First-time setup and GitHub lookups need an Internet connection.

For development, you can also run these PowerShell commands from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn repobriefcase.app:app --host 127.0.0.1
```

Open [the local page](http://127.0.0.1:8000/) and look up a username such as `octocat`. Live lookups require an Internet connection. On Linux or macOS, use `.venv/bin/python` in place of the Windows virtual environment executable.

GitHub supplies the public repository count, which can include forks. Each language count is the number of non-fork repositories that use it as their primary language. The report fetches the entire listing and shows an error if a lookup cannot finish. Ties are ordered by name. The server uses FastAPI and Jinja2. The [public GitHub REST API](https://docs.github.com/en/rest/repos/repos#list-repositories-for-a-user) applies [limits to unauthenticated requests](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api).

### Test

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests use simulated responses to verify pagination, forks, empty profiles, errors, URL parsing, repository search and exports.
On Windows, run `RepoBriefcase.bat --check` to verify that the launcher starts the server and serves the page without opening the browser.

Source code is distributed under the [MIT License](LICENSE).
