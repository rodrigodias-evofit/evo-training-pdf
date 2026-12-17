import pytest

from evo_pdf.escape import esc


def test_escapa_marcacao():
    assert esc("<script>alert(1)</script>") == "&lt;script&gt;alert(1)&lt;/script&gt;"


def test_escapa_e_comercial():
    assert esc("A & B") == "A &amp; B"
    assert esc("&lt;") == "&amp;lt;"


@pytest.mark.parametrize("texto", ['"x"', "'x'"])
def test_escapa_aspas(texto):
    assert not set(esc(texto)) & {'"', "'"}


def test_mantem_acento():
    assert esc("Força 5×5 · 72%") == "Força 5×5 · 72%"
