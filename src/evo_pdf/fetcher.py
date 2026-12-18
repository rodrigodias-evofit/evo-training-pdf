"""Busca de recursos sem rede (RF-7.6): só `data:` e arquivos dentro de `assets/`."""
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import unquote, urlsplit

from weasyprint.urls import URLFetcher, URLFetcherResponse

ASSETS = (Path(__file__).resolve().parents[2] / "assets").resolve()


class BlockedResource(Exception):
    pass


class SafeFetcher(URLFetcher):
    """O WeasyPrint 70.0 não tem mais `default_url_fetcher` e exige uma instância de `URLFetcher`."""

    def __init__(self) -> None:
        super().__init__(allowed_protocols={"data", "file"}, allow_redirects=False)

    def fetch(self, url: str, headers: Mapping[str, str] | None = None) -> URLFetcherResponse:
        if url.startswith("data:"):
            return super().fetch(url, headers)
        if url.startswith("file:///"):
            path = Path(unquote(urlsplit(url).path)).resolve()
            if ASSETS in path.parents:
                # O endereço é refeito a partir do caminho conferido: o que se confere é o que se abre.
                return super().fetch(path.as_uri(), headers)
        # A mensagem leva só o esquema: o endereço pode conter texto do corpo do pedido.
        raise BlockedResource(f"recurso bloqueado: {url.partition(':')[0][:10]}")


safe_fetcher = SafeFetcher()
