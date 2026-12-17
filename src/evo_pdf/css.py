"""CSS comum das páginas. Nesta versão, só as fontes. As cores do tema entram na HIST-ET-016."""
from .fetcher import ASSETS

# (família, peso, arquivo em assets/fonts)
FONT_FACES = (
    ("Oswald", 500, "Oswald-Medium.ttf"),
    ("Oswald", 600, "Oswald-SemiBold.ttf"),
    ("Oswald", 700, "Oswald-Bold.ttf"),
    ("Barlow", 400, "Barlow-Regular.ttf"),
    ("Barlow", 500, "Barlow-Medium.ttf"),
    ("Barlow", 600, "Barlow-SemiBold.ttf"),
)


def font_face_css() -> str:
    return "\n".join(
        f"@font-face{{font-family:'{family}';font-weight:{weight};"
        f"src:url('{(ASSETS / 'fonts' / name).as_uri()}') format('truetype');}}"
        for family, weight, name in FONT_FACES
    )
