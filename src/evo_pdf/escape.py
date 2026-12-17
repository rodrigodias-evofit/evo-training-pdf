import html


def esc(value: str) -> str:
    """Único ponto de escape. Toda string vinda do contrato passa por aqui antes de entrar em HTML."""
    return html.escape(value, quote=True)
