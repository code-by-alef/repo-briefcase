import base64
import re
import unittest

import httpx

from repobriefcase.app import app, github_client


def repo(name, stars, language, fork=False):
    return {"name": name, "stargazers_count": stars, "language": language, "fork": fork}


class ReportTests(unittest.IsolatedAsyncioTestCase):
    async def portal(self, responses, username="example-dev", mode="profile"):
        seen = []

        def mock(request):
            seen.append(str(request.url))
            response = responses[len(seen) - 1]
            if isinstance(response, Exception):
                raise response
            return response

        def mock_client():
            with httpx.Client(transport=httpx.MockTransport(mock)) as client:
                yield client

        app.dependency_overrides[github_client] = mock_client
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://local") as client:
                params = {} if username is None else {"username": username, "mode": mode}
                result = await client.get("/", params=params)
        finally:
            del app.dependency_overrides[github_client]
        return result, seen

    @staticmethod
    def profile(count):
        return httpx.Response(200, json={"login": "example-dev", "public_repos": count})

    def markdown(self, response):
        match = re.search(r'data:text/markdown;charset=utf-8;base64,([^\"]+)', response.text)
        self.assertIsNotNone(match)
        return base64.b64decode(match.group(1)).decode("utf-8")

    async def test_report_aggregates_all_pages_and_exports_same_snapshot(self):
        second = "https://api.github.com/users/example-dev/repos?per_page=100&page=2"
        first_page = httpx.Response(200, headers={"Link": f'<{second}>; rel="next"'}, json=[
            repo("copied", 200, "Fork language", True), repo("alpha", 5, "Python"),
            repo("plain", 2, None), repo("older", 1, "Rust"),
        ])
        last_page = httpx.Response(200, json=[repo("zeta", 7, "TypeScript"), repo("beta", 5, "Python")])
        response, seen = await self.portal([self.profile(6), first_page, last_page])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(seen, [
            "https://api.github.com/users/example-dev",
            "https://api.github.com/users/example-dev/repos?per_page=100", second,
        ])
        self.assertIn('download="example-dev-portfolio.md"', response.text)
        self.assertIn('download="example-dev-portfolio.pdf"', response.text)
        pdf = re.search(r'data:application/pdf;base64,([^"]+)', response.text)
        self.assertIsNotNone(pdf)
        self.assertTrue(base64.b64decode(pdf.group(1)).startswith(b"%PDF-"))
        markdown = self.markdown(response)
        self.assertIn("Repositórios públicos: 6", markdown)
        self.assertIn("Python · 2", markdown)
        self.assertIn("Rust · 1", markdown)
        for output in (response.text, markdown):
            self.assertLess(output.index("/zeta"), output.index("/alpha"))
            self.assertLess(output.index("/alpha"), output.index("/beta"))
            self.assertNotIn("copied", output)
            self.assertNotIn("Fork language", output)
            self.assertNotIn("/plain", output)

    async def test_empty_and_fork_only_profiles_keep_public_count(self):
        for items in ([], [repo("copied", 4, "Python", True)]):
            result, _ = await self.portal([self.profile(len(items)), httpx.Response(200, json=items)])
            self.assertEqual(result.status_code, 200)
            self.assertIn("Nenhum repositório próprio encontrado", result.text)
            self.assertIn("Nenhuma linguagem principal identificada", self.markdown(result))
            self.assertIn(f"Repositórios públicos: {len(items)}", self.markdown(result))

    async def test_errors_are_distinct_and_omit_download(self):
        cases = [
            (httpx.Response(404), 404, "Perfil público não encontrado"),
            (httpx.ConnectError("offline"), 503, "Falha de conexão"),
            (httpx.Response(403, headers={"x-ratelimit-remaining": "0"}), 429, "Limite de consultas"),
            (httpx.Response(429), 429, "Limite de consultas"),
            (httpx.Response(200, json={"public_repos": 1}), 502, "dados inválidos"),
        ]
        for upstream, status, message in cases:
            with self.subTest(status=status):
                result, _ = await self.portal([upstream])
                self.assertEqual(result.status_code, status)
                self.assertIn(message, result.text)
                self.assertNotIn("data:text/markdown", result.text)

    async def test_page_failure_and_foreign_pagination_omit_partial_report(self):
        for next_link in ("https://api.github.com/users/example-dev/repos?page=2", "https://other.example/page"):
            page = httpx.Response(200, headers={"Link": f'<{next_link}>; rel="next"'}, json=[
                repo("partial-result", 12, "Python"),
            ])
            result, seen = await self.portal([self.profile(2), page, httpx.Response(503)])
            self.assertEqual(result.status_code, 502)
            self.assertNotIn("partial-result", result.text)
            self.assertNotIn("data:text/markdown", result.text)
            self.assertFalse(any("other.example" in address for address in seen))

    async def test_initial_and_invalid_input_make_no_api_calls(self):
        response, seen = await self.portal([], username=None)
        self.assertEqual((response.status_code, seen), (200, []))
        response, seen = await self.portal([], username="https://not-a-login.example")
        self.assertEqual((response.status_code, seen), (400, []))

    async def test_profile_url_queries_the_username_at_the_fixed_api_host(self):
        result, seen = await self.portal(
            [self.profile(0), httpx.Response(200, json=[])],
            username="https://github.com/example-dev/?tab=repositories#readme",
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(seen[0], "https://api.github.com/users/example-dev")

    async def test_project_name_shows_owners_for_ambiguous_results(self):
        items = [repo("file-sort", 12, "Python") | {"owner": {"login": owner}}
                 for owner in ("example-dev", "other-dev")]
        result, seen = await self.portal(
            [httpx.Response(200, json={"items": items})], username="file-sort", mode="project",
        )
        self.assertEqual(result.status_code, 200)
        url = httpx.URL(seen[0])
        self.assertEqual(url.path, "/search/repositories")
        self.assertEqual(url.params["q"], '"file-sort" in:name is:public')
        self.assertIn('href="/?username=other-dev"', result.text)
        self.assertIn('href="https://github.com/example-dev/file-sort"', result.text)

    async def test_project_url_performs_an_exact_lookup(self):
        project = repo("file-sort", 12, None) | {"owner": {"login": "example-dev"}}
        result, seen = await self.portal([httpx.Response(200, json=project)],
                                         username="github.com/example-dev/file-sort", mode="project")
        self.assertEqual((result.status_code, seen), (200, ["https://api.github.com/repos/example-dev/file-sort"]))
        self.assertIn("Ver perfil de example-dev", result.text)

    async def test_links_from_other_domains_do_not_trigger_network_requests(self):
        for mode in ("profile", "project"):
            for url in ("https://github.com.example.org/example-dev", "https://github.com@other.example/example-dev"):
                result, seen = await self.portal([], username=url, mode=mode)
                self.assertEqual((result.status_code, seen), (400, []))
