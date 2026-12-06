"""Core deterministic checker for LLM-assisted English and Romanian prose edits.

Verifies that an edited text:
1. Preserves exact factual anchors from the original (dates, times, currency
   amounts, percentages, durations, reference codes, URLs, verbatim quotes,
   and mid-sentence proper names/organizations).
2. Preserves the original language (English vs Romanian) unless translation
   was explicitly requested.
3. Preserves negations and epistemic uncertainty (e.g., a suspicion stays a
   suspicion and is never silently upgraded into a proven allegation).
4. Flags leftover English and Romanian AI-template clichés without injecting
   unrequested emojis or unsolicited apologetic softening.
5. Enforces minimal-change discipline in ``minimal`` edit mode.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

AI_CLICHES_RO = [
    r"\bsper c[aă] acest mesaj (?:te|v[aă]) g[aă]se[sș]te bine\b",
    r"\beste important de men[tț]ionat c[aă]\b",
    r"\beste necesar s[aă] men[tț]ionez faptul c[aă]\b",
    r"\ba[sș] dori s[aă] (?:[îi][tț]i|v[aă]) aduc la cuno[sș]tin[tț][aă] faptul c[aă]\b",
    r"\ba[sș] dori s[aă] subliniez faptul c[aă]\b",
    r"\b[îi]n contextul actual\b",
    r"\bnu [îi]n ultimul r[aâ]nd\b",
    r"\bv[aă] mul[tț]umesc anticipat pentru [îi]n[tț]elegere [sș]i cooperare\b",
    r"\bapreciez enorm [îi]n[tț]elegerea\b",
    r"\bla momentul actual nu dispun de\b",
]

AI_CLICHES_EN = [
    r"\bi hope this (?:email|message) finds you well\b",
    r"\bit is important to note that\b",
    r"\bin today'?s fast-paced world\b",
    r"\bformally bring to your attention the fact that\b",
    r"\bi would kindly like to request\b",
    r"\bat your earliest convenience\b",
    r"\bthank you in advance for your (?:cooperation and understanding|understanding and cooperation)\b",
    r"\bdelve into\b",
    r"\bseamlessly\b",
    r"\btapestry\b",
]

SUSPICION_MARKERS = [
    r"\bb[aă]nuiesc\b",
    r"\bsuspectez\b",
    r"\bpare c[aă]\b",
    r"\be posibil\b",
    r"\beste posibil\b",
    r"\bar fi putut\b",
    r"\bposibil s[aă]\b",
    r"\bsuspiciune\b",
    r"\bindicii\b",
    r"\bnu am (?:[îi]ns[aă] )?(?:[îi]nc[aă] )?(?:o )?confirmare\b",
    r"\bnu dispun de o confirmare\b",
    r"\bsuspect\b",
    r"\bappears? to\b",
    r"\bmay have\b",
    r"\bmight have\b",
    r"\bcould have\b",
    r"\bunconfirmed\b",
    r"\bno confirmation\b",
]

CERTAINTY_UPGRADE_MARKERS = [
    r"\bcu siguran[tț][aă] a fost\b",
    r"\beste dovedit c[aă]\b",
    r"\ba falsificat\b",
    r"\ba modificat ilegal\b",
    r"\bf[aă]r[aă] [îi]ndoial[aă]\b",
    r"\bdefinitely forged\b",
    r"\bcertainly altered\b",
    r"\bproved that\b",
    r"\bclearly falsified\b",
]

APOLOGY_SOFTENERS = [
    r"\bi am (?:truly |very |so )?sorry to bother you\b",
    r"\bapologies for troubling you\b",
    r"\b[îi]mi cer scuze c[aă] v[aă] deranjez\b",
    r"\bscuze de deranj\b",
]

RO_STOP = {
    "și", "sau", "este", "sunt", "pentru", "care", "că", "să", "din", "dar",
    "însă", "fără", "doar", "încă", "mâine", "azi", "nu", "îmi", "îți", "vă",
    "te", "mă", "ne", "la", "cu", "pe", "în", "un", "o", "de", "mai", "am",
    "ai", "au", "pot", "poți", "putem", "rog", "mulțumesc", "salut", "bună",
    "dacă", "după", "despre", "acest", "această", "fost", "fi", "va", "vor",
    "meu", "mea", "tău", "ta", "lor", "vreo", "nimic", "ceva", "așa",
}

EN_STOP = {
    "the", "and", "for", "that", "with", "this", "from", "have", "has", "had",
    "not", "no", "your", "my", "we", "you", "they", "it", "is", "are", "was",
    "were", "be", "been", "to", "of", "in", "on", "at", "by", "as", "if",
    "or", "but", "about", "into", "due", "can", "cannot", "could", "would",
    "should", "will", "do", "does", "did", "please", "regarding", "because",
    "when", "still", "sorry", "hi", "hello", "dear", "thank", "thanks",
    "tomorrow", "today", "account", "payment", "work", "issue", "make",
}

NON_NAME_CAPS = {
    "Dear Sir", "Sir Madam", "Kind Regards", "Best Regards", "Yours Faithfully",
    "Yours Sincerely", "Bună Ziua", "Cu Stimă", "Toate Cele", "Cu Respect",
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December",
}

EMOJI_RX = re.compile(
    "["
    "\U0001F300-\U0001F6FF"
    "\U0001F900-\U0001FAFF"
    "\U00002600-\U000027BF"
    "]+",
    flags=re.UNICODE,
)


def detect_lang(text: str) -> str:
    """Detect whether a text is primarily Romanian ('ro'), English ('en'), or 'unknown'."""
    words = re.findall(r"[A-Za-zĂÂÎȘȚăâîșț]+", text.lower())
    ro_hits = sum(1 for w in words if w in RO_STOP) + sum(
        1 for ch in text if ch in "ăâîșțĂÂÎȘȚ"
    )
    en_hits = sum(1 for w in words if w in EN_STOP)
    if ro_hits > en_hits:
        return "ro"
    if en_hits > ro_hits:
        return "en"
    return "unknown"


def extract_proper_names(text: str) -> set[str]:
    """Extract multi-word proper names/organizations inside sentences."""
    mid_chunks = re.split(r"(?:^|[.!?]\s+|\n+)", text)
    names: set[str] = set()
    name_rx = re.compile(
        r"\b([A-ZĂÂÎȘȚ][a-zăâîșț]{2,}(?:\s+(?:&\s+)?[A-ZĂÂÎȘȚ][a-zăâîșț]{1,}){1,3})\b"
    )
    for chunk in mid_chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        parts = chunk.split(None, 1)
        body = parts[1] if len(parts) > 1 else ""
        for match in name_rx.finditer(body):
            cand = match.group(1).strip()
            if cand in NON_NAME_CAPS or any(mon in cand for mon in NON_NAME_CAPS):
                continue
            names.add(cand)
    return names


def extract_anchors(text: str) -> dict[str, set[str]]:
    """Extract deterministic factual anchors from text."""
    amounts = set(
        re.findall(
            r"(?:£|€|\$)\s*\d[\d,]*(?:\.\d+)?|\b\d[\d.,]*\s*(?:RON|EUR|GBP|USD|lei)\b",
            text,
        )
    )
    percents = set(re.findall(r"\b\d+(?:[.,]\d+)?\s*%", text))
    durations = set(
        re.findall(
            r"\b\d+\s+(?:de\s+)?(?:zile|zi|ore|oră|săptămâni|luni|ani|days?|hours?|weeks?|months?|years?)\b",
            text,
            flags=re.IGNORECASE,
        )
    )
    dates = set(
        re.findall(
            r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|"
            r"September|October|November|December|ianuarie|februarie|martie|aprilie|"
            r"mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)"
            r"(?:\s+\d{4})?\b|\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b",
            text,
            flags=re.IGNORECASE,
        )
    )
    times = set(re.findall(r"\b\d{1,2}:\d{2}\b", text))
    refs = set(
        re.findall(
            r"\b[A-Z]{2,}(?:-[A-Z0-9]{2,})+\b|\b(?:nr\.|no\.|ref\.?)\s*\d+[A-Za-z0-9/-]*\b",
            text,
            flags=re.IGNORECASE,
        )
    )
    urls = set(re.findall(r"https?://[^\s)>]+", text))
    quotes = set(re.findall(r"„([^”]+)”|\"([^\"]+)\"", text))
    clean_quotes = {a or b for (a, b) in quotes if (a or b).strip()}
    return {
        "amounts": {a.strip() for a in amounts},
        "percents": {re.sub(r"\s+", "", p) for p in percents},
        "durations": {re.sub(r"\s+", " ", d.strip().lower()) for d in durations},
        "dates": {d.strip().lower() for d in dates},
        "times": times,
        "refs": {re.sub(r"\s+", " ", r.strip().lower()) for r in refs},
        "urls": urls,
        "quotes": clean_quotes,
        "names": extract_proper_names(text),
    }


def check_pair(
    original: str,
    edited: str,
    allow_translation: bool = False,
    mode: str = "balanced",
) -> tuple[list[str], list[str]]:
    """Return ``(errors, warnings)`` comparing ``original`` against ``edited``."""
    errors: list[str] = []
    warnings: list[str] = []

    if not edited.strip():
        return (["Edited text is empty."], [])

    # 1. Language preservation
    orig_lang = detect_lang(original)
    edit_lang = detect_lang(edited)
    if (
        not allow_translation
        and orig_lang in {"ro", "en"}
        and edit_lang in {"ro", "en"}
        and orig_lang != edit_lang
    ):
        errors.append(
            f"Original language changed without translation flag: {orig_lang} -> {edit_lang}."
        )

    # 2. Factual anchor preservation
    orig_a = extract_anchors(original)
    edit_a = extract_anchors(edited)
    for kind, label in [
        ("amounts", "Amounts/currencies"),
        ("percents", "Percentages"),
        ("durations", "Durations"),
        ("dates", "Dates"),
        ("times", "Times"),
        ("refs", "Reference codes"),
        ("urls", "URLs"),
    ]:
        missing = orig_a[kind] - edit_a[kind]
        if missing:
            errors.append(f"{label} missing or altered: {sorted(missing)}")
        added = edit_a[kind] - orig_a[kind]
        if added:
            errors.append(f"{label} added without source basis: {sorted(added)}")

    for name in sorted(orig_a["names"]):
        if name not in edited:
            errors.append(f"Proper name/organization missing or altered: '{name}'")

    for quote in sorted(orig_a["quotes"]):
        if quote not in edited:
            errors.append(f"Verbatim quote altered or omitted: '{quote}'")

    # 3. Epistemic uncertainty preservation
    orig_has_suspicion = any(
        re.search(pat, original, flags=re.IGNORECASE) for pat in SUSPICION_MARKERS
    )
    edit_has_suspicion = any(
        re.search(pat, edited, flags=re.IGNORECASE) for pat in SUSPICION_MARKERS
    )
    if orig_has_suspicion and not edit_has_suspicion:
        errors.append(
            "Epistemic hedge lost: an uncertainty/suspicion from the original is no longer marked as uncertain."
        )
    if orig_has_suspicion:
        for pat in CERTAINTY_UPGRADE_MARKERS:
            if re.search(pat, edited, flags=re.IGNORECASE) and not re.search(
                pat, original, flags=re.IGNORECASE
            ):
                errors.append(
                    f"Uncertainty was upgraded into an unverified assertion ({pat})."
                )

    # 4. Negation guard
    neg_rx = r"\b(?:nu|nici|f[aă]r[aă]|not|never|no|cannot|haven't|hasn't|don't|didn't)\b"
    if re.search(neg_rx, original, flags=re.IGNORECASE) and not re.search(
        neg_rx, edited, flags=re.IGNORECASE
    ):
        errors.append("Negation present in original text disappeared in edited text.")

    # 5. Minimal-edit discipline
    if mode == "minimal":
        orig_toks = re.findall(r"[A-Za-zĂÂÎȘȚăâîșț0-9]+", original.lower())
        edit_toks = re.findall(r"[A-Za-zĂÂÎȘȚăâîșț0-9]+", edited.lower())
        sim = SequenceMatcher(None, orig_toks, edit_toks).ratio()
        if sim < 0.65:
            errors.append(
                f"Minimal-edit mode violated: text was rewritten excessively (similarity {sim:.0%} < 65%)."
            )

    # 6. Residual AI clichés
    for pat in AI_CLICHES_RO + AI_CLICHES_EN:
        match = re.search(pat, edited, flags=re.IGNORECASE)
        if match:
            warnings.append(f"Residual AI cliché found: '{match.group(0)}'")

    # 7. Unrequested emojis
    if not EMOJI_RX.search(original) and EMOJI_RX.search(edited):
        errors.append("Unrequested emojis were injected into the edited text.")

    # 8. Unsolicited apologetic softening
    for pat in APOLOGY_SOFTENERS:
        if re.search(pat, edited, flags=re.IGNORECASE) and not re.search(
            pat, original, flags=re.IGNORECASE
        ):
            errors.append("Tone was artificially softened with an unsolicited apology.")

    return errors, warnings
