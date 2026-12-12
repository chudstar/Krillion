#!/usr/bin/env python3
"""Add safe, unambiguous aliases to canonical answer records."""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "data" / "question_bank.json"


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", value.casefold().replace("&", "and"))


# Short forms, common alternate names, and established historical names.
# They are only added when they do not collide with another answer in a prompt.
ALIASES = {
    "Albert Einstein": ["Einstein"],
    "Isaac Newton": ["Newton"],
    "Charles Darwin": ["Darwin"],
    "Marie Curie": ["Curie"],
    "Nikola Tesla": ["Tesla"],
    "William Shakespeare": ["Shakespeare"],
    "Leonardo da Vinci": ["Leonardo", "da Vinci"],
    "Alexander the Great": ["Alexander"],
    "Muhammad Ali": ["Ali"],
    "Nelson Mandela": ["Mandela"],
    "Martin Luther King Jr.": ["Martin Luther King", "MLK"],
    "J. R. R. Tolkien": ["Tolkien"],
    "George R. R. Martin": ["George RR Martin"],
    "Robert Downey Jr.": ["RDJ"],
    "Michael Jordan": ["MJ"],
    "New York City": ["NYC"],
    "Los Angeles": ["LA"],
    "San Francisco": ["SF"],
    "Washington, D.C.": ["Washington DC", "Washington D C", "DC"],
    "Mexico City": ["CDMX"],
    "Ho Chi Minh City": ["Saigon"],
    "Côte d'Ivoire": ["Ivory Coast"],
    "Czechia": ["Czech Republic"],
    "Türkiye": ["Turkey"],
    "Eswatini": ["Swaziland"],
    "Myanmar": ["Burma"],
    "North Macedonia": ["Macedonia"],
    "Timor-Leste": ["East Timor"],
    "Democratic Republic of the Congo": ["DR Congo", "DRC", "Congo-Kinshasa"],
    "Republic of the Congo": ["Congo-Brazzaville"],
    "Netherlands": ["Holland"],
    "United Kingdom": ["UK", "U.K.", "Britain", "Great Britain"],
    "United States": ["US", "U.S.", "USA", "U.S.A.", "United States of America"],
    "United Arab Emirates": ["UAE"],
    "South Korea": ["Republic of Korea", "ROK"],
    "North Korea": ["DPRK"],
    "New Zealand": ["NZ"],
    "French fries": ["fries", "chips", "frites"],
    "Mashed potatoes": ["mashed potato", "mashed", "mash"],
    "Baked potato": ["jacket potato"],
    "Hash browns": ["hash brown", "hashbrown"],
    "Tater tots": ["potato gems"],
    "The Netherlands": ["Holland"],
    "Rio de Janeiro": ["Rio"],
    "Saint Petersburg": ["St Petersburg"],
    "United States of America": ["USA", "U.S.A."],
}


ALIAS_MAP = {norm(key): values for key, values in ALIASES.items()}


def main() -> None:
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    added = 0
    for prompt in bank["prompts"]:
        answers = prompt.get("answers", [])
        used = {norm(item.get("answer", "")) for item in answers}
        for item in answers:
            used.update(norm(alias) for alias in item.get("aliases", []) if alias)
        for item in answers:
            candidates = ALIAS_MAP.get(norm(item.get("answer", "")), [])
            aliases = item.setdefault("aliases", [])
            for alias in candidates:
                key = norm(alias)
                if not key or key in used:
                    continue
                aliases.append(alias)
                used.add(key)
                added += 1
            if not aliases:
                item.pop("aliases", None)
    BANK.write_text(json.dumps(bank, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    prompts_with_aliases = sum(1 for p in bank["prompts"] if any(a.get("aliases") for a in p["answers"]))
    print(f"Added {added} safe answer aliases across {prompts_with_aliases} prompts; matching remains server-side.")


if __name__ == "__main__":
    main()
