import io

from conftest import example, page_texts, pdf_of, post_week
from pypdf import PdfReader


def embedded(pdf: bytes) -> dict[str, bool]:
    """Nome de cada fonte do PDF e se ela tem programa embutido."""
    found = {}
    for page in PdfReader(io.BytesIO(pdf)).pages:
        for ref in page["/Resources"]["/Font"].values():
            font = ref.get_object()
            for item in font.get("/DescendantFonts", [font]):
                descriptor = item.get_object()["/FontDescriptor"].get_object()
                found[font["/BaseFont"]] = "/FontFile2" in descriptor or "/FontFile3" in descriptor
    return found


def test_toda_fonte_do_pdf_esta_embutida(client):
    pdf = pdf_of(post_week(client, example("week-ok")).json())
    fonts = embedded(pdf)
    assert all(fonts.values()), fonts
    families = {family for name in fonts for family in ("Oswald", "Barlow", "DejaVu") if family in name}
    assert families == {"Oswald", "Barlow", "DejaVu"}, fonts
    # Nenhuma fonte fora das três: uma troca pela fonte do sistema apareceria aqui.
    assert all(any(family in name for family in families) for name in fonts), fonts
    assert "▶ Abrir vídeo" in page_texts(pdf)[2]
