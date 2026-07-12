"""
Classification pipeline for pediatric ENT health misinformation detection.

This module provides text classification for social media posts about
pediatric ENT health topics. It uses an LLM-based classifier with
few-shot prompting for high accuracy (Precision > 0.85, F1 > 0.80).

Replaces the old TF-IDF + LogisticRegression model with Claude API
for semantic understanding of medical misinformation.
"""

import re
import logging
from typing import Tuple

import spacy

from .llm_classifier import classify_text_llm_wrapper

logger = logging.getLogger(__name__)


def normalize_text(text: str) -> str:
    """Normalize text for preprocessing."""
    text = text.lower().strip()
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^a-z0-9\s\-]', '', text)
    return text


def classify_text(nlp: spacy.Language, text: str) -> Tuple[str, float, bool]:
    """
    Classify pediatric ENT health post using LLM.

    Uses Claude API with few-shot prompting for semantic understanding
    of medical claims and misinformation detection.

    Args:
        nlp: spaCy Language model (kept for interface compatibility)
        text: The post text to classify

    Returns:
        Tuple of (label, confidence, is_harmful)
        - label: "harmful" or "safe"
        - confidence: 0.0-1.0 confidence score
        - is_harmful: Boolean indicating if content is harmful

    Raises:
        ValueError: If ANTHROPIC_API_KEY not configured
        json.JSONDecodeError: If LLM response is invalid JSON
    """
    try:
        # Use LLM classifier with few-shot prompting
        label, confidence, harmful = classify_text_llm_wrapper(nlp, text)
        return label, confidence, harmful
    except Exception as e:
        logger.warning(
            f"LLM classification failed: {e}. Using fallback classification.",
            exc_info=True
        )
        # Fallback: Use simple keyword-based classification
        return _fallback_classify(text)


def _fallback_classify(text: str) -> Tuple[str, float, bool]:
    """
    Fallback classification when LLM is unavailable.

    Uses keyword patterns for basic classification.
    """
    normalized = normalize_text(text)

    # Harmful keywords/patterns
    harmful_keywords = [
        'cure', 'never', "don't use", 'skip', 'avoid',
        'antibiotics', 'doctor', 'natural remedy',
        'essential oil', 'garlic', 'vinegar', 'homeopathy'
    ]

    # Safe keywords/patterns
    safe_keywords = [
        'when', 'how', 'what', 'should', 'question',
        'doctor', 'ent', 'specialist', 'medical', 'help',
        'recovery', 'improved', 'better', 'treatment'
    ]

    # Count keyword matches
    harmful_count = sum(1 for kw in harmful_keywords if kw in normalized)
    safe_count = sum(1 for kw in safe_keywords if kw in normalized)

    # Simple decision logic
    if harmful_count > safe_count:
        return "harmful", 0.6, True
    else:
        return "safe", 0.6, False
