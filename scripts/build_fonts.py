"""Gera as instâncias estáticas do Oswald a partir da fonte variável. Rode uma vez e versione o resultado.

Uso: python scripts/build_fonts.py <Oswald[wght].ttf> <pasta de saída>
A origem, o SHA-256 e o comando completo estão em assets/fonts/SOURCE.md.
"""
import hashlib
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

SOURCE_SHA256 = "5b38c246e255a12f5712d640d56bcced0472466fc68983d2d0410ec0457c2817"
WEIGHTS = {"Medium": 500, "SemiBold": 600, "Bold": 700}


def main(source: str, out_dir: str) -> None:
    if hashlib.sha256(Path(source).read_bytes()).hexdigest() != SOURCE_SHA256:
        sys.exit("a fonte de origem não é a registrada em SOURCE.md")
    for name, weight in WEIGHTS.items():
        # recalcTimestamp=False: a mesma origem gera sempre o mesmo arquivo.
        font = TTFont(source, recalcTimestamp=False)
        static = instantiateVariableFont(font, {"wght": weight}, updateFontNames=True)
        static.save(Path(out_dir) / f"Oswald-{name}.ttf")
        print(f"Oswald-{name}.ttf: peso {static['OS/2'].usWeightClass}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
