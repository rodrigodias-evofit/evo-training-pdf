"""Texto do pedido nunca vira marcação, e o desenho nunca busca nada na rede."""
import copy
import logging
import socket
from html.parser import HTMLParser

import pytest
from conftest import example, page_texts, pdf_of, post_week

from evo_pdf import render
from evo_pdf.schemas import WeekPayload
from evo_pdf.theme import evaluate_theme

# Cabe no menor campo do contrato, de 40 letras. Fecha atributo e elemento, e tenta buscar uma imagem.
ATTACK = "\"'><script>1</script><img src=http://e>"
# Campos com formato fechado pelo contrato: nenhum aceita `<`, `"` ou `'`.
CLOSED = {"schema_version", "request_id", "kind", "locale", "file_name", "video_base_url", "accent_hex", "video_query"}
FULL = example("week-full")


def text_paths(node, path=()):
    """Todo texto livre do exemplo completo, um por campo do contrato."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key not in CLOSED:
                yield from text_paths(value, (*path, key))
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from text_paths(value, (*path, i))
    elif isinstance(node, str):
        yield path


FIELDS = {}
for _path in text_paths(FULL):
    FIELDS.setdefault(tuple("*" if isinstance(p, int) else p for p in _path), _path)


def replaced(payload: dict, path: tuple, value: str) -> dict:
    payload = copy.deepcopy(payload)
    target = payload
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = value
    return payload


def build(payload: dict) -> str:
    model = WeekPayload.model_validate(payload)
    return render.build_html(model, evaluate_theme(model.theme.accent_hex))[0]


class Tags(HTMLParser):
    def __init__(self, html: str) -> None:
        super().__init__()
        self.found, self.names = [], []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.found.append((tag, [name for name, _ in attrs if name != "class"]))
        self.names.append(tag)


def test_o_exemplo_completo_preenche_todos_os_campos_de_texto():
    assert len(ATTACK) <= 40
    assert len(FIELDS) == 27, sorted(FIELDS)


@pytest.mark.parametrize("path", FIELDS.values(), ids=[".".join(f) for f in FIELDS])
def test_cada_campo_passa_pelo_escape(path):
    html = build(replaced(FULL, path, ATTACK))
    assert "<script" not in html and "<img" not in html
    assert "&quot;&#x27;&gt;&lt;script&gt;1&lt;/script&gt;&lt;img src=http://e&gt;" in html
    # A estrutura é a mesma de um texto comum do mesmo tamanho: nenhum elemento e nenhum atributo a mais.
    assert Tags(html).found == Tags(build(replaced(FULL, path, "x" * len(ATTACK)))).found


@pytest.fixture
def no_network(monkeypatch):
    calls = []
    for name in ("getaddrinfo", "gethostbyname", "create_connection"):
        monkeypatch.setattr(socket, name, lambda *args, **kwargs: calls.append(args))
    return calls


def test_exemplo_com_marcacao_sai_como_texto_e_sem_rede(client, no_network, caplog):
    payload = example("week-injection")
    with caplog.at_level(logging.DEBUG):
        result = post_week(client, payload).json()
    assert result["status"] == "ok", result["qa"]["problems"]
    texts = page_texts(pdf_of(result))
    # Sem espaços: o nome longo quebra a linha na capa.
    assert "".join(payload["cover"]["athlete_name"].split()) in "".join(texts[0].split())
    for text in texts:
        assert "Equipe <script>alert(1)</script> &amp; Exemplo" in text
    for row in payload["days"][0]["pages"][0]["blocks"][1]["rows"]:
        assert row["name"] in texts[2]
    assert no_network == []
    assert "BlockedResource" not in caplog.text and "exemplo.test" not in caplog.text


def test_todos_os_campos_atacados_de_uma_vez(client, no_network, caplog):
    payload = FULL
    for path in FIELDS.values():
        payload = replaced(payload, path, ATTACK)
    with caplog.at_level(logging.DEBUG):
        result = post_week(client, payload).json()
    assert result["status"] == "ok", result["qa"]["problems"]
    drawn = "".join("".join(page_texts(pdf_of(result))).split()).upper()
    # A equipe sai também no rodapé das 10 páginas; a data de referência e os outros, uma vez cada.
    assert drawn.count("".join(ATTACK.split()).upper()) >= len(FIELDS)
    assert no_network == []
    assert "BlockedResource" not in caplog.text
