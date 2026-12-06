#!/usr/bin/env python3
"""Offline company-record reconciler.

The implementation deliberately uses only the Python standard library.  It
normalizes records once, generates candidates through several inverted indexes,
then scores only those candidates.
"""
from __future__ import annotations

import csv
import heapq
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime


FIELDS = ["record_id", "name", "jurisdiction", "city", "address_line", "incorporated", "registry_ref", "postal_code", "phone"]
LEGAL = {
    "limited": "ltd", "ltd": "ltd", "incorporated": "inc", "inc": "inc",
    "corporation": "corp", "corp": "corp", "company": "co", "co": "co",
    "societe": "sa", "sarl": "sarl", "gmbh": "gmbh", "llc": "llc",
    "plc": "plc", "pte": "pte", "private": "pvt", "pvt": "pvt",
    "industries": "inds", "industry": "inds", "ind": "inds",
}
LEGAL_SUFFIXES = set(LEGAL.values())
NAME_ALIASES = {
    "brothers": "bros", "brother": "bros", "infrastructure": "infra",
    "infrastruucture": "infra", "technologies": "tech", "technology": "tech",
    "international": "intl", "overseas": "overseas", "aktiengesellschaft": "ag",
    "kabushiki": "", "kaisha": "",
}
NAME_STOPWORDS = {"and", "of", "the", "de", "da", "des", "du"}
NOISE_RE = re.compile(r"(?:https?://|www\.)\S+|\S+@\S+", re.IGNORECASE)
SEPARATOR_RE = re.compile(r"[\W_]+", re.UNICODE)
COMPOUND_LEGAL_RE = re.compile(
    r"\b(?:l\s*\.?\s*l\s*\.?\s*c|p\s*\.?\s*l\s*\.?\s*c|s\s*\.?\s*a\s*\.?\s*r\s*\.?\s*l|p\s*\.?\s*t\s*\.?\s*e|s\s*\.?\s*a|a\s*\.?\s*g|b\s*\.?\s*v|n\s*\.?\s*v|g\s*\.?\s*m\s*\.?\s*b\s*\.?\s*h|k\s*\.?\s*k|l\s*\.?\s*t\s*\.?\s*d\s*\.?\s*a)\b",
    re.IGNORECASE,
)
TOKEN_RE = re.compile(r"[a-z0-9]+")
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y")
COLUMN_ALIASES = {
    "record_id": {"record_id", "id", "entity_id", "company_id"},
    "name": {"name", "company_name", "legal_name", "entity_name"},
    "jurisdiction": {"jurisdiction", "country", "country_code", "jurisdiction_code"},
    "city": {"city", "town", "municipality"},
    "address_line": {"address_line", "address", "registered_address"},
    "incorporated": {"incorporated", "incorporation_date", "registration_date"},
    "registry_ref": {"registry_ref", "company_number", "registration_id", "registry_id"},
    "postal_code": {"postal_code", "postcode", "zip", "zip_code", "postal"},
    "phone": {"phone", "phone_number", "telephone", "tel"},
}


def ascii_fold(value: object) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null"}:
        return ""
    if text.isascii():
        return text.lower()
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def tokens(value: object) -> tuple[str, ...]:
    return tuple(TOKEN_RE.findall(ascii_fold(value)))


def normalize_company_name(value: object) -> tuple[str, ...]:
    """Return stable company-name tokens for blocking and comparison.

    This intentionally performs only broadly reusable operations: remove URLs
    and email noise, normalize common dotted legal forms, fold case/accents,
    remove punctuation, standardize common abbreviations, and drop legal
    suffixes/connective words. Raw source values remain untouched in the input.
    """
    text = ascii_fold(value)
    if not text:
        return ()
    text = NOISE_RE.sub(" ", text)
    text = COMPOUND_LEGAL_RE.sub(lambda m: m.group(0).replace(".", "").replace(" ", ""), text)
    raw = tuple(TOKEN_RE.findall(SEPARATOR_RE.sub(" ", text)))
    mapped = tuple(NAME_ALIASES.get(LEGAL.get(t, t), LEGAL.get(t, t)) for t in raw)
    return tuple(t for t in mapped if t and t not in LEGAL_SUFFIXES and t not in NAME_STOPWORDS)


def normalize_name(value: object) -> tuple[str, tuple[str, ...]]:
    core = normalize_company_name(value)
    if not core:
        core = tokens(value)
    return "".join(core), core


def normalize_text(value: object) -> str:
    return "".join(tokens(value))


def normalize_digits(value: object) -> str:
    return re.sub(r"\D+", "", ascii_fold(value))


def normalize_postal(value: object) -> str:
    return normalize_text(value).upper()


def address_number(value: object) -> str:
    match = re.search(r"\b\d+[a-z]?\b", ascii_fold(value))
    return match.group(0) if match else ""


def soundex(value: object) -> str:
    """Small standard-library Soundex key for a conservative name block."""
    word = re.sub(r"[^a-z]", "", ascii_fold(value))
    if not word:
        return ""
    groups = {"bfpv": "1", "cgjkqsxz": "2", "dt": "3", "l": "4", "mn": "5", "r": "6"}
    codes = {char: code for chars, code in groups.items() for char in chars}
    first = word[0].upper()
    result, previous = first, codes.get(word[0], "")
    for char in word[1:]:
        code = codes.get(char, "")
        if code and code != previous:
            result += code
        previous = code
        if len(result) == 4:
            break
    return (result + "000")[:4]


def parse_date(value: object) -> tuple[int, int, int] | None:
    text = ascii_fold(value)
    if not text:
        return None
    if re.fullmatch(r"\d{4}", text):
        return int(text), 0, 0
    for fmt in DATE_FORMATS:
        try:
            d = datetime.strptime(text, fmt)
            return d.year, d.month, d.day
        except ValueError:
            pass
    return None


def trigrams(value: str) -> set[str]:
    if len(value) < 3:
        return {value} if value else set()
    padded = f"  {value}  "
    return {padded[i:i + 3] for i in range(len(padded) - 2)}


def prepare(rows: list[dict[str, str]]) -> list[dict]:
    result = []
    for row in rows:
        name, name_tokens = normalize_name(row.get("name"))
        address = normalize_text(row.get("address_line"))
        city = normalize_text(row.get("city"))
        jurisdiction = ascii_fold(row.get("jurisdiction")).upper()
        date = parse_date(row.get("incorporated"))
        result.append({
            "id": row["record_id"], "name": name, "name_tokens": frozenset(name_tokens),
            "name_seq": name, "name_trigrams": frozenset(trigrams(name)),
            "address": address, "address_tokens": frozenset(tokens(row.get("address_line"))),
            "city": city, "jurisdiction": jurisdiction, "date": date,
            "registry": normalize_text(row.get("registry_ref")),
            "registry_prefix": normalize_text(row.get("registry_ref"))[:5],
            "postal": normalize_postal(row.get("postal_code")),
            "phone": normalize_digits(row.get("phone")),
            "address_number": address_number(row.get("address_line")),
            "name_soundex": soundex(name_tokens[0] if name_tokens else ""),
        })
    return result


def read_csv(path: str) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        headers = {h.strip().lower(): h for h in (reader.fieldnames or [])}
        rename = {}
        for canonical, aliases in COLUMN_ALIASES.items():
            for alias in aliases:
                if alias in headers:
                    rename[headers[alias]] = canonical
                    break
        missing = {"record_id", "name"} - set(rename.values())
        if missing:
            raise ValueError(f"{path}: missing required columns {sorted(missing)}")
        rows = []
        for source in reader:
            row = {field: "" for field in FIELDS}
            for key, value in source.items():
                row[rename.get(key, key)] = value or ""
            rows.append(row)
        return rows


def profile(rows: list[dict[str, str]]) -> dict[str, object]:
    total = len(rows)
    missing = {field: sum(not str(r.get(field, "")).strip() for r in rows) for field in FIELDS}
    names = [normalize_name(r.get("name"))[0] for r in rows]
    return {
        "rows": total,
        "missing_fraction": {k: round(v / total, 4) if total else 0.0 for k, v in missing.items()},
        "unique_name_fraction": round(len(set(names)) / total, 4) if total else 0.0,
    }


class Matcher:
    def __init__(self, a_rows: list[dict[str, str]], b_rows: list[dict[str, str]]):
        self.a = prepare(a_rows)
        self.b = prepare(b_rows)
        self.indexes: dict[str, dict[object, list[int]]] = {}
        self._build_indexes()

    def _add_index(self, name: str, values):
        index = defaultdict(list)
        for i, value in enumerate(values):
            if value:
                index[value].append(i)
        self.indexes[name] = index

    def _build_indexes(self):
        self._add_index("name", (r["name"] for r in self.b))
        self._add_index("first_last", ((min(r["name_tokens"]), max(r["name_tokens"])) if r["name_tokens"] else None for r in self.b))
        def first_key(r):
            return (r["name_tokens"] and min(r["name_tokens"])[:5]) or ""
        token_counts = Counter(t for r in self.b for t in r["name_tokens"] if len(t) >= 4)
        token_index = defaultdict(list)
        token_prefix_counts = Counter(t[:5] for r in self.b for t in r["name_tokens"] if len(t) >= 5)
        token_prefix_index = defaultdict(list)
        first_counts = Counter(min(r["name_tokens"]) for r in self.b if r["name_tokens"])
        first_index = defaultdict(list)
        ngram_counts = Counter(g for r in self.b for g in r["name_trigrams"])
        ngram_index = defaultdict(list)
        for i, r in enumerate(self.b):
            for t in r["name_tokens"]:
                # Common tokens create huge candidate sets and carry little
                # identity information; rare tokens are high-recall blocks.
                if len(t) >= 4 and token_counts[t] <= 40:
                    token_index[t].append(i)
                if len(t) >= 5 and token_prefix_counts[t[:5]] <= 25:
                    token_prefix_index[t[:5]].append(i)
            if r["name_tokens"]:
                first = min(r["name_tokens"])
                if len(first) >= 4 and first_counts[first] <= 20:
                    first_index[first].append(i)
            for g in r["name_trigrams"]:
                if ngram_counts[g] <= 30:
                    ngram_index[g].append(i)
        self.indexes["token"] = token_index
        self.indexes["token_prefix"] = token_prefix_index
        self.indexes["first_rare"] = first_index
        self.indexes["ngram"] = ngram_index
        # A jurisdiction-assisted first-token block is useful when a name has
        # a typo but the jurisdiction remains reliable.
        jur_index = defaultdict(list)
        for i, r in enumerate(self.b):
            if r["jurisdiction"] and r["name_tokens"]:
                first = min(r["name_tokens"])
                if first_counts[first] <= 50:
                    jur_index[(r["jurisdiction"], first)].append(i)
        self.indexes["jur_first"] = jur_index
        self._add_index("postal", (r["postal"] for r in self.b))
        self._add_index("phone", (r["phone"][-7:] if len(r["phone"]) >= 7 else "" for r in self.b))
        self._add_index("registry_prefix", (r["registry_prefix"] for r in self.b))
        self._add_index("date", (r["date"] if r["date"] else None for r in self.b))
        self._add_index("year_jur", ((r["date"][0], r["jurisdiction"]) if r["date"] and r["jurisdiction"] else None for r in self.b))
        self._add_index("city_number", ((r["city"], r["address_number"]) if r["city"] and r["address_number"] else None for r in self.b))
        self._add_index("soundex_jur", ((r["name_soundex"], r["jurisdiction"]) if r["name_soundex"] and r["jurisdiction"] else None for r in self.b))
        self.ngram_counts = ngram_counts
        self.token_counts = token_counts

    def candidates_for(self, a: dict) -> set[int]:
        c: set[int] = set()
        c.update(self.indexes["name"].get(a["name"], ()))
        if a["postal"]:
            c.update(self.indexes["postal"].get(a["postal"], ()))
        if len(a["phone"]) >= 7:
            c.update(self.indexes["phone"].get(a["phone"][-7:], ()))
        if a["registry_prefix"]:
            c.update(self.indexes["registry_prefix"].get(a["registry_prefix"], ()))
        if a["date"]:
            c.update(self.indexes["date"].get(a["date"], ()))
            if a["jurisdiction"]:
                c.update(self.indexes["year_jur"].get((a["date"][0], a["jurisdiction"]), ()))
        if a["city"] and a["address_number"]:
            c.update(self.indexes["city_number"].get((a["city"], a["address_number"]), ()))
        if a["name_soundex"] and a["jurisdiction"]:
            c.update(self.indexes["soundex_jur"].get((a["name_soundex"], a["jurisdiction"]), ()))
        if a["name_tokens"]:
            ordered = sorted(a["name_tokens"])
            c.update(self.indexes["first_last"].get((ordered[0], ordered[-1]), ()))
            rare_tokens = sorted((t for t in a["name_tokens"] if len(t) >= 4 and t in self.indexes["token"]), key=self.token_counts.get)[:2]
            for t in rare_tokens:
                c.update(self.indexes["token"].get(t, ()))
            prefixes = list({t[:5] for t in a["name_tokens"] if len(t) >= 5 and t[:5] in self.indexes["token_prefix"]})[:3]
            for prefix in prefixes:
                c.update(self.indexes["token_prefix"].get(prefix, ()))
            c.update(self.indexes["first_rare"].get(min(a["name_tokens"]), ()))
            if a["jurisdiction"]:
                c.update(self.indexes["jur_first"].get((a["jurisdiction"], min(a["name_tokens"])), ()))
            rare_grams = sorted((g for g in a["name_trigrams"] if g in self.indexes["ngram"]), key=self.ngram_counts.get)[:8]
            for g in rare_grams:
                c.update(self.indexes["ngram"].get(g, ()))
        return c

    @staticmethod
    def plausible(a: dict, b: dict) -> bool:
        """Cheap prefilter before the relatively expensive edit-distance score."""
        if a["postal"] and a["postal"] == b["postal"]:
            return True
        if len(a["phone"]) >= 7 and a["phone"][-7:] == b["phone"][-7:]:
            return True
        if a["registry"] and a["registry"] == b["registry"]:
            return True
        if a["date"] and a["date"] == b["date"] and a["jurisdiction"] and a["jurisdiction"] == b["jurisdiction"]:
            return True
        if a["city"] and a["address_number"] and (a["city"], a["address_number"]) == (b["city"], b["address_number"]):
            return True
        if a["name"] == b["name"]:
            return True
        if a["name_tokens"] & b["name_tokens"]:
            return True
        if len(a["name_trigrams"] & b["name_trigrams"]) >= 2:
            return True
        # Preserve short/abbreviated names that share a strong leading stem.
        return len(a["name_seq"]) >= 5 and len(b["name_seq"]) >= 5 and a["name_seq"][:5] == b["name_seq"][:5]

    @staticmethod
    def score(a: dict, b: dict) -> tuple[float, str]:
        if not a["name"] or not b["name"]:
            return 0.0, "missing name"
        ta, tb = a["name_tokens"], b["name_tokens"]
        token_j = len(ta & tb) / len(ta | tb) if ta and tb else 0.0
        tri_a, tri_b = a["name_trigrams"], b["name_trigrams"]
        tri_j = len(tri_a & tri_b) / len(tri_a | tri_b) if tri_a and tri_b else 0.0
        # Set-based similarities are substantially faster than edit distance
        # and are robust to reordered/abbreviated company tokens.
        length_sim = min(len(a["name_seq"]), len(b["name_seq"])) / max(len(a["name_seq"]), len(b["name_seq"]))
        score = 0.42 * token_j + 0.43 * tri_j + 0.15 * length_sim
        reasons = [f"name={score:.3f}"]
        if a["jurisdiction"] and b["jurisdiction"]:
            score += 0.10 if a["jurisdiction"] == b["jurisdiction"] else -0.14
            reasons.append("jur=agree" if a["jurisdiction"] == b["jurisdiction"] else "jur=conflict")
        if a["city"] and b["city"]:
            city = 1.0 if a["city"] == b["city"] else 0.0
            score += 0.06 * city
            reasons.append(f"city={city:.2f}")
        if a["address"] and b["address"]:
            addr_tokens = a["address_tokens"] & b["address_tokens"]
            addr_union = a["address_tokens"] | b["address_tokens"]
            addr = len(addr_tokens) / len(addr_union) if addr_union else 0.0
            score += 0.10 * addr
            reasons.append(f"addr={addr:.2f}")
        if a["date"] and b["date"]:
            if a["date"] == b["date"]:
                score += 0.08
                reasons.append("date=exact")
            elif a["date"][0] == b["date"][0] and (a["date"][1] == 0 or b["date"][1] == 0):
                score += 0.03
                reasons.append("date=year")
            elif a["date"][0] != b["date"][0]:
                score -= 0.06
                reasons.append("date=conflict")
        if a["registry"] and b["registry"] and a["registry"] == b["registry"]:
            score += 0.12
            reasons.append("registry=exact")
        if a["postal"] and b["postal"] and a["postal"] == b["postal"]:
            score += 0.10
            reasons.append("postal=exact")
        if len(a["phone"]) >= 7 and len(b["phone"]) >= 7 and a["phone"][-7:] == b["phone"][-7:]:
            score += 0.12
            reasons.append("phone=exact")
        if a["address_number"] and a["address_number"] == b["address_number"]:
            score += 0.04
            reasons.append("address_number=exact")
        return max(0.0, min(1.0, score)), ";".join(reasons)

    def match(self, threshold: float = 0.76, margin: float = 0.035, return_stats: bool = False):
        output = []
        candidate_count = 0
        accepted_scores = {}
        for ai, a in enumerate(self.a):
            candidates = self.candidates_for(a)
            candidate_count += len(candidates)
            plausible = [bi for bi in candidates if self.plausible(a, self.b[bi])]
            # Rank with cheap set arithmetic first. This bounds the expensive
            # SequenceMatcher work even when a blocking key is common.
            def cheap_key(bi):
                b = self.b[bi]
                overlap = len(a["name_tokens"] & b["name_tokens"])
                tri = len(a["name_trigrams"] & b["name_trigrams"])
                same_jur = int(bool(a["jurisdiction"] and a["jurisdiction"] == b["jurisdiction"]))
                same_city = int(bool(a["city"] and a["city"] == b["city"]))
                return (overlap, tri, same_jur, same_city, -abs(len(a["name_seq"]) - len(b["name_seq"])))
            shortlist_size = 8 if len(candidates) > 250 else 6
            plausible = heapq.nlargest(shortlist_size, plausible, key=cheap_key)
            scored = sorted(((self.score(a, self.b[bi])[0], bi) for bi in plausible), reverse=True)
            if not scored:
                continue
            best_score, best_bi = scored[0]
            second = scored[1][0] if len(scored) > 1 else 0.0
            # Strong exact identifiers can override ambiguity; otherwise require a margin.
            exact_name = a["name"] and self.b[best_bi]["name"] == a["name"]
            exact_registry = a["registry"] and self.b[best_bi]["registry"] == a["registry"]
            if best_score >= threshold and (exact_name or exact_registry or best_score - second >= margin):
                output.append((a["id"], self.b[best_bi]["id"]))
                accepted_scores[(a["id"], self.b[best_bi]["id"])] = best_score
        output.sort()
        if return_stats:
            return output, {"candidate_count": candidate_count, "accepted_count": len(output), "scores": accepted_scores}
        return output


def write_matches(path: str, pairs: list[tuple[str, str]]):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerows(pairs)


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print("Usage: reconciler.py register_a.csv register_b.csv matches.csv", file=sys.stderr)
        return 2
    a, b = read_csv(argv[1]), read_csv(argv[2])
    pairs = Matcher(a, b).match()
    write_matches(argv[3], pairs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
