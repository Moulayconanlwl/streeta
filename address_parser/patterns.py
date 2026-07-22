# -*- coding: utf-8 -*-
"""Regex patterns for international building/house number extraction."""

import re

# ── Shared: optional No./nº/nr./#  prefix fragment ───────────────────────
# Used in every pattern that needs to optionally skip an explicit number
# indicator before the digits.  Centralised here so changes propagate to all
# patterns automatically.
_NP = r"(?:no\.?\s*|n[°º\.:]?\s*|nr\.?\s*|n\xfam\.?\s*|n\xba\.?\s*|num\.?\s*|#\s*)"

# ── Shared: compound building number body ────────────────────────────────
# Matches:  12  12A  12-14  12/14  12 1/2  12bis  12ter  12A/B
# Letter suffix:
#   - directly attached (no space): any letter — "12A", "86D"
#   - space-separated: only NON-directional — "12 B" yes, "12 W" no
_NUM_BODY = (
    r"(\d+"
    r"(?:\s*[-/]\s*\d+[a-zA-Z]?)?"                          # range: 12-14, 12/B
    r"(?:\s*(?:bis|ter|quater|quinquies|tris))?"             # French suffixes
    r"(?:[a-zA-Z](?!\w)|\s+(?![NSEWOnsew](?:\s|$))[a-zA-Z](?!\w))?"  # letter suffix, not US cardinal
    r"(?:\s+1/2)?"                                           # half-number: 12 1/2
    r")"
)

# ── PATTERN 1: Optional No./nº prefix normalizer ─────────────────────────
RE_NO_PREFIX = re.compile(
    r"^" + _NP,
    re.IGNORECASE | re.UNICODE,
)

# ── PATTERN 2: Number-first (EN/FR/NL/AR/GR/HE/IN) ───────────────────────
# Handles: "12", "12A", "12bis", "12-14", "12 1/2", "No.5", "N°12"
RE_NUMBER_FIRST = re.compile(
    r"^" + _NP + r"?" + _NUM_BODY + r"(?=[\s,\-/]|$)",
    re.IGNORECASE | re.UNICODE,
)

# ── PATTERN 3: Number-last (DE/IT/ES/PT/Nordic/RU/PL/HU/RO) ─────────────
# Handles: "Via Roma 10", "Hauptstr. 12A", "Calle Mayor, 5", "utca 5/A"
RE_NUMBER_LAST = re.compile(
    r"(?:^|[\s,]+)" + _NP + r"?" +
    r"(\d+(?:\s*[-/]\s*\d+[a-zA-Z]?)?(?:\s*[a-zA-Z](?!\w))?(?:\s*[-/]\s*[a-zA-Z])?)"
    r"\s*$",
    re.IGNORECASE | re.UNICODE,
)

# ── PATTERN 4: Inline No./nº/nr./#  anywhere in string ───────────────────
# Handles: "Atatürk Cad. No:5", "Park Lane, nr. 23", "Beyoğlu No.12A"
# Note: the # branch is kept but Singapore #XX-YY units are masked first.
RE_INLINE_NO = re.compile(
    _NP +
    r"(\d+(?:\s*[-/]\s*\d+[a-zA-Z]?)?(?:\s*[a-zA-Z](?!\w))?)",
    re.IGNORECASE | re.UNICODE,
)

# ── PATTERN 5: After-comma  (PT/BR/IT mixed formats) ─────────────────────
# Handles: "Rua das Flores, 123", "Via Roma, 10 int. 5"
RE_AFTER_COMMA = re.compile(
    r",\s*" + _NP + r"?" +
    r"(\d+(?:\s*[-/]\s*\d+[a-zA-Z]?)?(?:\s*[a-zA-Z](?!\w))?)",
    re.IGNORECASE | re.UNICODE,
)

# ── PATTERN 6: Japanese chome-ban-go ─────────────────────────────────────
RE_JP_CHOME = re.compile(r"(\d+)\u4e01\u76ee(\d+)\u756a(?:\u5730)?(\d+)\u53f7?", re.UNICODE)
RE_JP_SIMPLE = re.compile(r"(\d+)\u756a(?:\u5730)?(\d+)\u53f7?", re.UNICODE)

# ── PATTERN 7: Chinese 号 ─────────────────────────────────────────────────
RE_ZH_NUMBER = re.compile(r"(\d+)\u53f7", re.UNICODE)

# ── PATTERN 8: Korean 번지/호/로/길 ─────────────────────────────────────────
RE_KO_NUMBER = re.compile(r"(\d+)(?:\ub2f8\uc9c0|\ud638|\ub85c|\uae38)", re.UNICODE)

# ── PATTERN 9: Russian dom indicator  д./дом ─────────────────────────────
RE_RU_DOM = re.compile(
    r"(?:\u0434(?:\u043e\u043c)?\.?\s*)(\d+[\u0430-\u044f\u0410-\u042fA-Za-z]?(?:\s*[-/]\s*\d+[\u0430-\u044f\u0410-\u042fA-Za-z]?)?)",
    re.IGNORECASE | re.UNICODE,
)

# ── PATTERN 10: Fallback — any isolated (possibly compound) number ────────
# Captures:  12  12A  12-14  12/14  (last resort, low confidence)
RE_FALLBACK = re.compile(
    r"(?<![a-zA-Z\d])"
    r"(\d+(?:\s*[-/]\s*\d+[a-zA-Z]?)?(?:\s*[a-zA-Z](?!\w))?)"
    r"(?!\d)",
    re.IGNORECASE | re.UNICODE,
)

# ─────────────────────────────────────────────────────────────────────────────
# BLOCKED / MASKED PATTERNS
# Matched text is replaced with spaces of equal length, keeping character
# positions aligned with the original raw_concat string.
# ─────────────────────────────────────────────────────────────────────────────

# ── Floor keyword sets ────────────────────────────────────────────────────
# _FKW_POST: floor keyword that follows the digit  ("3 andar", "4° étage")
_FKW_POST = (
    r"(?:etg|[eé]tage|piso|piano|andar|pavimentos?|pavs?|kat|og|stock"
    r"|floor|level|planta|[Ff]\.?)"
)
# _FKW_PRE: floor/unit keyword that precedes the digit ("Level 27", "Suite 101")
# block/blk: SG/MY "Blk 4" and UK/IE "Block 3" are unit designators, not street numbers
# NOTE: conj/sala deliberately excluded here — they are handled exclusively by
# _FKW_PRE_LIST below (which also matches a single number), to avoid the
# single-number alternative winning over the list alternative in RE_FLOOR.
_FKW_PRE = (
    r"(?:level|floor|[eé]tage|piso|piano|andar|pavimento|pav|kat|og|stock"
    r"|planta|suite|block|blk)"
)
# _FKW_PRE_LIST: keywords known to introduce a run of MULTIPLE suite/room
# numbers in Brazilian addresses, e.g. "CONJ 1401 1402 1403 1404".
# Deliberately narrower than _FKW_PRE — "Level"/"Floor"/"Block" always take
# exactly ONE number, and greedily consuming extra numbers after them would
# swallow a genuine street number that happens to follow (e.g. "Level 33 1
# O'Connell Street" — the "1" is the street number, not part of a list).
_FKW_PRE_LIST = r"(?:conj|sala)"

RE_FLOOR = re.compile(
    r"(?:"
    # digit THEN keyword  ─ existing forms
    # No \s* before ordinal suffix: "1st"/"2nd"/"3rd" — never "553 St" (St = Saint/Street)
    # Optional trailing keyword: "3rd Floor", "7th Floor" masked as one unit
    r"\b\d+(?:st|nd|rd|th)\b(?:\s+" + _FKW_PRE + r"s?\b)?"
    r"|\b\d+[°º.]?\s*(?:(?:ao|a)\s+\d+\s*)?" + _FKW_POST + r"\b"  # 3 andar / 4 ao 10 Pavs.
    r"|\b\d+[°º]"                                         # bare ordinal degree: 4°, 17°
    # keyword THEN digit  ─ NEW: catches Level 27, Suite 101, Piso 4, Level 5&6, Blk 4
    # Single-number form: exactly one digit group after the keyword.
    r"|\b" + _FKW_PRE + r"s?\.?\s+\d+[\w&/-]*"
    # List form: CONJ/SALA specifically may introduce a run of several
    # suite/room numbers, e.g. "CONJ 1401 1402 1403 1404".
    r"|\b" + _FKW_PRE_LIST + r"s?\.?\s+\d+[\w&/-]*(?:\s+\d+[\w&/-]*)*"
    # XF floor notation  ─ NEW: catches 8/F, 24/F., 14/F
    r"|\b\d+\s*/\s*[Ff]\.?"
    # French "La Défense N" business-district sector code  ─ NEW
    # Always a 1-2 digit sector number, never a street number (Paris convention).
    r"|\bla\s+d[ée]fense\s*\d+\b"
    r")",
    re.IGNORECASE | re.UNICODE,
)

# ── PO Box / postal box indicators ───────────────────────────────────────
# FIX: catch "P O Box" (spaces between letters) and mask ALL digit groups
# after the keyword, including hyphenated ones like "PO BOX 11-2172".
RE_POBOX = re.compile(
    r"\b(?:p\.?\s*o\.?\s*box|po\s*box|bp|bo[iî]te\s+postale"
    r"|apartado|casilla|postfach|caixa\s+postal)"
    r"(?:[\s\-]+\d+)+",
    re.IGNORECASE | re.UNICODE,
)

# ── Singapore / Malaysia  #XX-YY  floor-unit notation ───────────────────
# NEW: "#26-01", "# 09-06", "#01-02C", "#15-01" etc.
# Allow optional space after '#' (some addresses use "# 09-06").
# These are NEVER street numbers; they encode floor-unit in SG/MY addresses.
RE_SG_UNIT = re.compile(r"#\s*\d{1,3}-\d+[A-Za-z]?", re.UNICODE)

# ── Ordinals (1er, 2eme, 3ème …) ─────────────────────────────────────────
RE_ORDINAL = re.compile(
    r"\b\d+(?:er|eme|ème|e|st|nd|rd|th)\b",
    re.IGNORECASE,
)