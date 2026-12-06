"""
    Deterministic, offline transcript polishing.

    Raw transcript  = exactly what the ASR heard (never modified).
    Polished        = same words with readable punctuation / casing.

    Rules (meaning is never changed):
        * drops only pure filler sounds (um, uh, hmm ...) and exact stutters of
          tiny function words ("the the")
        * technical terms are protected: URLs, paths, flags, snake_case,
          camelCase, ALLCAPS, anything with digits / dots / slashes / backticks
        * capitalises sentence starts and the pronoun "I" (Latin script only)
        * adds a closing . ? or । only when the ASR left the sentence open
        * a safety check falls back to the raw text if any real word changed
"""

import re
from dataclasses import dataclass

_FILLERS : set[str] = {"um", "umm", "uh", "uhh", "er", "erm", "ah", "hmm", "hm", "mmm", "mm"}

_STUTTER_WORDS : set[str] = {
    "the", "a", "an", "to", "of", "in", "is", "it", "and", "i", "we", "you", "so",
    "hai", "ka", "ki", "ko", "se", "ne", "me", "mein", "aur", "ye", "yeh", "woh", "toh",
}

_QUESTION_STARTERS : set[str] = {
    "what", "why", "how", "when", "where", "who", "whom", "whose", "which",
    "can", "could", "should", "would", "will", "is", "are", "am", "do", "does", "did",
    "was", "were", "have", "has", "kya", "kaise", "kyun", "kyon", "kab", "kahan",
    "kaun", "kitna", "kitne", "kitni", "kaha",
}

_DEVANAGARI_RANGE : re.Pattern = re.compile(r"[\u0900-\u097F]")
_SENTENCE_END     : re.Pattern = re.compile(r"[.!?\u0964\u2026][\"')\]]*$")

_PROTECT : re.Pattern = re.compile(
    r"""
    `[^`]*`                                   # `inline code`
    | https?://\S+ | www\.\S+                 # URLs
    | [\w.+-]+@[\w-]+\.[\w.-]+                # e-mail
    | (?:[A-Za-z]:)?[\\/][\w.\\/~-]+          # paths
    | --?[A-Za-z][\w-]*                       # CLI flags
    | \b\w*[A-Za-z]\w*[_.]\w+\b               # snake_case / dotted names / file.ext
    | \b[a-z]+(?:[A-Z][a-z0-9]*)+\b           # camelCase
    | \b[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*)+\b   # PascalCase
    | \b[A-Z]{2,}[A-Za-z0-9]*\b               # API, JSON, HTTP2
    | \b\w*\d\w*\b                            # anything with digits (v2, 3.12, gpt4)
    """,
    re.VERBOSE,
)


@dataclass
class PolishedTranscript:

    text            : str
    changed         : bool
    fellBackToRaw   : bool = False


def _protect(text : str) -> tuple[str, list[str]]:

    saved : list[str] = []

    def stash(match : re.Match) -> str:

        saved.append(match.group(0))

        return f"\u2063{len(saved) - 1}\u2063"      # invisible-separator placeholder

    return _PROTECT.sub(stash, text), saved


def _restore(text : str, saved : list[str]) -> str:

    return re.sub(r"\u2063(\d+)\u2063", lambda m: saved[int(m.group(1))], text)


def _wordKey(text : str) -> list[str]:

    return re.findall(r"\w+", text.lower())


def _removeFillersAndStutters(text : str) -> str:

    words : list[str] = text.split()

    kept : list[str] = []

    for word in words:

        bare : str = re.sub(r"\W+", "", word).lower()

        if bare in _FILLERS:

            continue

        if kept:

            previousBare : str = re.sub(r"\W+", "", kept[-1]).lower()

            if bare and bare == previousBare and bare in _STUTTER_WORDS:

                continue

        kept.append(word)

    return " ".join(kept)


def _capitalise(text : str) -> str:

    def upperFirst(match : re.Match) -> str:

        return match.group(1) + match.group(2).upper()

    # sentence starts
    text = re.sub(r"(^\s*)([a-z])", upperFirst, text)
    text = re.sub(r"([.!?]\s+)([a-z])", upperFirst, text)

    # standalone pronoun "i" (also i'm / i'll / i've / i'd)
    text = re.sub(r"\bi\b(?=(?:'(?:m|ll|ve|d))?\b)", "I", text)

    return text


def _closePunctuation(text : str) -> str:

    stripped : str = text.rstrip()

    if not stripped or _SENTENCE_END.search(stripped):

        return stripped

    stripped = stripped.rstrip(",;:-")

    firstWordMatch = re.match(r"\W*(\w+)", stripped)

    firstWord : str = firstWordMatch.group(1).lower() if firstWordMatch else ""

    if _DEVANAGARI_RANGE.search(stripped[-1:]):

        return stripped + ("?" if firstWord in _QUESTION_STARTERS else "\u0964")

    return stripped + ("?" if firstWord in _QUESTION_STARTERS else ".")


def polishTranscript(rawText : str) -> PolishedTranscript:

    raw : str = rawText.strip()

    if not raw:

        return PolishedTranscript(text = "", changed = False)

    working : str = re.sub(r"\s+", " ", raw)
    working = re.sub(r"\s+([,.!?;:\u0964])", r"\1", working)          # no space before punctuation
    working = re.sub(r"([,;:])(?=\S)(?![\d])", r"\1 ", working)         # space after , ; :

    protectedText, saved = _protect(working)

    protectedText = _removeFillersAndStutters(protectedText)
    protectedText = _capitalise(protectedText)
    protectedText = _closePunctuation(protectedText)

    polished : str = _restore(protectedText, saved).strip()

    # Safety net: only fillers / exact stutters may disappear, no other word may change.
    expected : list[str] = [
        word for word in _wordKey(raw) if word not in _FILLERS
    ]

    actual : list[str] = _wordKey(polished)

    def collapse(words : list[str]) -> list[str]:

        result : list[str] = []

        for word in words:

            if result and result[-1] == word and word in _STUTTER_WORDS:

                continue

            result.append(word)

        return result

    if collapse(expected) != collapse(actual):

        return PolishedTranscript(text = raw, changed = False, fellBackToRaw = True)

    return PolishedTranscript(text = polished, changed = polished != raw)
