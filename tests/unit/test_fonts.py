import io

from pypdf import PdfReader
from weasyprint import HTML

from evo_pdf.css import FONT_FACES, font_face_css
from evo_pdf.fetcher import ASSETS, safe_fetcher

FONTS = ASSETS / "fonts"


def fonts_in_pdf(html: str) -> dict[str, bool]:
    """Nome de cada fonte do PDF e se ela tem programa embutido."""
    pdf = HTML(string=html, url_fetcher=safe_fetcher).write_pdf()
    found = {}
    for page in PdfReader(io.BytesIO(pdf)).pages:
        for ref in page["/Resources"]["/Font"].values():
            font = ref.get_object()
            for item in font.get("/DescendantFonts", [font]):
                descriptor = item.get_object().get("/FontDescriptor", {})
                descriptor = descriptor.get_object() if hasattr(descriptor, "get_object") else descriptor
                found[font["/BaseFont"]] = "/FontFile2" in descriptor or "/FontFile3" in descriptor
    return found


def test_toda_fonte_usada_esta_embutida():
    textos = "".join(
        f"<p style=\"font-family:'{family}';font-weight:{weight}\">Força e Condição {weight}</p>"
        for family, weight, _ in FONT_FACES
    )
    html = f"<style>{font_face_css()}</style>{textos}<p style=\"font-family:'DejaVu Sans'\">▶</p>"
    found = fonts_in_pdf(html)
    assert all(found.values()), found
    names = [name.replace("-", "").replace(" ", "") for name in found]
    # Uma fonte por peso, e nenhuma troca por outra família.
    assert sum("Oswald" in n for n in names) == 3, found
    assert sum("Barlow" in n for n in names) == 3, found
    assert sum("DejaVu" in n for n in names) == 1, found
    assert len(names) == 7, found


def test_arquivos_de_fonte_e_licenca_existem():
    assert {p.name for p in FONTS.glob("*.ttf")} == {name for _, _, name in FONT_FACES}
    licenca = (FONTS / "OFL.txt").read_text(encoding="utf-8")
    assert "SIL OPEN FONT LICENSE Version 1.1" in licenca
    assert "The Oswald Project Authors" in licenca and "The Barlow Project Authors" in licenca
    origem = (FONTS / "SOURCE.md").read_text(encoding="utf-8")
    for _, _, name in FONT_FACES:
        assert name in origem
