"""O JSON Schema é a fonte do contrato. Todo caso daqui passa pelos dois lados: o esquema e os modelos Pydantic."""
import copy
import json
import re

import pytest
from conftest import EXAMPLES, example, post_week, post_wod, signed_headers, ROUTES
from pydantic import TypeAdapter, ValidationError

from evo_pdf import schemas
from evo_pdf.schemas import Payload, QaReport

SCHEMA_TEXT = (EXAMPLES.parent / "pdf-render.v1.schema.json").read_text(encoding="utf-8")
SCHEMA = json.loads(SCHEMA_TEXT)
WEEK, WOD = SCHEMA["$defs"]["week"], SCHEMA["$defs"]["wod"]
MODEL = TypeAdapter(Payload)
TYPES = {"object": dict, "array": list, "string": str, "null": type(None)}


def has_type(value, name: str) -> bool:
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, bool) if name == "boolean" else isinstance(value, TYPES[name])


def schema_accepts(value, schema: dict = SCHEMA) -> bool:
    """Só as palavras que o contrato usa. Palavra nova derruba o teste em vez de passar sem conferência."""
    ok = True
    for word, rule in schema.items():
        match word:
            case "$schema" | "$id" | "$defs":
                pass
            case "$ref":
                ok &= schema_accepts(value, SCHEMA["$defs"][rule.removeprefix("#/$defs/")])
            case "oneOf":
                ok &= sum(schema_accepts(value, branch) for branch in rule) == 1
            case "enum":
                ok &= value in rule
            case "const":
                ok &= type(value) is type(rule) and value == rule
            case "type":
                ok &= any(has_type(value, name) for name in ([rule] if isinstance(rule, str) else rule))
            case "required":
                ok &= not isinstance(value, dict) or set(rule) <= set(value)
            case "additionalProperties":
                assert rule is False
                ok &= not isinstance(value, dict) or set(value) <= set(schema["properties"])
            case "properties":
                ok &= not isinstance(value, dict) or all(schema_accepts(value[k], s) for k, s in rule.items() if k in value)
            case "items":
                ok &= not isinstance(value, list) or all(schema_accepts(item, rule) for item in value)
            case "minItems":
                ok &= not isinstance(value, list) or len(value) >= rule
            case "maxItems":
                ok &= not isinstance(value, list) or len(value) <= rule
            case "minLength":
                ok &= not isinstance(value, str) or len(value) >= rule
            case "maxLength":
                ok &= not isinstance(value, str) or len(value) <= rule
            case "pattern":
                ok &= not isinstance(value, str) or re.search(rule.removesuffix("$") + r"\Z", value) is not None
            case "minimum":
                ok &= not has_type(value, "integer") or value >= rule
            case "maximum":
                ok &= not has_type(value, "integer") or value <= rule
            case _:
                raise AssertionError(f"palavra sem conferência: {word}")
    return bool(ok)


def model_accepts(payload) -> bool:
    try:
        MODEL.validate_json(json.dumps(payload))
        return True
    except ValidationError:
        return False


def changed(path: str, value, source: str = "week-full") -> dict:
    """O exemplo completo com um campo trocado. `path` usa pontos; número é posição na lista."""
    payload = example(source)
    *parents, last = [int(p) if p.isdigit() else p for p in path.split(".")]
    target = payload
    for part in parents:
        target = target[part]
    target[last] = value
    return payload


def objects(schema: dict = SCHEMA):
    if isinstance(schema, dict):
        if "properties" in schema:
            yield schema
        for child in schema.values():
            yield from objects(child)


BLOCK = "days.0.pages.0.blocks.1"
ROW = f"{BLOCK}.rows.0"
FULL = example("week-full")
PAGE = FULL["days"][0]["pages"][0]
A_ROW = PAGE["blocks"][1]["rows"][0]

# (campo, maior valor aceito, primeiro valor recusado)
LIMITS = [
    ("request_id", "r" * 64, "r" * 65),
    ("file_name", "a" * 80 + ".pdf", "a" * 81 + ".pdf"),
    ("video_base_url", "https://" + "a" * 200, "https://" + "a" * 201),
    ("expected.pages", 20, 21),
    ("expected.links", 400, 401),
    ("theme.team_name", "x" * 80, "x" * 81),
    ("cover.kicker", "x" * 80, "x" * 81),
    ("cover.title", "x" * 80, "x" * 81),
    ("cover.athlete_name", "ã" * 80, "ã" * 81),
    ("cover.period_label", "x" * 80, "x" * 81),
    ("index_page.summary", "x" * 200, "x" * 201),
    ("index_page.cards", [{"title": "a", "text": "b"}] * 4, [{"title": "a", "text": "b"}] * 5),
    ("index_page.cards.0.title", "x" * 80, "x" * 81),
    ("index_page.cards.0.text", "x" * 200, "x" * 201),
    ("index_page.changes", ["x" * 200] * 6, ["x"] * 7),
    ("index_page.changes.0", "x" * 200, "x" * 201),
    ("days", [FULL["days"][0]] * 7, [FULL["days"][0]] * 8),
    ("days.0.label", "x" * 80, "x" * 81),
    ("days.0.title", "x" * 80, "x" * 81),
    ("days.0.note", "x" * 200, "x" * 201),
    ("days.0.pages", [PAGE] * 3, [PAGE] * 4),
    ("days.0.pages.0.part_label", "x" * 80, "x" * 81),
    ("days.0.pages.0.blocks", [PAGE["blocks"][0]] * 8, [PAGE["blocks"][0]] * 9),
    (f"{BLOCK}.tag", "x" * 80, "x" * 81),
    (f"{BLOCK}.name", "x" * 80, "x" * 81),
    (f"{BLOCK}.badge", "x" * 40, "x" * 41),
    (f"{BLOCK}.description", "x" * 200, "x" * 201),
    (f"{BLOCK}.rows", [A_ROW] * 30, [A_ROW] * 31),
    (f"{ROW}.label", "x" * 40, "x" * 41),
    (f"{ROW}.name", "x" * 200, "x" * 201),
    (f"{ROW}.scheme", "x" * 80, "x" * 81),
    (f"{ROW}.cond", "x" * 200, "x" * 201),
    (f"{ROW}.video_query", "a" * 80 + " execucao", "a" * 81 + " execucao"),
    ("reference_page.title", "x" * 80, "x" * 81),
    ("reference_page.subtitle", "x" * 200, "x" * 201),
    ("reference_page.columns.0", "x" * 80, "x" * 81),
    ("reference_page.rows", [["a", "b", "c"]] * 30, [["a", "b", "c"]] * 31),
    ("reference_page.rows.0.0", "x" * 80, "x" * 81),
    ("tracking_page.title", "x" * 80, "x" * 81),
    ("tracking_page.subhead", "x" * 200, "x" * 201),
    ("tracking_page.lines", 13, 14),
]
INVALID = [
    ("schema_version", 2), ("schema_version", "1"), ("schema_version", True), ("request_id", ""), ("kind", "wod"),
    ("locale", "en-US"), ("file_name", "../a.pdf"), ("file_name", "a.pdf\n"), ("expected.pages", 0),
    ("expected.pages", "7"), ("expected.pages", True), ("expected.links", -1), ("theme.team_name", ""),
    ("theme.accent_hex", "azul"), ("theme.accent_hex", "#1F6FEB\n"), ("theme.accent_hex", "#000;}"),
    ("cover.title", None), ("cover.title", 7), ("days", []), ("days.0.pages", []), ("days.0.pages.0.blocks", []),
    (f"{BLOCK}.warmup", 1), (f"{BLOCK}.warmup", "false"), (f"{BLOCK}.rows", None), (f"{ROW}.name", ""),
    (f"{ROW}.video_query", "agachamento"), (f"{ROW}.video_query", "ab execucao"),
    (f"{ROW}.video_query", "força execucao"), (f"{ROW}.video_query", "a&b c execucao"),
    (f"{ROW}.video_query", "agachamento execucao\n"), ("reference_page.columns", ["uma"]),
    ("tracking_page.lines", 0),
    *(("video_base_url", url) for url in (
        None, "", "http://exemplo.test/?q=", "HTTPS://exemplo.test/", "https://", "javascript:alert(1)", "//exemplo.test/",
        'https://exemplo.test/"', "https://exemplo.test/'", "https://exemplo.test/ ?q=", "https://exemplo.test/<b",
        "https://exemplo.test/>", "https://exemplo.test/\n", " https://exemplo.test/")),
]


@pytest.mark.parametrize("name", sorted(p.stem for p in EXAMPLES.glob("week-*.json")))
def test_exemplo_passa_nos_dois(name):
    assert schema_accepts(example(name))
    assert model_accepts(example(name))


@pytest.mark.parametrize("path, accepted, refused", LIMITS, ids=[case[0] for case in LIMITS])
def test_limite_igual_nos_dois(path, accepted, refused):
    assert (schema_accepts(changed(path, accepted)), model_accepts(changed(path, accepted))) == (True, True)
    assert (schema_accepts(changed(path, refused)), model_accepts(changed(path, refused))) == (False, False)


@pytest.mark.parametrize("path, value", INVALID)
def test_valor_invalido_e_recusado_nos_dois(path, value):
    assert (schema_accepts(changed(path, value)), model_accepts(changed(path, value))) == (False, False)


def test_todo_campo_e_obrigatorio_e_nenhum_objeto_aceita_campo_a_mais():
    assert (len(list(objects(WEEK))), len(list(objects(WOD)))) == (12, 6)
    found = list(objects())
    assert len(found) == 18
    for schema in found:
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) == set(schema["properties"])


@pytest.mark.parametrize("full, least", [(FULL, 40), (example("wod"), 20)], ids=["week", "wod"])
def test_campo_ausente_e_recusado_nos_dois(full, least):
    def walk(node, path=()):
        for key in list(node) if isinstance(node, dict) else range(min(len(node), 1)):
            if isinstance(node, dict):
                yield (*path, key)
            if isinstance(node[key], (dict, list)):
                yield from walk(node[key], (*path, key))

    paths = list(walk(full))
    assert len(paths) > least
    for path in paths:
        payload = copy.deepcopy(full)
        target = payload
        for part in path[:-1]:
            target = target[part]
        del target[path[-1]]
        assert (schema_accepts(payload), model_accepts(payload)) == (False, False), path


def test_linha_de_referencia_precisa_de_uma_celula_por_coluna():
    # O JSON Schema não sabe comparar os dois tamanhos: só o serviço confere.
    assert not model_accepts(changed("reference_page.rows.0", ["a", "b"]))
    assert not model_accepts(changed("reference_page.rows.0", ["a", "b", "c", "d"]))


def test_a_base_de_video_tem_uma_definicao_so():
    assert SCHEMA_TEXT.count("^https://") == 1
    for branch in (WEEK, WOD):
        assert branch["properties"]["video_base_url"] == {"$ref": "#/$defs/video_base_url"}
    assert SCHEMA["$defs"]["video_base_url"]["pattern"] == schemas.VIDEO_BASE_URL_RE


# WOD. Os valores são: (campo, maior valor aceito, primeiro valor recusado).

W_BLOCK = "wod.blocks.0"
W_ROW = f"{W_BLOCK}.rows.0"
A_WOD_BLOCK = example("wod")["wod"]["blocks"][0]
WOD_LIMITS = [
    ("request_id", "r" * 64, "r" * 65),
    ("file_name", "a" * 80 + ".pdf", "a" * 81 + ".pdf"),
    ("video_base_url", "https://" + "a" * 200, "https://" + "a" * 201),
    ("expected.links", 150, 151),
    ("theme.team_name", "x" * 80, "x" * 81),
    ("wod.title", "x" * 200, "x" * 201),
    ("wod.format_badge", "x" * 200, "x" * 201),
    ("wod.time_cap", "x" * 200, "x" * 201),
    ("wod.footer_split", "x" * 1300, "x" * 1301),
    ("wod.blocks", [A_WOD_BLOCK] * 5, [A_WOD_BLOCK] * 6),
    (f"{W_BLOCK}.name", "x" * 200, "x" * 201),
    (f"{W_BLOCK}.description", "x" * 200, "x" * 201),
    (f"{W_BLOCK}.rows", [A_WOD_BLOCK["rows"][0]] * 30, [A_WOD_BLOCK["rows"][0]] * 31),
    (f"{W_ROW}.name", "ã" * 200, "ã" * 201),
    (f"{W_ROW}.scheme", "x" * 200, "x" * 201),
    (f"{W_ROW}.scaled", "x" * 200, "x" * 201),
    (f"{W_ROW}.video_query", "a" * 80 + " execucao", "a" * 81 + " execucao"),
]
WOD_INVALID = [
    ("schema_version", 2), ("schema_version", True), ("kind", "week"), ("kind", "outro"), ("locale", "en-US"),
    ("file_name", "../a.pdf"), ("expected.pages", 0), ("expected.pages", 2), ("expected.pages", 4), ("expected.pages", True),
    ("expected.links", -1), ("theme.accent_hex", "#000;}"), ("wod.title", ""), ("wod.modality", "solo"), ("wod.modality", None),
    ("wod.blocks", []), (f"{W_BLOCK}.rows", []), (f"{W_ROW}.name", ""), (f"{W_ROW}.scheme", ""), (f"{W_ROW}.kind", "warmup"),
    (f"{W_ROW}.video_query", "wall ball"), (f"{W_ROW}.video_query", "wall &amp ball execucao"),
    (f"{W_ROW}.video_query", "wall & ball execucao"), (f"{W_ROW}.video_query", ""),
    *(("video_base_url", url) for url in (None, "", "http://exemplo.test/?q=", 'https://exemplo.test/"', "https://exemplo.test/ ?q=",
                                          "https://exemplo.test/<b", "javascript:alert(1)")),
]


def test_exemplo_do_wod_passa_nos_dois():
    assert (schema_accepts(example("wod")), model_accepts(example("wod"))) == (True, True)


@pytest.mark.parametrize("path, accepted, refused", WOD_LIMITS, ids=[case[0] for case in WOD_LIMITS])
def test_limite_do_wod_igual_nos_dois(path, accepted, refused):
    for value, result in ((accepted, True), (refused, False)):
        payload = changed(path, value, "wod")
        assert (schema_accepts(payload), model_accepts(payload)) == (result, result)


@pytest.mark.parametrize("path, value", WOD_INVALID)
def test_valor_invalido_do_wod_e_recusado_nos_dois(path, value):
    payload = changed(path, value, "wod")
    assert (schema_accepts(payload), model_accepts(payload)) == (False, False)


@pytest.mark.parametrize("path", ["theme.accent_hex", "wod.time_cap", "wod.footer_split", f"{W_BLOCK}.name",
                                  f"{W_BLOCK}.description", f"{W_ROW}.video_query", f"{W_ROW}.scaled"])
def test_campo_do_wod_que_aceita_nulo(path):
    payload = changed(path, None, "wod")
    assert (schema_accepts(payload), model_accepts(payload)) == (True, True)


def test_semana_com_uma_pagina_esperada_continua_no_contrato(client):
    """O contrato da semana já aceitava este valor. Quem reprova é a conta de páginas, e o PDF não sai."""
    payload = changed("expected.pages", 1)
    assert (schema_accepts(payload), model_accepts(payload)) == (True, True)
    result = post_week(client, payload).json()
    assert "PAGE_COUNT_MISMATCH" in [p["code"] for p in result["qa"]["problems"]] and "pdf_base64" not in result


def test_o_relatorio_declara_os_avisos():
    assert "warnings" in QaReport.model_json_schema()["required"]


# Por HTTP


@pytest.mark.parametrize("payload", [
    changed(f"{ROW}.scheme", "x" * 81),
    changed("video_base_url", "http://exemplo.test/?q="),
    changed("video_base_url", 'https://exemplo.test/"'),
    {k: v for k, v in FULL.items() if k != "video_base_url"},
    changed("kind", "wod"),
    changed("cover.title", {"texto-do-corpo": "x"}),
])
def test_http_corpo_fora_do_contrato_da_422(client, payload):
    r = post_week(client, payload)
    assert (r.status_code, r.json()) == (422, {"code": "INVALID_PAYLOAD"})


@pytest.mark.parametrize("body", [b"", b"{", b"[]", b"null", b"\xff\xfe", b'{"a":' * 5000, b'"\\ud800"'])
def test_http_corpo_que_nao_e_o_json_esperado_da_422(client, body):
    r = client.post(ROUTES["week"], content=body, headers=signed_headers(body))
    assert (r.status_code, r.json()) == (422, {"code": "INVALID_PAYLOAD"})


def test_http_identificador_diferente_do_cabecalho_da_422(client):
    r = post_week(client, example("week-ok"), request_id="outro-pedido")
    assert (r.status_code, r.json()) == (422, {"code": "INVALID_PAYLOAD"})


@pytest.mark.parametrize("payload", [
    changed("expected.pages", 2, "wod"),
    changed("video_base_url", 'https://exemplo.test/"', "wod"),
    changed(f"{W_ROW}.video_query", "wall &amp; ball execucao", "wod"),
    changed("wod.title", {"texto-do-corpo": "x"}, "wod"),
])
def test_http_wod_fora_do_contrato_da_422(client, payload):
    r = post_wod(client, payload)
    assert (r.status_code, r.json()) == (422, {"code": "INVALID_PAYLOAD"})


def test_http_cada_rota_so_aceita_o_proprio_tipo(client):
    for r in (post_wod(client, example("week-ok")), post_week(client, example("wod"))):
        assert (r.status_code, r.json()) == (422, {"code": "INVALID_PAYLOAD"})


def test_http_identificador_do_wod_diferente_do_cabecalho_da_422(client):
    r = post_wod(client, example("wod"), request_id="outro-pedido")
    assert (r.status_code, r.json()) == (422, {"code": "INVALID_PAYLOAD"})
