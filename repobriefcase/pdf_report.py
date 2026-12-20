from html import escape
from importlib.resources import files
from io import BytesIO

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from .github import Report


FONTS = files("reportlab").joinpath("fonts")
pdfmetrics.registerFont(TTFont("PortfolioSans", str(FONTS.joinpath("Vera.ttf"))))
pdfmetrics.registerFont(TTFont("PortfolioSansBold", str(FONTS.joinpath("VeraBd.ttf"))))


def render_pdf(report: Report) -> bytes:
    output = BytesIO()
    profile = report.profile
    document = SimpleDocTemplate(output, pagesize=A4, title=f"Portfólio de {profile.login}", author="RepoBriefcase")
    styles = getSampleStyleSheet()
    for name in ("Title", "Heading2"):
        styles[name].textColor = HexColor("#185a48")
        styles[name].fontName = "PortfolioSansBold"
    styles["Title"].alignment = TA_LEFT
    styles["BodyText"].fontName = "PortfolioSans"
    styles["BodyText"].spaceAfter = 4

    story = [
        Paragraph("RepoBriefcase", styles["Heading2"]),
        Paragraph(f"Portfólio de {escape(profile.login)}", styles["Title"]),
        Paragraph(f'<a href="{profile.url}" color="#185a48">{profile.url}</a>', styles["BodyText"]),
        Paragraph(f"Repositórios públicos: {profile.public_repos}", styles["BodyText"]),
        Spacer(1, 10),
        Paragraph("Repositórios em destaque", styles["Heading2"]),
    ]
    for repo in report.top_repositories:
        story.append(Paragraph(
            f'<a href="{escape(repo.url(profile))}" color="#185a48">{escape(repo.name)}</a>'
            f" - {repo.stargazers_count} estrelas", styles["BodyText"],
        ))
    if not report.top_repositories:
        story.append(Paragraph("Nenhum repositório próprio encontrado.", styles["BodyText"]))

    story.append(Paragraph("Linguagens mais frequentes", styles["Heading2"]))
    for language, count in report.languages:
        unit = "repositório" if count == 1 else "repositórios"
        story.append(Paragraph(f"{escape(language)} - {count} {unit}", styles["BodyText"]))
    if not report.languages:
        story.append(Paragraph("Nenhuma linguagem principal identificada.", styles["BodyText"]))
    document.build(story)
    return output.getvalue()
