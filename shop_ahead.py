"""Rules-first AgentX agent: normalize slots, search once, narrow, and gate commits."""

from __future__ import annotations

import re
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from search import load_catalogue


FIELD_ALIASES = {
    "category": {
        "running shoes": ("running shoes", "jogging shoes", "jogging sneakers", "running sneakers", "runners", "runner"),
        "sneakers": ("sneakers", "sneaker", "casual sneakers", "casual shoes"),
        "sandals": ("sandals", "sandal", "slides", "slide", "floaters", "floater"),
        "kurtas": ("kurtas", "kurta"),
        "t-shirts": ("t-shirts", "t-shirt", "t shirts", "t shirt", "tshirt", "tshirts", "tee shirts", "tee shirt", "tees", "tee"),
        "shirts": ("shirts", "shirt"),
        "track pants": ("track pants", "trackpants", "trackpant", "joggers", "jogger"),
        "jeans": ("jeans", "jean", "denims", "denim"),
        "backpacks": ("backpacks", "backpack", "rucksacks", "rucksack", "bag pack", "bagpack"),
        "watches": ("watches", "watch", "wrist watch", "wristwatch"),
        "headphones": ("headphones", "headphone", "headsets", "headset"),
        "hoodies": ("hoodies", "hoodie", "hooded sweatshirts", "hooded sweatshirt", "sweatshirts", "sweatshirt"),
        "caps": ("caps", "cap"),
        "dresses": ("dresses", "dress"),
        "jackets": ("jackets", "jacket"),
        "wallets": ("wallets", "wallet"),
    },
    "colour": {
        "black": ("black", "kaala", "kala", "kaali", "kali"),
        "white": ("white", "safed"),
        "red": ("red", "laal", "lal"),
        "blue": ("blue", "neela", "nila", "neeli"),
        "navy": ("navy blue", "navy", "dark blue"),
        "green": ("green", "hara", "hari", "हरा"),
        "olive": ("olive green", "olive"),
        "grey": ("grey", "gray", "slate grey", "slate gray"),
        "brown": ("brown", "bhura", "bhoora", "bhura", "भूरा"),
        "pink": ("pink", "gulabi", "गुलाबी"),
        "yellow": ("yellow", "peela", "pila", "पीला"),
        "maroon": ("maroon",),
        "beige": ("beige",),
        "tan": ("tan",),
        "gold": ("gold", "golden"),
        "silver": ("silver",),
    },
}

SIZE_ALIASES = {
    "XS": ("extra small", "x small", "xs", "x-small"),
    "S": ("small", "s"),
    "M": ("medium", "m"),
    "L": ("large", "l"),
    "XL": ("extra large", "x large", "xl", "x-large"),
    "XXL": ("double extra large", "double xl", "2xl", "xxl", "xx-large"),
}
for _size in ("6", "7", "8", "9", "10", "11", "28", "30", "32", "34", "36"):
    SIZE_ALIASES[_size] = (_size,)
SIZE_ALIASES.update({
    "6": ("six", "6"), "7": ("seven", "7"), "8": ("eight", "8"),
    "9": ("nine", "9"), "10": ("ten", "10"), "11": ("eleven", "11"),
    "28": ("twenty eight", "28"), "30": ("thirty", "30"),
    "32": ("thirty two", "32"), "34": ("thirty four", "34"), "36": ("thirty six", "36"),
})

CORRECTION_RE = re.compile(
    r"\b(?:oops|sorry|actually|wait|rather|correction|i mean|i meant|make that|change that|"
    r"no\s+wait|no\s+no|or rather|nahi|nahin|matlab)\b",
    re.I,
)
MONEY_CUE_RE = re.compile(
    r"\b(?:not\s+more\s+than|no\s+more\s+than|less\s+than|up\s+to|upto|under|below|within|"
    r"maximum|max|budget|se\s+kam|ke\s+andar|ke\s+niche|tak)\b",
    re.I,
)

NUMBER_WORDS = {
    "zero": 0, "one": 1, "a": 1, "an": 1, "ek": 1,
    "two": 2, "do": 2, "three": 3, "teen": 3, "four": 4, "char": 4,
    "five": 5, "paanch": 5, "panch": 5, "six": 6, "chhe": 6,
    "seven": 7, "eight": 8, "aath": 8, "nine": 9, "ten": 10, "das": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "pandrah": 15, "sixteen": 16, "seventeen": 17,
    "satrah": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}


def _phrase_pattern(phrase: str) -> re.Pattern:
    parts = [re.escape(x) for x in re.split(r"[\s-]+", phrase.strip()) if x]
    return re.compile(r"(?<![a-z0-9])" + r"[\s-]+".join(parts) + r"(?![a-z0-9])", re.I)


def _mentions(text: str, mapping: Dict[str, Iterable[str]]) -> List[Tuple[int, int, str]]:
    """Find longest non-overlapping aliases, retaining their order for corrections."""
    found: List[Tuple[int, int, int, str]] = []
    for canonical, aliases in mapping.items():
        for alias in set(aliases):
            for match in _phrase_pattern(alias).finditer(text):
                found.append((match.start(), match.end(), match.end() - match.start(), canonical))
    found.sort(key=lambda x: (x[0], -x[2], x[1]))
    kept: List[Tuple[int, int, str]] = []
    for start, end, _length, canonical in found:
        if any(start < old_end and end > old_start for old_start, old_end, _ in kept):
            continue
        kept.append((start, end, canonical))
    return sorted(kept, key=lambda x: (x[0], x[1]))


def _number_value(words: Sequence[str]) -> Optional[int]:
    """Convert a short English/Hinglish number phrase to an integer."""
    tokens = [w.lower() for w in words if w.lower() not in ("and",)]
    if not tokens:
        return None
    if tokens[0] in ("dhai", "adhai") and len(tokens) > 1 and tokens[1] in ("hazaar", "hazar", "thousand"):
        return 2500
    if tokens[0] in ("saadhe", "sadhe") and len(tokens) > 2 and tokens[2] in ("hazaar", "hazar", "thousand"):
        base = NUMBER_WORDS.get(tokens[1])
        return int((base + 0.5) * 1000) if base is not None else None

    total = current = 0
    consumed = 0
    for token in tokens:
        if token in NUMBER_WORDS:
            current += NUMBER_WORDS[token]
        elif token in ("hundred", "sau"):
            current = (current or 1) * 100
        elif token in ("thousand", "hazaar", "hazar"):
            total += (current or 1) * 1000
            current = 0
        else:
            break
        consumed += 1
    return total + current if consumed else None


def _amount_after(text: str, start: int) -> Optional[Tuple[int, int]]:
    tail = text[start:]
    prefix = re.match(r"\s*(?:(?:rs\.?|rupees?|inr)\s*|₹\s*)*", tail, re.I)
    offset = prefix.end() if prefix else 0
    tail = tail[offset:]
    numeric = re.match(r"(\d[\d,]*(?:\.\d+)?)\s*(k|thousand)?\b", tail, re.I)
    if numeric:
        value = float(numeric.group(1).replace(",", ""))
        if numeric.group(2):
            value *= 1000
        return int(round(value)), offset + numeric.end()
    matches = list(re.finditer(r"[a-z]+", tail.lower()))
    if not matches:
        return None
    words = [m.group() for m in matches]
    # Currency spelling for half-thousands and Hindi number forms.
    if words[:2] == ["dhai", "hazaar"] or words[:2] == ["dhai", "hazar"]:
        return 2500, offset + len(" ".join(words[:2]))
    if words[:2] == ["adhai", "hazaar"] or words[:2] == ["adhai", "hazar"]:
        return 2500, offset + len(" ".join(words[:2]))
    if len(words) >= 3 and words[0] in ("saadhe", "sadhe") and words[2] in ("hazaar", "hazar"):
        base = NUMBER_WORDS.get(words[1])
        if base is not None:
            return int((base + 0.5) * 1000), offset + len(" ".join(words[:3]))
    # Parse only the initial run of number words; stop before the following slot/text.
    run: List[str] = []
    last_end = 0
    for match, word in zip(matches, words):
        between = tail[last_end:match.start()]
        if between and not re.fullmatch(r"[\s,]*", between):
            break
        if word in NUMBER_WORDS or word in ("and", "hundred", "sau", "thousand", "hazaar", "hazar"):
            run.append(word)
            last_end = match.end()
        else:
            break
    amount = _number_value(run)
    return (amount, offset + len(" ".join(run))) if amount is not None else None


def _parse_budget(text: str) -> Optional[int]:
    values = []
    for cue in MONEY_CUE_RE.finditer(text):
        parsed = _amount_after(text, cue.end())
        if parsed:
            values.append((cue.start(), parsed[0]))
    number_tokens = sorted(set(NUMBER_WORDS) | {"hundred", "sau", "thousand", "hazaar", "hazar", "dhai", "adhai", "saadhe", "sadhe"}, key=len, reverse=True)
    number_word = "(?:" + "|".join(re.escape(x) for x in number_tokens) + ")"
    reverse = re.compile(
        rf"(?<![a-z0-9])(?:\d[\d,]*(?:\.\d+)?\s*k?|{number_word}(?:[\s,]+{number_word}){{0,5}})"
        r"(?:\s+rupees?)?\s+(?:tak|se\s+kam|ke\s+andar|ke\s+niche)\b",
        re.I,
    )
    for match in reverse.finditer(text):
        parsed = _amount_after(text, match.start())
        if parsed:
            values.append((match.start(), parsed[0]))
    return max(values)[1] if values else None


def _last_value(text: str, mapping: Dict[str, Iterable[str]]) -> Optional[str]:
    mentions = _mentions(text, mapping)
    return mentions[-1][2] if mentions else None


def _size_value(text: str) -> Optional[str]:
    # Letter sizes and words are unambiguous; numeric sizes require a size/UK/waist cue.
    word_sizes = {size: tuple(a for a in aliases if len(a) > 1)
                  for size, aliases in SIZE_ALIASES.items() if not size.isdigit()}
    mentions = _mentions(text, word_sizes)
    # Single-letter sizes need an adjacent size cue; otherwise contractions such as "it's"
    # and ordinary words can look like a standalone S, M, or L.
    for size in ("S", "M", "L"):
        for m in re.finditer(rf"(?<![a-z0-9]){size}(?![a-z0-9])", text, re.I):
            before = text[max(0, m.start() - 14):m.start()].lower()
            after = text[m.end():m.end() + 14].lower()
            if re.search(r"\b(?:size|uk|waist)\s*$", before) or re.match(r"\s*(?:size|uk|waist)\b", after):
                mentions.append((m.start(), m.end(), size))
    numeric_aliases = {size: aliases for size, aliases in SIZE_ALIASES.items() if size.isdigit()}
    for size, aliases in numeric_aliases.items():
        for alias in aliases:
            pat = _phrase_pattern(alias)
            for m in pat.finditer(text):
                before = text[max(0, m.start() - 14):m.start()].lower()
                after = text[m.end():m.end() + 12].lower()
                if re.search(r"\b(?:size|uk|waist|number|no)\s*$", before) or re.match(r"\s*(?:uk|waist)\b", after):
                    mentions.append((m.start(), m.end(), size))
    # Hindi conversational "das number" means numeric size ten.
    for spoken, canonical in (("das", "10"), ("nine", "9"), ("aath", "8")):
        for m in re.finditer(rf"(?<!\w){spoken}\s+number(?!\w)", text, re.I):
            mentions.append((m.start(), m.end(), canonical))
    # In a correction like "size eight, actually six slides", the corrected number may
    # be followed by the product noun rather than another explicit "size" cue.
    correction = re.compile(r"\b(?:actually|wait|sorry|oops|rather|no\s+no|no\s+wait|i\s+meant|i\s+mean|change\s+that\s+to)\b", re.I)
    number_words = "|".join(sorted((re.escape(x) for x in NUMBER_WORDS), key=len, reverse=True))
    for cue in correction.finditer(text):
        tail = text[cue.end():]
        corrected = re.match(rf"\s*(?:size\s+)?({number_words})\s+(?:slides?|sandals?|shoes?|sneakers?|jeans?|pants?)\b", tail, re.I)
        if corrected:
            canonical = NUMBER_WORDS.get(corrected.group(1).lower())
            if canonical is not None and str(canonical) in SIZE_ALIASES:
                mentions.append((cue.end(), cue.end() + corrected.end(), str(canonical)))
    return sorted(mentions, key=lambda x: (x[0], x[1]))[-1][2] if mentions else None


def parse_filters(text: str, brand_aliases: Dict[str, Iterable[str]]) -> Dict[str, object]:
    category = _last_value(text, FIELD_ALIASES["category"])
    colour = _last_value(text, FIELD_ALIASES["colour"])
    brand = _last_value(text, brand_aliases)
    size = _size_value(text)
    return {"category": category, "colour": colour, "size": size, "brand": brand,
            "max_price": _parse_budget(text)}


class Agent:
    """Anticipatory agent with explicit slot normalization and a conservative commit gate."""

    def __init__(self, tools, gate_config=None):
        self.tools = tools
        self.gate_config = {"max_words": 8, "min_confidence": 0.97}
        if gate_config:
            self.gate_config.update(gate_config)
        catalogue = load_catalogue()
        brands = sorted({p["brand"] for p in catalogue if p.get("brand")}, key=len, reverse=True)
        self.brand_aliases = {brand: (brand,) for brand in brands}
        self.sized_categories = {p["category"] for p in catalogue if p.get("size")}
        # Add catalogue vocabulary as fallbacks, keeping the hand-written synonyms first.
        for field in ("category", "colour"):
            known = {canon.casefold() for canon in FIELD_ALIASES[field]}
            for value in sorted({p[field] for p in catalogue if p.get(field)}, key=len, reverse=True):
                if value.casefold() not in known:
                    FIELD_ALIASES[field][value] = (value,)
        self.catalogue_size = len(catalogue)

    def _parse(self, text: str):
        filters = parse_filters(text, self.brand_aliases)
        category = filters.get("category")
        if category and category not in self.sized_categories:
            filters["size"] = None
        return filters

    def start(self, request_id):
        self.words: List[str] = []
        self.products = None
        self.search_done = False
        self.had_correction = False
        self.committed_early = False
        self.last_filters: Dict[str, object] = {}
        self.last_filter_change_at = 0
        self.last_candidates = []

    def _matching(self, filters: Dict[str, object]):
        if self.products is None:
            return []
        hits = []
        for p in self.products:
            if any(filters.get(key) is not None and str(p[key]).casefold() != str(filters[key]).casefold()
                   for key in ("category", "colour", "size", "brand")):
                continue
            if filters.get("max_price") is not None and int(p["price"]) > int(filters["max_price"]):
                continue
            hits.append(p)
        return hits

    def _maybe_search(self, text: str, filters: Dict[str, object]):
        if self.search_done:
            return
        if filters.get("category") is None and filters.get("colour") is None:
            return
        # One counted broad retrieval retains the catalogue candidates so later corrections
        # can be handled locally without another possibly-wasted search.
        self.products = self.tools.search(query=text, filters=None, k=self.catalogue_size)
        self.search_done = True

    def observe(self, word):
        self.words.append(word)
        text = " ".join(self.words)
        token = str(word).casefold().strip(".,!?;:")
        # A bare "no" commonly starts a correction on the following token ("no, change that").
        # It also appears in "no more than"; treating that as unstable only makes the gate wait.
        self.had_correction = self.had_correction or bool(CORRECTION_RE.search(text)) or token == "no"
        filters = self._parse(text)
        if any(self.last_filters.get(key) != filters.get(key)
               for key in ("category", "colour", "size", "brand", "max_price")):
            self.last_filter_change_at = len(self.words)
        self.last_filters = filters
        self._maybe_search(text, filters)
        candidates = self._matching(filters)
        self.last_candidates = candidates

        filled = sum(filters.get(k) is not None for k in ("category", "colour", "size", "brand", "max_price"))
        confidence = 0.35 + 0.1 * filled
        if len(candidates) == 1:
            confidence = 0.97 if filled >= 4 and not self.had_correction else 0.94
        elif len(candidates) == 0 and self.search_done:
            confidence = 0.2

        # The candidate must be uniquely determined by the current explicit constraints.
        # Corrections make the state unstable, so wait through those requests.
        out = {"filters": filters, "confidence": round(confidence, 3)}
        # The dev set showed that late unique guesses frequently precede a correction or
        # another constraint, while unique matches by word 7 were reliable. Estimate the
        # final request length conservatively, then compare the expected score of committing
        # now with waiting for the final answer. One early commit maximum limits downside.
        expected_total = max(14, len(self.words) + 4)
        early_share_estimate = max(0.0, (expected_total - len(self.words)) / expected_total)
        p_stable = confidence
        commit_delta = p_stable * 0.6 * early_share_estimate - (1.0 - p_stable)
        if (not self.committed_early and len(candidates) == 1 and filled >= 4
                and not self.had_correction and len(self.words) <= self.gate_config["max_words"]
                and len(self.words) > self.last_filter_change_at
                and confidence >= self.gate_config["min_confidence"] and commit_delta > 0):
            out["commit"] = candidates[0]["product_id"]
            self.committed_early = True
        return out

    def finish(self):
        text = " ".join(self.words)
        filters = self._parse(text)
        if not self.search_done:
            self._maybe_search(text, filters)
        candidates = self._matching(filters)
        if candidates:
            q = set(re.findall(r"[a-z0-9]+", text.casefold()))
            def rank(p):
                words = set(re.findall(r"[a-z0-9]+", " ".join(str(p[k]) for k in
                    ("title", "brand", "category", "colour", "size", "description")).casefold()))
                return (-len(q & words), int(p["price"]))
            return min(candidates, key=rank)["product_id"]

        # If an unrecognized expression made exact filtering empty, relax the least reliable
        # inferred slots first. Keep category/colour when possible; the official target is
        # guaranteed to satisfy the shopper's actual constraints.
        relaxed = dict(filters)
        for key in ("max_price", "size", "brand", "colour", "category"):
            relaxed[key] = None
            candidates = self._matching(relaxed)
            if candidates:
                return candidates[0]["product_id"]
        return self.products[0]["product_id"] if self.products else None
