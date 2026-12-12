#!/usr/bin/env python3
"""Build a large, reproducible challenge layer from the curated answer bank.

The new prompts are objective name-filter challenges over existing curated answer
sets.  They add category variety without inventing new factual entities.
"""
from __future__ import annotations
import hashlib
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "data" / "question_bank.json"
START_ID = 1014

TIERS = ["plankton", "tooclever", "schooler", "rare", "deepcut", "krillion"]
WEIGHTS = [0.16, 0.16, 0.20, 0.20, 0.16, 0.12]
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", value.casefold().replace("&", "and"))


def answer_words(value: str) -> int:
    return len(re.findall(r"[A-Za-z0-9]+(?:['’][A-Za-z0-9]+)?", value))


def tiered_answers(items: list[str]) -> list[dict]:
    n = len(items)
    exact = [n * weight for weight in WEIGHTS]
    counts = [int(value) for value in exact]
    for index in sorted(range(len(WEIGHTS)), key=lambda i: exact[i] - counts[i], reverse=True)[: n - sum(counts)]:
        counts[index] += 1
    result = []
    start = 0
    for tier, count in zip(TIERS, counts):
        result.extend({"answer": item, "tier": tier} for item in items[start : start + count])
        start += count
    return result


# The pools are intentionally broad only within a clearly related game topic.
# Every entry is pulled from an answer already accepted by an existing prompt.
def has_word(text: str, *words: str) -> bool:
    return any(re.search(r"\b" + re.escape(word) + r"\b", text) for word in words)


POOLS = [
    ("city", "city", lambda t: has_word(t, "city", "cities")),
    ("food", "food or drink item", lambda t: has_word(t, *[
        "dish", "food", "cuisine", "dessert", "soup", "bread", "cheese", "fruit", "vegetable",
        "drink", "coffee", "tea", "spice", "herb", "snack", "noodle", "pasta", "seafood", "meat",
        "candy", "chocolate", "breakfast", "pizza", "sandwich", "sauce", "condiment", "baking", "cake", "pastry"
    ])),
    ("animal", "animal", lambda t: has_word(t, *[
        "animal", "mammal", "bird", "fish", "insect", "reptile", "amphibian", "shark", "whale", "dinosaur",
        "crustacean", "arachnid", "dog breed", "cat breed", "horse breed", "rabbit breed", "chicken breed",
        "cattle breed", "sheep breed", "goat breed", "pig breed", "duck breed", "goose breed", "pigeon breed",
        "draft horse", "pony breed", "raptor", "waterfowl", "shorebird", "wading bird", "songbird", "finch",
        "woodpecker", "heron", "salamander", "ant", "bee", "wasp", "dragonfly", "grasshopper", "cicada",
        "wild cat", "primate", "rodent", "marsupial", "mustelid", "canine", "bovine", "camelid", "equid",
        "wild rabbit", "hare", "octopus", "squid", "dolphin", "turtle", "snake", "frog", "owl", "parrot",
        "butterfly", "beetle", "moth", "seal", "sea lion", "crayfish", "wild pig", "antelope", "crocodilian"
    ])),
    ("music", "music-related person, group, work, or term", lambda t: has_word(t, *[
        "music", "singer", "band", "musician", "composer", "song", "genre", "rapper", "album",
        "orchestra", "opera", "ballet", "musical", "jazz", "rock", "pop"
    ])),
    ("film-tv", "film, television series, or screen figure", lambda t: has_word(t, *[
        "film", "movie", "television", "sitcom", "actor", "actress", "director", "franchise", "pixar", "disney", "anime"
    ]) and not has_word(t, "book", "novel", "manga", "video game")),
    ("fiction", "fictional character, team, or work", lambda t: has_word(t, *[
        "fictional", "superhero", "detective", "character", "comic book", "fantasy", "science fiction", "myth", "fairy tale"
    ])),
    ("sport", "sports-related name", lambda t: has_word(t, *[
        "sport", "sports", "athlete", "league", "tournament", "olympic", "football", "basketball", "baseball",
        "hockey", "tennis", "soccer", "cricket", "rugby", "golf", "racing", "motorsport", "nba", "nfl", "mlb",
        "nhl", "club", "stadium", "trophy", "award", "position", "pitch", "stroke"
    ]) and "superhero" not in t),
    ("plant", "plant or fungus", lambda t: has_word(t, *[
        "plant", "tree", "flower", "herb", "crop", "vegetation", "mushroom", "fungus", "fungi", "orchid", "cactus",
        "bamboo", "maple", "oak", "pine", "rose", "lavender", "eucalyptus", "fern", "palm", "tulip", "daisy",
        "lily", "iris", "peony", "hydrangea", "magnolia", "cherry tree", "wisteria", "clematis", "hibiscus",
        "jasmine", "carnation", "dianthus", "poppy", "sunflower", "citrus", "fig", "succulent", "conifer",
        "birch", "willow", "ash", "beech", "willowherb", "fireweed", "algae", "seaweed"
    ])),
    ("science", "science or technology name", lambda t: has_word(t, *[
        "science", "scientist", "chemical", "physics", "chemistry", "biology", "astronomy",
        "mathematics", "math", "technology", "invention", "computer", "programming", "linguistics"
    ]) and "fiction" not in t),
    ("geography", "geographic name", lambda t: has_word(t, *[
        "country", "state", "river", "mountain", "lake", "island", "ocean", "sea", "desert", "continent",
        "capital", "landmark", "waterfall", "volcano", "peninsula", "strait", "gulf", "bay", "forest",
        "canyon", "valley", "glacier", "city-state", "national park", "populated place", "mountain range"
    ]) and not has_word(t, "animal", "seafood", "seaweed", "seal", "turtle", "oceanographer", "president")),
    ("profession", "profession or craft", lambda t: has_word(t, *[
        "profession", "job", "occupation", "career", "worker", "craft", "trade", "professionals"
    ])),
    ("vehicle", "vehicle or transport-related name", lambda t: has_word(t, *[
        "vehicle", "car", "aircraft", "airplane", "boat", "ship", "transport", "motorcycle", "train",
        "bicycle", "watercraft", "spaceship", "tractor", "excavator"
    ])),
    ("literature", "book or literary name", lambda t: has_word(t, *[
        "book", "novel", "author", "writer", "poet", "poetry", "shakespeare", "playwright", "literature",
        "literary", "myth", "fairy tale", "manga"
    ])),
    ("art", "artistic or architectural name", lambda t: has_word(t, *[
        "art", "artist", "painter", "sculptor", "architecture", "architect", "painting", "museum", "design", "photography"
    ])),
    ("instrument", "musical or scientific instrument", lambda t: has_word(t, "instrument")),
    ("language", "language name", lambda t: has_word(t, "language")),
    ("constellation", "constellation", lambda t: has_word(t, "constellation")),
    ("river", "river or waterway", lambda t: has_word(t, "river", "waterway")),
    ("mineral", "gemstone or mineral", lambda t: has_word(t, "gemstone", "mineral")),
    ("tabletop", "tabletop game", lambda t: has_word(t, "board game", "card game")),
    ("myth", "mythological figure or deity", lambda t: has_word(t, "mythological", "deity")),
    ("theater", "playwright or theater figure", lambda t: has_word(t, "playwright")),
    ("ancient-city", "ancient city", lambda t: has_word(t, "ancient city")),
    ("volcano", "volcano or volcanic mountain", lambda t: has_word(t, "volcano", "volcanic mountain")),
    ("bridge", "famous bridge", lambda t: has_word(t, "bridge")),
    ("cloud", "cloud type", lambda t: has_word(t, "cloud")),
    ("chemistry", "chemical compound", lambda t: has_word(t, "chemical compound")),
    ("space", "space telescope, observatory, or mission", lambda t: has_word(t, "space telescope", "space observatory", "space exploration mission")),
    ("ship", "historic ship", lambda t: has_word(t, "historic ship")),
    ("battle", "famous battle", lambda t: has_word(t, "famous battle")),
    ("archaeology", "archaeological site", lambda t: has_word(t, "archaeological site")),
    ("textile", "fabric or textile", lambda t: has_word(t, "fabric", "textile")),
]

def make_pool(prompts: list[dict], selector) -> list[str]:
    ordered = []
    seen = set()
    for prompt in prompts:
        if not selector(prompt["text"].casefold()):
            continue
        for answer in prompt.get("answers", []):
            value = answer.get("answer", "").strip()
            key = norm(value)
            if len(key) >= 3 and key not in seen:
                seen.add(key)
                ordered.append(value)
    return ordered


def build():
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    prompts = bank["prompts"]
    # Remove only this script's generated IDs, preserving the source bank and
    # every hand-curated question from the earlier expansions.
    base = [p for p in prompts if not (p.get("id", "").startswith("n")
            and p["id"][1:].isdigit() and int(p["id"][1:]) >= START_ID)]
    known_texts = {p["text"].strip().casefold() for p in base}
    generated = []

    def add(text: str, matches: list[str]):
        text_key = text.strip().casefold()
        if text_key in known_texts:
            return
        # Keep 24–35 answers.  When a filter is broad, select a reproducible
        # varied subset rather than always taking the first alphabetic names.
        items, seen = [], set()
        for item in matches:
            key = norm(item)
            if key and key not in seen:
                seen.add(key)
                items.append(item)
        if len(items) < 24:
            return
        if len(items) > 35:
            items.sort(key=lambda item: hashlib.sha256((text + "|" + norm(item)).encode()).digest())
            items = items[:35]
        # Put the selected answer set in deterministic, readable order.
        items.sort(key=lambda item: hashlib.sha256(("answer-order|" + text + "|" + norm(item)).encode()).digest())
        known_texts.add(text_key)
        generated.append({"text": text, "answers": tiered_answers(items)})

    for _pool_id, noun, selector in POOLS:
        items = make_pool(base, selector)
        normalized = [(item, norm(item)) for item in items]
        if len(items) < 24:
            continue

        # Natural single-letter challenges.
        for letter in LETTERS:
            add(f"Name a {noun} whose name starts with the letter {letter.upper()}",
                [item for item, key in normalized if key.startswith(letter)])
            add(f"Name a {noun} whose name ends with the letter {letter.upper()}",
                [item for item, key in normalized if key.endswith(letter)])
            add(f"Name a {noun} whose name contains the letter {letter.upper()}",
                [item for item, key in normalized if letter in key])

        # Two-letter combinations, in any order.
        for a_index, a in enumerate(LETTERS):
            for b in LETTERS[a_index + 1:]:
                add(f"Name a {noun} whose name contains both the letters {a.upper()} and {b.upper()}",
                    [item for item, key in normalized if a in key and b in key])

        # Ordered inclusion/exclusion combinations provide many more valid
        # challenges while keeping every accepted answer objectively checkable.
        for a in LETTERS:
            for b in LETTERS:
                if a == b:
                    continue
                add(f"Name a {noun} whose name contains the letter {a.upper()} but not {b.upper()}",
                    [item for item, key in normalized if a in key and b not in key])

        # Length and word-count challenges use the displayed names but count
        # only letters for length, ignoring spaces and punctuation.
        lengths = sorted({len(key) for _, key in normalized})
        for length in lengths:
            if 3 <= length <= 20:
                add(f"Name a {noun} whose name has exactly {length} letters",
                    [item for item, key in normalized if len(key) == length])
        for word_count in range(1, 7):
            add(f"Name a {noun} with a {word_count}-word name",
                [item for item, _ in normalized if answer_words(item) == word_count])

    for offset, prompt in enumerate(generated):
        prompt["id"] = f"n{START_ID + offset}"

    result = base + generated
    assert len(result) >= 10_000, f"expected at least 10,000 total prompts, found {len(result)}"
    assert len({p["text"].strip().casefold() for p in result}) == len(result), "duplicate prompt text"
    assert len({p["id"] for p in result}) == len(result), "duplicate prompt IDs"
    for prompt in generated:
        answers = prompt["answers"]
        assert 24 <= len(answers) <= 35, (prompt["id"], prompt["text"], len(answers))
        keys = [norm(a["answer"]) for a in answers]
        assert len(keys) == len(set(keys)), (prompt["id"], "duplicate answers")

    bank["version"] = 3
    bank["tier_note"] = "Rarity tiers for the expanded sample bank are editorial game-balancing estimates, not measured player-frequency statistics."
    bank["generation_note"] = "The large challenge layer applies objective letter, spelling, length, and word-count filters to answer sets from the curated bank. Each derived prompt retains 24–35 distinct accepted answers."
    bank["prompts"] = result
    BANK.write_text(json.dumps(bank, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    answer_count = sum(len(p["answers"]) for p in result)
    print(json.dumps({
        "total_prompts": len(result),
        "preserved_prompts": len(base),
        "generated_prompts": len(generated),
        "total_answer_entries": answer_count,
        "generated_answer_range": [min(len(p["answers"]) for p in generated), max(len(p["answers"]) for p in generated)],
        "pools": {pool_id: len(make_pool(base, selector)) for pool_id, _noun, selector in POOLS},
    }, indent=2))


if __name__ == "__main__":
    build()
