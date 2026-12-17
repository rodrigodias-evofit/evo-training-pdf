"""Links do PDF pronto, lidos pelo pypdf."""
import io

from pypdf import PdfReader


def uris(pdf: bytes) -> list[str]:
    found = []
    for page in PdfReader(io.BytesIO(pdf)).pages:
        for annotation in page.get("/Annots") or []:
            action = annotation.get_object().get("/A")
            if action and "/URI" in action.get_object():
                found.append(str(action.get_object()["/URI"]))
    return found


def count(pdf: bytes) -> dict:
    found = uris(pdf)
    return {"actual": len(found), "with_entities": sum(1 for uri in found if "&amp;" in uri or "&#" in uri)}


def check(counted: dict, expected: int) -> list[dict]:
    out = []
    if counted["actual"] != expected:
        out.append({"code": "LINK_COUNT_MISMATCH", "page": None,
                    "detail": f'{counted["actual"]} links; esperado {expected}'})
    if counted["with_entities"]:
        out.append({"code": "LINK_HAS_ENTITY", "page": None,
                    "detail": f'{counted["with_entities"]} links com entidade HTML'})
    return out
