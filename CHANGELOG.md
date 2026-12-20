# Changelog

## [Unreleased]

### Added

- Local FastAPI page for reviewing public GitHub portfolios by username or profile URL.
- Public repository search by name or URL with links to owner reports.
- Portfolio summaries with public repository counts, highlighted projects and primary languages.
- PDF and Markdown exports of the displayed report.
- Mocked API tests for pagination, empty results, failures and downloads, with Windows and Ubuntu CI.

### Security

- Require Python 3.11 or later to use the patched Pillow version included in the PDF dependency set.
