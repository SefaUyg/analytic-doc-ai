"""
PII (Personally Identifiable Information) filtering using Microsoft Presidio.
Falls back to regex-based masking if Presidio models are unavailable.
"""
import logging
import re

logger = logging.getLogger(__name__)

_PRESIDIO_AVAILABLE = False
_analyzer = None
_anonymizer = None

try:
    from presidio_analyzer import AnalyzerEngine
    from presidio_anonymizer import AnonymizerEngine

    _analyzer = AnalyzerEngine()
    _anonymizer = AnonymizerEngine()
    _PRESIDIO_AVAILABLE = True
    logger.info("Presidio PII engine loaded successfully.")
except Exception as e:
    logger.warning("Presidio not available, falling back to regex PII filter: %s", e)


_REGEX_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"), "<EMAIL>"),
    (re.compile(r"\b(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"), "<PHONE>"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "<SSN>"),
    (re.compile(r"\b(?:IBAN\s?)?[A-Z]{2}\d{2}[A-Z0-9]{1,30}\b"), "<IBAN>"),
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "<CARD_NUMBER>"),
]

DEFAULT_ENTITIES = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE", "CREDIT_CARD"]


def filter_pii(text: str, entities: list[str] | None = None) -> str:
    """
    Mask PII in the given text.

    Tries Presidio first; falls back to regex patterns.
    """
    if not text:
        return text

    if _PRESIDIO_AVAILABLE and _analyzer and _anonymizer:
        return _presidio_filter(text, entities or DEFAULT_ENTITIES)
    return _regex_filter(text)


def _presidio_filter(text: str, entities: list[str]) -> str:
    try:
        results = _analyzer.analyze(text=text, entities=entities, language="en")
        anonymized = _anonymizer.anonymize(text=text, analyzer_results=results)
        return anonymized.text
    except Exception as e:
        logger.warning("Presidio filter error: %s. Falling back to regex.", e)
        return _regex_filter(text)


def _regex_filter(text: str) -> str:
    for pattern, replacement in _REGEX_PATTERNS:
        text = pattern.sub(replacement, text)
    return text
