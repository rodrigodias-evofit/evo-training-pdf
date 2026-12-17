import logging
import socket

import pytest
from weasyprint import HTML

from evo_pdf.fetcher import ASSETS, BlockedResource, safe_fetcher

PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
       "+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


@pytest.mark.parametrize("url", [
    "http://exemplo.test/a.png",
    "https://exemplo.test/a.css",
    "HTTP://exemplo.test/a.png",
    "ftp://exemplo.test/a.png",
    "//exemplo.test/a.png",
    "file:///etc/passwd",
    "FILE:///etc/passwd",
    f"file://{ASSETS}/../pyproject.toml",
    f"file://{ASSETS}/%2e%2e/pyproject.toml",
    f"file://{ASSETS}-outra/a.ttf",
    f"file://{ASSETS}",
    f"file://exemplo.test{ASSETS}/fonts/OFL.txt",
])
def test_bloqueia(url):
    with pytest.raises(BlockedResource):
        safe_fetcher(url)


def test_bloqueia_atalho_que_sai_de_assets(tmp_path, monkeypatch):
    monkeypatch.setattr("evo_pdf.fetcher.ASSETS", tmp_path.resolve())
    (tmp_path / "atalho").symlink_to("/etc/passwd")
    with pytest.raises(BlockedResource):
        safe_fetcher((tmp_path / "atalho").as_uri())


def test_aceita_data():
    assert safe_fetcher(PNG).read().startswith(b"\x89PNG")


def test_aceita_arquivo_de_assets():
    path = ASSETS / "fonts" / "OFL.txt"
    assert safe_fetcher(path.as_uri()).read() == path.read_bytes()


def test_mensagem_nao_leva_o_endereco():
    with pytest.raises(BlockedResource) as erro:
        safe_fetcher("http://exemplo.test/texto-do-corpo")
    assert "texto-do-corpo" not in str(erro.value)


def test_render_bloqueia_sem_tentar_conexao(monkeypatch, caplog):
    chamadas = []

    def proibido(*args, **kwargs):
        chamadas.append(args)
        raise AssertionError("o serviço tentou usar a rede")

    for nome in ("getaddrinfo", "gethostbyname", "create_connection"):
        monkeypatch.setattr(socket, nome, proibido)
    html = """<link rel="stylesheet" href="https://exemplo.test/a.css">
      <style>@import url(http://exemplo.test/b.css); p { background: url(http://exemplo.test/c.png) }</style>
      <img src="http://exemplo.test/x.png"><p>texto</p>"""
    with caplog.at_level(logging.WARNING, logger="weasyprint"):
        doc = HTML(string=html, url_fetcher=safe_fetcher).render()
    assert len(doc.pages) == 1
    assert chamadas == []
    bloqueios = [r.getMessage() for r in caplog.records if "BlockedResource: recurso bloqueado" in r.getMessage()]
    for nome in ("a.css", "b.css", "c.png", "x.png"):
        assert any(nome in m for m in bloqueios), nome
