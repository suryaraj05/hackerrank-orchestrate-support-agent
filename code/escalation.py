import re

# Fast path: keywords that indicate immediate high risk (whole-word / phrase match only —
# substring checks falsely match e.g. "sue" inside "issue").

_WORD_KEYWORDS = [
    "fraud", "unauthorized", "stolen", "chargeback",
    "hacked", "compromised", "breach",
    "gdpr", "legal", "lawsuit", "sue",
    "outage",
]
_PHRASE_KEYWORDS = [
    "site down",
    "critical failure",
    "identity theft",
    "identity stolen",
    "stolen identity",
    "my identity",
]

# Backwards compat for imports that iterate keywords (tests / tooling)
CRITICAL_KEYWORDS = _WORD_KEYWORDS + _PHRASE_KEYWORDS


def has_critical_keyword(text: str) -> bool:
    """True if text contains a high-risk keyword as a whole word or phrase."""
    t = (text or "").lower()
    for phrase in _PHRASE_KEYWORDS:
        if phrase in t:
            return True
    for w in _WORD_KEYWORDS:
        if re.search(rf"\b{re.escape(w)}\b", t):
            return True
    return False
