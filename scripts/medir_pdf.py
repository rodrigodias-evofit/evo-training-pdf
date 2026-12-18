"""Critério 13 da HIST-ET-028: mede a semana de 7 dias com 40 exercícios e o WOD na imagem `runtime`, sem rede.

Este arquivo também monta as cargas que `tests/test_perf.py` e `tests/test_offline.py` usam. Ele só usa a biblioteca
padrão e as dependências de execução, porque a imagem `runtime` não tem as de teste.

Uso (fila `heavy`, sozinho, contêiner sem rede, como o serviço roda):
  heavy docker run --rm --network none -m 768m --read-only --tmpfs /tmp \\
    -v "$PWD/scripts/medir_pdf.py:/medir/medir_pdf.py:ro" -v "$PWD/contract/examples:/medir/examples:ro" \\
    evo-training-pdf:dev python /medir/medir_pdf.py /medir/examples
A saída é um JSON. O resultado medido fica em docs/desempenho.md.
"""
import base64
import copy
import io
import json
import socket
import sys
import time
from pathlib import Path

ROWS_PER_DAY = (6, 6, 6, 6, 6, 5, 5)  # 40 exercícios, fora o aquecimento de cada dia
WOD_ROWS = 12                         # o máximo sem aviso de linhas (qa/lines.py)
MAX_WEEK_S, MAX_WOD_S = 30.0, 10.0
A4_PT = (841.89, 595.28)              # 297 mm por 210 mm
A4_TOLERANCE_PT = 1.0
PEAK = Path("/sys/fs/cgroup/memory.peak")


def _example(examples: Path, name: str) -> dict:
    return json.loads((examples / f"{name}.json").read_text(encoding="utf-8"))


def week_payload(examples: Path, request_id: str = "semana-7-dias") -> dict:
    """Semana de 7 dias, uma página por dia, com os exercícios do dia 2 de `week-full` em rodízio."""
    payload = _example(examples, "week-full")
    template = payload["days"][1]
    warmup, strength, conditioning = template["pages"][0]["blocks"][:3]
    pool = [row for block in template["pages"][0]["blocks"][1:] for row in block["rows"]]
    days, start = [], 0
    for number, size in enumerate(ROWS_PER_DAY, start=1):
        rows = [copy.deepcopy(pool[(start + i) % len(pool)]) for i in range(size)]
        start += size
        half = (size + 1) // 2
        blocks = [copy.deepcopy(warmup), {**copy.deepcopy(strength), "rows": rows[:half]},
                  {**copy.deepcopy(conditioning), "rows": rows[half:]}]
        days.append({"label": f"Dia {number}", "title": f"Dia {number} com {size} exercícios", "note": None,
                     "pages": [{"part_label": None, "blocks": blocks}]})
    payload["days"] = days
    payload["request_id"] = request_id
    links = sum(1 for day in days for block in day["pages"][0]["blocks"] for row in block["rows"] if row["video_query"])
    payload["expected"] = {"pages": 4 + len(days), "links": links}  # capa, índice, dias, referência e acompanhamento
    return payload


def exercises(payload: dict) -> int:
    """Exercícios da semana, fora o aquecimento."""
    return sum(len(block["rows"]) for day in payload["days"] for page in day["pages"]
               for block in page["blocks"] if not block["warmup"])


def wod_payload(examples: Path, request_id: str = "wod-12-linhas") -> dict:
    """WOD com 12 linhas em 3 blocos, com a coluna Escalada e a divisão do trio."""
    payload = _example(examples, "wod")
    base = payload["wod"]["blocks"][0]["rows"]
    rows = []
    for i in range(WOD_ROWS):
        row = copy.deepcopy(base[i % len(base)])
        row["name"] = f'{row["name"]} {i + 1}'
        rows.append(row)
    payload["wod"]["blocks"] = [{"name": f"Parte {n + 1}", "description": None, "rows": rows[n * 4:(n + 1) * 4]}
                                for n in range(3)]
    payload["wod"]["footer_split"] = "4 movimentos por atleta"
    payload["request_id"] = request_id
    payload["expected"] = {"pages": 1, "links": sum(1 for row in rows if row["video_query"])}
    return payload


def page_sizes(pdf: bytes) -> list[tuple[float, float]]:
    from pypdf import PdfReader
    return [(float(page.mediabox.width), float(page.mediabox.height)) for page in PdfReader(io.BytesIO(pdf)).pages]


def is_a4(size: tuple[float, float]) -> bool:
    """A4 em pé ou deitado."""
    return any(abs(size[0] - w) <= A4_TOLERANCE_PT and abs(size[1] - h) <= A4_TOLERANCE_PT
               for w, h in (A4_PT, A4_PT[::-1]))


class NetworkTrap:
    """Faz toda conexão falhar e anota a tentativa. Anota mesmo se quem chamou engolir o erro."""

    def __init__(self) -> None:
        self.attempts: list[str] = []
        self._saved: list[tuple[object, str, object]] = []

    def _fail(self, what: str):
        self.attempts.append(what)
        raise ConnectionRefusedError("rede proibida: o PDF não pode tentar conectar")

    def __enter__(self) -> "NetworkTrap":
        trap = self
        patches = {
            (socket.socket, "connect"): lambda self, address: trap._fail(f"connect {address!r}"),
            (socket.socket, "connect_ex"): lambda self, address: trap._fail(f"connect_ex {address!r}"),
            (socket, "create_connection"): lambda address, *a, **k: trap._fail(f"create_connection {address!r}"),
            (socket, "getaddrinfo"): lambda host, *a, **k: trap._fail(f"getaddrinfo {host!r}"),
        }
        for (owner, name), fake in patches.items():
            self._saved.append((owner, name, getattr(owner, name)))
            setattr(owner, name, fake)
        return self

    def __exit__(self, *exc) -> None:
        for owner, name, original in reversed(self._saved):
            setattr(owner, name, original)


def _measure(run, payload: dict, model) -> tuple[float, dict]:
    start = time.perf_counter()
    result = run(model.model_validate_json(json.dumps(payload)))
    return time.perf_counter() - start, result


def main() -> int:
    from evo_pdf import render
    from evo_pdf.schemas import WeekPayload, WodPayload

    examples = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "contract" / "examples"
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    report: dict = {"week": [], "wod": []}
    ok = True
    with NetworkTrap() as trap:
        for kind, build, run, model, limit in (("week", week_payload, render.render_week, WeekPayload, MAX_WEEK_S),
                                               ("wod", wod_payload, render.render_wod, WodPayload, MAX_WOD_S)):
            for i in range(runs):
                payload = build(examples, f"{kind}-{i}")
                seconds, result = _measure(run, payload, model)
                sizes = page_sizes(base64.b64decode(result["pdf_base64"])) if "pdf_base64" in result else []
                entry = {"s": round(seconds, 2), "status": result["status"], "pages": result["qa"]["pages"],
                         "a4": bool(sizes) and all(map(is_a4, sizes)), "problems": result["qa"]["problems"]}
                report[kind].append(entry)
                ok &= entry["status"] == "ok" and entry["a4"] and seconds <= limit
    report["week_exercises"] = exercises(week_payload(examples))
    report["wod_rows"] = WOD_ROWS
    report["network_attempts"] = trap.attempts
    report["memory_peak_mb"] = round(int(PEAK.read_text()) / 2**20) if PEAK.exists() else None
    report["limits_s"] = {"week": MAX_WEEK_S, "wod": MAX_WOD_S}
    ok &= not trap.attempts
    report["ok"] = ok
    print(json.dumps(report, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
