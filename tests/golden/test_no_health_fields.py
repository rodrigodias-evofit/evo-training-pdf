import copy
import json
import re

import pytest
from conftest import EXAMPLES, example, page_texts, pdf_of, post_week

FIELDS = ("injury", "lesao", "measure", "meal", "photo", "consent", "health")
TERMS = re.compile(r"injur|les[aã]o|les[oõ]es|\bdor\b|measure|medida|meal|refei[cç]|photo|\bfotos?\b|consent|autoriza|health|sa[uú]de", re.I)
FULL = example("week-full")


def object_paths(node, path=()):
    """Um caminho por nível: só o primeiro item de cada lista."""
    if isinstance(node, dict):
        yield path
        for key, value in node.items():
            yield from object_paths(value, (*path, key))
    elif isinstance(node, list) and node:
        yield from object_paths(node[0], (*path, 0))


PATHS = list(object_paths(FULL))


def test_a_lista_cobre_todos_os_niveis():
    assert len(PATHS) == 12


@pytest.mark.parametrize("path", PATHS, ids=lambda p: ".".join(map(str, p)) or "raiz")
@pytest.mark.parametrize("field", FIELDS)
def test_campo_de_saude_e_recusado_em_todo_nivel(client, path, field):
    payload = copy.deepcopy(FULL)
    target = payload
    for part in path:
        target = target[part]
    target[field] = "joelho"
    r = post_week(client, payload)
    assert (r.status_code, r.json()) == (422, {"code": "INVALID_PAYLOAD"})


def test_contrato_e_exemplos_nao_falam_de_saude():
    files = [EXAMPLES.parent / "pdf-render.v1.schema.json", *EXAMPLES.glob("week-*.json")]
    assert len(files) == 6
    for file in files:
        # `ensure_ascii=False` mostra o texto como a pessoa o lê.
        assert TERMS.findall(json.dumps(json.loads(file.read_text(encoding="utf-8")), ensure_ascii=False)) == [], file.name


def test_pdf_nao_fala_de_saude(client):
    result = post_week(client, example("week-full")).json()
    assert TERMS.findall(" ".join(page_texts(pdf_of(result)))) == []
