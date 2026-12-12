#!/usr/bin/env python3
"""Add a curated second-layer question set and broaden selected original answers.

This stage is deterministic and rerunnable. It preserves the original question IDs,
rebuilds n998 onward as 22 hand-curated seed categories, and leaves later challenge
variants to expand_unpredictable_bank.py.
"""
from __future__ import annotations
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "data" / "question_bank.json"
TIERS = ["plankton", "tooclever", "schooler", "rare", "deepcut", "krillion"]
WEIGHTS = [0.16, 0.16, 0.20, 0.20, 0.16, 0.12]


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", value.casefold().replace("&", "and"))


def tiered(items: list[str]) -> list[dict]:
    n = len(items)
    exact = [n * weight for weight in WEIGHTS]
    counts = [int(value) for value in exact]
    for index in sorted(range(len(WEIGHTS)), key=lambda i: exact[i] - counts[i], reverse=True)[: n - sum(counts)]:
        counts[index] += 1
    result, start = [], 0
    for tier, count in zip(TIERS, counts):
        result.extend({"answer": item, "tier": tier} for item in items[start:start + count])
        start += count
    return result


# Add further accepted answers to original prompts. These are answer entries,
# not aliases, so each receives its own editorial rarity tier.
ORIGINAL_ADDITIONS = {
    "p1": [
        "Steamed potatoes", "Twice-baked potatoes", "Potato gratin",
        "Potato rösti", "Smashed potatoes", "Potato gnocchi",
    ],
    "p2": [
        "Ibex", "Hare", "Mole", "Mink", "Lynx", "Seal", "Carp", "Bass",
        "Puma", "Toad", "Boar", "Goat", "Swan", "Crow", "Dove", "Wren",
        "Lark", "Gull", "Crab", "Clam",
    ],
    "p3": [
        "Bob Pettit", "Oscar Robertson", "Willis Reed", "Dave Cowens",
        "Bob McAdoo", "Moses Malone", "Larry Bird", "Magic Johnson",
        "Charles Barkley", "Karl Malone", "Allen Iverson", "Kevin Garnett",
        "Dirk Nowitzki", "Derrick Rose", "Kevin Durant", "Russell Westbrook",
        "James Harden", "Giannis Antetokounmpo", "Nikola Jokić", "Joel Embiid",
    ],
    "p5": [
        "Weather station", "Space station", "Research station",
        "Coast guard station", "Lifeboat station", "Charging station",
        "Pumping station", "Monitoring station",
    ],
    "p7": [
        "Justice Society of America", "Doom Patrol", "Birds of Prey",
        "Legion of Super-Heroes", "Alpha Flight", "Excalibur",
        "New Mutants", "Runaways", "Young Avengers", "Defenders",
        "Thunderbolts", "The Authority",
    ],
}

# New seed questions are deliberately topical rather than merely another
# spelling/letter filter. Every list is a curated, canonical answer pool.
NEW_QUESTIONS = [
    ("Name a river in the world", "Amazon|Nile|Yangtze|Mississippi|Missouri|Yenisei|Yellow River|Ob|Paraná|Congo|Amur|Lena|Mekong|Niger|Volga|Indus|Danube|Ganges|Brahmaputra|Murray|Euphrates|Tigris|Rhine|Zambezi|Orinoco|Colorado River|Rio Grande|Columbia River|Saint Lawrence River|Salween|Irrawaddy|Senegal River|Dnieper|Po|Seine"),
    ("Name a gemstone or mineral", "Diamond|Ruby|Sapphire|Emerald|Amethyst|Topaz|Opal|Garnet|Aquamarine|Tourmaline|Peridot|Zircon|Spinel|Tanzanite|Moonstone|Labradorite|Turquoise|Jade|Onyx|Obsidian|Agate|Jasper|Malachite|Lapis lazuli|Quartz|Rose quartz|Citrine|Smoky quartz|Fluorite|Apatite|Beryl|Chrysoberyl|Hematite|Pyrite|Calcite"),
    ("Name a famous novel", "1984|Pride and Prejudice|Jane Eyre|Wuthering Heights|Great Expectations|Moby-Dick|War and Peace|Anna Karenina|Crime and Punishment|The Brothers Karamazov|The Great Gatsby|To Kill a Mockingbird|One Hundred Years of Solitude|Don Quixote|The Count of Monte Cristo|Les Misérables|Madame Bovary|The Catcher in the Rye|The Grapes of Wrath|The Old Man and the Sea|The Hobbit|The Lord of the Rings|Frankenstein|Dracula|The Picture of Dorian Gray|Brave New World|Fahrenheit 451|Slaughterhouse-Five|Beloved|Things Fall Apart|The Handmaid’s Tale|The Color Purple|Invisible Man|The Kite Runner|The Road"),
    ("Name a scientific instrument", "Microscope|Telescope|Spectrometer|Oscilloscope|Barometer|Thermometer|Hygrometer|Seismometer|Anemometer|Altimeter|Voltmeter|Ammeter|Galvanometer|Calorimeter|Centrifuge|Chromatograph|Interferometer|Micrometer|Manometer|Spectrophotometer|Stethoscope|Dosimeter|Hydrometer|Potentiometer|Dynamometer"),
    ("Name a mythological figure or deity", "Zeus|Hera|Poseidon|Athena|Apollo|Artemis|Ares|Aphrodite|Hephaestus|Hermes|Demeter|Dionysus|Hades|Persephone|Odin|Thor|Freyja|Loki|Tyr|Frigg|Baldr|Ra|Isis|Osiris|Horus|Anubis|Set|Amaterasu|Susanoo|Inari|Vishnu|Shiva|Lakshmi|Ganesha|Quetzalcoatl"),
    ("Name a language spoken around the world", "Mandarin Chinese|Spanish|English|Hindi|Bengali|Portuguese|Russian|Japanese|Punjabi|Marathi|Telugu|Turkish|Korean|French|German|Vietnamese|Tamil|Urdu|Arabic|Italian|Thai|Persian|Swahili|Javanese|Wu Chinese|Yue Chinese|Kannada|Gujarati|Polish|Ukrainian|Dutch|Romanian|Greek|Hebrew|Czech"),
    ("Name a type of pastry", "Croissant|Pain au chocolat|Danish pastry|Éclair|Mille-feuille|Palmiers|Chouquette|Profiterole|Cannoli|Sfogliatella|Pastel de nata|Baklava|Strudel|Kouign-amann|Canelé|Madeleine|Macaron|Puff pastry|Shortcrust pastry|Phyllo pastry|Empanada|Pastelillo|Turnover|Apple pie|Tart|Galette|Pączki|Kolaczki|Kürtőskalács|Pastiera"),
    ("Name a type of soup", "Tomato soup|Chicken noodle soup|Minestrone|Miso soup|French onion soup|Clam chowder|Gazpacho|Borscht|Pho|Ramen|Udon soup|Tom yum|Tom kha|Hot and sour soup|Wonton soup|Avgolemono|Harira|Lentil soup|Split pea soup|Mulligatawny|Matzah ball soup|Gumbo|Pozole|Menudo|Laksa|Sinigang|Soto ayam|Rasam|Cullen skink|Vichyssoise"),
    ("Name a famous painter or visual artist", "Leonardo da Vinci|Michelangelo|Raphael|Sandro Botticelli|Titian|Caravaggio|Rembrandt|Johannes Vermeer|Peter Paul Rubens|Diego Velázquez|Francisco Goya|J. M. W. Turner|John Constable|Édouard Manet|Claude Monet|Pierre-Auguste Renoir|Edgar Degas|Paul Cézanne|Vincent van Gogh|Paul Gauguin|Georges Seurat|Henri Matisse|Pablo Picasso|Salvador Dalí|Frida Kahlo|Georgia O’Keeffe|Jackson Pollock|Mark Rothko|Wassily Kandinsky|Piet Mondrian|Joan Miró|René Magritte|Gustav Klimt|Egon Schiele|Banksy"),
    ("Name a famous playwright", "William Shakespeare|Christopher Marlowe|Ben Jonson|Molière|Pierre Corneille|Jean Racine|Henrik Ibsen|August Strindberg|Anton Chekhov|George Bernard Shaw|Oscar Wilde|J. M. Synge|Luigi Pirandello|Bertolt Brecht|Eugene O’Neill|Tennessee Williams|Arthur Miller|Edward Albee|Samuel Beckett|Harold Pinter|Tom Stoppard|Caryl Churchill|Lorraine Hansberry|August Wilson|Sarah Kane|Tony Kushner|David Mamet|Neil Simon"),
    ("Name a notable ancient city", "Rome|Athens|Sparta|Babylon|Ur|Nineveh|Persepolis|Thebes|Alexandria|Carthage|Pompeii|Hattusa|Knossos|Mycenae|Delphi|Miletus|Ephesus|Troy|Tikal|Teotihuacan|Tenochtitlan|Machu Picchu|Cusco|Mohenjo-daro|Harappa|Petra|Palmyra|Jerash|Taxila|Angkor"),
    ("Name a famous volcano or volcanic mountain", "Mount Fuji|Mount Etna|Mount Vesuvius|Mount St. Helens|Mauna Loa|Kīlauea|Mount Tambora|Krakatoa|Mount Pinatubo|Mount Merapi|Mount Rainier|Mount Erebus|Mount Ruapehu|Mount Nyiragongo|Taal Volcano|Mayon Volcano|Mount Agung|Mount Bromo|Cotopaxi|Popocatépetl|Nevado del Ruiz|Mount Elbrus|Mount Ararat|Mount Teide|Mount Pelée|Mount Unzen|Mount Taranaki|Mount Yasur"),
    ("Name a famous bridge", "Golden Gate Bridge|Brooklyn Bridge|Tower Bridge|London Bridge|Sydney Harbour Bridge|Rialto Bridge|Charles Bridge|Ponte Vecchio|Akashi Kaikyō Bridge|Millau Viaduct|Forth Bridge|Øresund Bridge|Vasco da Gama Bridge|Confederation Bridge|Bixby Creek Bridge|Sunshine Skyway Bridge|Royal Gorge Bridge|Stari Most|Bosphorus Bridge|Howrah Bridge|Nanpu Bridge|Hangzhou Bay Bridge|1915 Çanakkale Bridge|Chapel Bridge|Erasmus Bridge|Ponte Sant’Angelo"),
    ("Name a type of cloud", "Cirrus|Cirrostratus|Cirrocumulus|Altostratus|Altocumulus|Stratus|Stratocumulus|Nimbostratus|Cumulus|Cumulonimbus|Lenticular cloud|Mammatus cloud|Contrail|Fog|Pileus cloud|Arcus cloud|Asperitas cloud|Volutus cloud|Cavum cloud|Flammagenitus cloud|Noctilucent cloud|Polar stratospheric cloud|Kelvin–Helmholtz cloud|Banner cloud|Föhn wall cloud"),
    ("Name a chemical compound", "Water|Carbon dioxide|Sodium chloride|Methane|Ammonia|Sulfuric acid|Hydrochloric acid|Nitric acid|Acetic acid|Ethanol|Glucose|Sucrose|Fructose|Calcium carbonate|Sodium bicarbonate|Hydrogen peroxide|Ozone|Carbon monoxide|Nitrous oxide|Sodium hydroxide|Potassium hydroxide|Calcium oxide|Silicon dioxide|Sodium hypochlorite|Magnesium sulfate|Potassium nitrate|Sodium carbonate|Urea|Citric acid|Acetone|Caffeine|Aspirin"),
    ("Name a space telescope or space observatory", "Hubble Space Telescope|James Webb Space Telescope|Spitzer Space Telescope|Chandra X-ray Observatory|Fermi Gamma-ray Space Telescope|Kepler Space Telescope|Transiting Exoplanet Survey Satellite|Gaia|Herschel Space Observatory|Planck|Wide-field Infrared Survey Explorer|NEOWISE|XMM-Newton|Neil Gehrels Swift Observatory|NuSTAR|Hitomi|Nancy Grace Roman Space Telescope|Euclid|Spektr-RG|Infrared Astronomical Satellite|MOST|CoRoT|International Ultraviolet Explorer|Compton Gamma Ray Observatory|Far Ultraviolet Spectroscopic Explorer"),
    ("Name a space exploration mission", "Apollo 11|Apollo 13|Voyager 1|Voyager 2|Mariner 4|Viking 1|Viking 2|Mars Pathfinder|Sojourner|Spirit|Opportunity|Curiosity|Perseverance|InSight|Juno|Cassini–Huygens|Galileo|New Horizons|OSIRIS-REx|Hayabusa|Hayabusa2|Rosetta|Philae|Artemis I|Luna 2|Venera 7|Chandrayaan-1|Chandrayaan-3|Chang’e 4|Tianwen-1|Akatsuki|Parker Solar Probe|Solar Orbiter"),
    ("Name a historic ship", "HMS Victory|HMS Beagle|HMS Endeavour|USS Constitution|USS Enterprise|RMS Titanic|RMS Olympic|RMS Queen Mary|RMS Queen Elizabeth|Mayflower|Santa María|HMS Bounty|HMS Dreadnought|USS Monitor|CSS Virginia|HMS Belfast|USS Missouri|USS Arizona|HMS Ark Royal|Endurance|Fram|Kon-Tiki|Ra II|Golden Hind|Cutty Sark|Vasa|Mary Rose|Batavia"),
    ("Name a famous battle", "Battle of Marathon|Battle of Thermopylae|Battle of Salamis|Battle of Gaugamela|Battle of Cannae|Battle of Zama|Battle of Actium|Battle of Hastings|Battle of Agincourt|Battle of Crécy|Battle of Waterloo|Battle of Trafalgar|Battle of Austerlitz|Battle of Gettysburg|Battle of Antietam|Battle of the Somme|Battle of Verdun|Battle of Stalingrad|Battle of Midway|Battle of Britain|Battle of El Alamein|Battle of Kursk|Battle of Iwo Jima|Battle of Gallipoli|Battle of the Bulge|Battle of Dien Bien Phu|Battle of Borodino|Battle of Lepanto"),
    ("Name a famous archaeological site", "Stonehenge|Göbekli Tepe|Pompeii|Machu Picchu|Petra|Angkor Wat|Teotihuacan|Chichén Itzá|Tikal|Great Zimbabwe|Easter Island|Moai|Acropolis of Athens|Terracotta Army|Valley of the Kings|Abu Simbel|Palenque|Uxmal|Chavín de Huántar|Mesa Verde|Skara Brae|Çatalhöyük|Persepolis|Hampi|Troy|Knossos|Lascaux|Cahokia|Mohenjo-daro|Harappa"),
    ("Name a type of fabric or textile", "Cotton|Linen|Wool|Silk|Cashmere|Mohair|Alpaca|Angora|Denim|Corduroy|Velvet|Velour|Satin|Sateen|Chiffon|Georgette|Organza|Tulle|Taffeta|Tweed|Flannel|Fleece|Jersey|Muslin|Poplin|Gabardine|Canvas|Brocade|Damask|Seersucker|Gingham|Chambray"),
]


def add_original_answers(prompts: list[dict]) -> int:
    by_id = {p["id"]: p for p in prompts}
    added = 0
    for prompt_id, values in ORIGINAL_ADDITIONS.items():
        prompt = by_id[prompt_id]
        seen = {norm(a["answer"]) for a in prompt["answers"]}
        fresh = []
        for value in values:
            key = norm(value)
            if key and key not in seen:
                seen.add(key)
                fresh.append(value)
        prompt["answers"].extend(tiered(fresh))
        added += len(fresh)
    return added


def main() -> None:
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    # Drop the previous generated challenge layer so this stage can be rerun.
    base = [p for p in bank["prompts"] if not (
        p.get("id", "").startswith("n") and p["id"][1:].isdigit() and int(p["id"][1:]) >= 998
    )]
    add_original_answers(base)
    known = {p["text"].strip().casefold() for p in base}
    seed = []
    for text, raw in NEW_QUESTIONS:
        key_text = text.strip().casefold()
        values = []
        seen = set()
        for item in raw.split("|"):
            item = item.strip()
            key = norm(item)
            if key and key not in seen:
                seen.add(key)
                values.append(item)
        if not 20 <= len(values) <= 35:
            raise ValueError(f"{text}: expected 20–35 unique answers, got {len(values)}")
        if key_text in known:
            continue
        known.add(key_text)
        seed.append({"id": f"n{998 + len(seed)}", "text": text, "answers": tiered(values)})
    result = base + seed
    ids = [p["id"] for p in result]
    assert len(ids) == len(set(ids)), "duplicate IDs"
    for prompt in result:
        keys = [norm(a["answer"]) for a in prompt["answers"]]
        assert len(keys) == len(set(keys)), f"duplicate canonical answer in {prompt['id']}"
        maximum = 55 if prompt["id"].startswith("p") else 35
        assert 1 <= len(prompt["answers"]) <= maximum, f"{prompt['id']} has too many answers"
    bank["prompts"] = result
    BANK.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    extra_original = sum(len(ORIGINAL_ADDITIONS[k]) for k in ORIGINAL_ADDITIONS)
    print(f"Prepared {len(seed)} new curated prompts (n998–n{997 + len(seed)}); added {extra_original} potential original answers before duplicate filtering; base prompts={len(result)}")


if __name__ == "__main__":
    main()
