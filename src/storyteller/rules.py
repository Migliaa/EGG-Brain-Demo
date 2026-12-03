import re

TITLE_LIMIT = 80
NARRATIVE_LIMIT = 900
CLINICAL_STEMS = (
    "diagnos",
    "disorder",
    "disease",
    "patient",
    "symptom",
    "clinic",
    "treatment",
    "therap",
    "medical",
    "adhd",
    "dyscalculia",
    "anxiety",
    "depress",
    "impair",
)
_EVENT_ID = re.compile(r"evt-[0-9]+")


def check_text(chapter_id: str, title: str, narrative: str, cited: frozenset[str]) -> None:
    for name, text, limit in (
        ("title", title, TITLE_LIMIT),
        ("narrative", narrative, NARRATIVE_LIMIT),
    ):
        if not text.strip() or len(text) > limit:
            raise ValueError(f"{chapter_id}: the {name} must hold 1 to {limit} characters")
    prose = f"{title}\n{narrative}".casefold()
    if foreign := sorted(set(_EVENT_ID.findall(prose)) - cited):
        raise ValueError(f"{chapter_id}: names events it does not cite: {', '.join(foreign)}")
    if stems := [stem for stem in CLINICAL_STEMS if stem in prose]:
        raise ValueError(f"{chapter_id}: uses clinical terms: {', '.join(stems)}")
