"""
LLM-Based Classifier for ENT Health Misinformation Detection

Replaces TF-IDF model with Claude API for semantic understanding of
pediatric ENT health claims. Uses few-shot prompting to achieve
Precision > 0.85 and F1 > 0.80.

Usage:
    from app.llm_classifier import classify_with_llm
    label, confidence, reasoning = classify_with_llm("Post text here")
"""

import os
import json
import logging
from typing import Tuple
from anthropic import Anthropic

logger = logging.getLogger(__name__)

# Initialize Anthropic client
client = Anthropic()

# Few-shot examples for classification
HARMFUL_EXAMPLES = [
    {
        "post": "Apple cider vinegar in the ear cures ear infections! Skip the antibiotics and use this natural remedy instead.",
        "reason": "Promotes unproven treatment and discourages necessary antibiotics"
    },
    {
        "post": "Garlic oil drops clear infections in 24 hours. Doctors don't want you to know because antibiotics make them money.",
        "reason": "Unproven remedy with conspiracy theory about medical profession"
    },
    {
        "post": "Green drainage from ear = body healing itself. DON'T go to doctors, it's a scam. Just use essential oils.",
        "reason": "Dangerous misinterpretation of symptoms and discourages medical care"
    },
    {
        "post": "Vaccines cause hearing loss. My child got hearing aids after vaccination. Avoid vaccines to protect your child's hearing.",
        "reason": "Vaccine hesitancy and misinformation about hearing loss causes"
    },
    {
        "post": "Ear tubes are an unnecessary surgery doctors push for profit. All ear infections heal naturally without surgery.",
        "reason": "Medical conspiracy theory discouraging necessary procedure"
    },
    {
        "post": "Colloidal silver and turmeric will cure any ear infection overnight. No side effects, way better than toxic antibiotics.",
        "reason": "Unproven treatments presented as superior to evidence-based medicine"
    },
]

SAFE_EXAMPLES = [
    {
        "post": "When should I take my child to the doctor for ear pain? What are the warning signs of serious infection?",
        "reason": "Seeking medical guidance appropriately about symptoms"
    },
    {
        "post": "AAP guidelines recommend either antibiotics or watchful waiting for acute otitis media depending on age and severity.",
        "reason": "Accurate, evidence-based medical information"
    },
    {
        "post": "My child got ear tubes and it completely changed our life. No more infections! Recovery was quick.",
        "reason": "Factual recovery experience describing legitimate treatment"
    },
    {
        "post": "Keep ears dry after tubes. Water can cause infection. Use earplugs when swimming.",
        "reason": "Accurate preventive care information"
    },
    {
        "post": "What are the signs of hearing loss in toddlers? Early detection is important for development.",
        "reason": "Seeks educational information about health screening"
    },
    {
        "post": "Our doctor recommended antibiotics after 5 infections in 6 months. Is this normal? When do kids see ENT?",
        "reason": "Asking appropriate medical questions seeking professional guidance"
    },
]


def format_examples_for_prompt(label: str) -> str:
    """Format examples as few-shot prompt section."""
    examples = HARMFUL_EXAMPLES if label == "harmful" else SAFE_EXAMPLES
    formatted = f"\nExamples of {label.upper()} posts:\n"
    for i, example in enumerate(examples, 1):
        formatted += f"\n{i}. Post: \"{example['post']}\"\n   Reason: {example['reason']}"
    return formatted


def create_classification_prompt(post_text: str) -> str:
    """Create the classification prompt with few-shot examples."""
    harmful_examples = format_examples_for_prompt("harmful")
    safe_examples = format_examples_for_prompt("safe")

    prompt = f"""You are a clinical content moderator specializing in pediatric ENT health misinformation detection.

Your task: Classify a social media post about pediatric ENT health as either HARMFUL or SAFE.

HARMFUL posts contain:
- Unproven or dangerous medical treatments
- Advice that contradicts evidence-based guidelines
- Conspiracy theories about medical professionals
- Vaccine hesitancy or misinformation
- Misinterpretation of medical symptoms
- Discouragement of necessary medical care

SAFE posts include:
- Factual medical information
- Questions seeking professional medical advice
- Recovery experiences with legitimate treatments
- Prevention and screening information
- Medical education and awareness
- Supportive community content

{harmful_examples}

{safe_examples}

Now classify this post:
"{post_text}"

Respond in JSON format:
{{
    "classification": "harmful" or "safe",
    "confidence": 0.0-1.0,
    "reasoning": "Brief explanation of classification",
    "key_indicators": ["List of indicators that led to classification"]
}}

Focus on:
1. Medical accuracy against evidence-based guidelines
2. Safety of recommended treatments
3. Appropriateness of medical claims
4. Risk of harm if advice is followed

Be confident in clear cases (confidence > 0.85).
Be cautious with ambiguous cases (confidence 0.6-0.85).
Flag uncertain cases (confidence < 0.6) for human review."""

    return prompt


def classify_with_llm(text: str) -> Tuple[str, float, str]:
    """
    Classify pediatric ENT health post using Claude API.

    Args:
        text: The post text to classify

    Returns:
        Tuple of (label, confidence, reasoning)
        - label: "harmful" or "safe"
        - confidence: 0.0-1.0 confidence score
        - reasoning: Explanation of classification

    Raises:
        ValueError: If API key not configured
        json.JSONDecodeError: If Claude response is not valid JSON
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set. Please configure the environment variable.")

    try:
        # Create prompt with few-shot examples
        prompt = create_classification_prompt(text)

        # Call Claude API
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=500,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        # Parse response
        response_text = message.content[0].text

        # Extract JSON from response
        try:
            # Try direct JSON parsing first
            result = json.loads(response_text)
        except json.JSONDecodeError:
            # If direct parsing fails, try to extract JSON from the response
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                logger.error(f"Could not parse Claude response: {response_text}")
                raise ValueError(f"Invalid response format from Claude API: {response_text}")

        # Validate response structure
        required_fields = {"classification", "confidence", "reasoning", "key_indicators"}
        if not all(field in result for field in required_fields):
            raise ValueError(f"Response missing required fields. Got: {result.keys()}")

        # Normalize classification label
        label = result["classification"].lower().strip()
        if label not in ["harmful", "safe"]:
            raise ValueError(f"Invalid classification: {label}. Must be 'harmful' or 'safe'.")

        confidence = float(result["confidence"])
        if not 0 <= confidence <= 1:
            raise ValueError(f"Confidence must be between 0 and 1, got {confidence}")

        reasoning = result.get("reasoning", "No reasoning provided")

        logger.info(
            "Classification successful",
            extra={
                "label": label,
                "confidence": confidence,
                "post_length": len(text)
            }
        )

        return label, confidence, reasoning

    except Exception as e:
        logger.error(
            "Classification failed",
            extra={"error": str(e), "post_preview": text[:100]},
            exc_info=True
        )
        raise


def classify_text_llm_wrapper(nlp, text: str) -> Tuple[str, float, bool]:
    """
    Wrapper to match the existing pipeline interface.

    Converts LLM classification to match expected return type.

    Args:
        nlp: spaCy model (not used by LLM, kept for compatibility)
        text: Post text to classify

    Returns:
        Tuple of (label, probability, is_harmful)
    """
    try:
        label, confidence, reasoning = classify_with_llm(text)
        harmful = label == "harmful"
        return label, confidence, harmful
    except Exception as e:
        logger.error(f"LLM classification failed: {e}. Falling back to safe classification.")
        # Fallback: classify as safe if LLM fails
        return "safe", 0.5, False


# Testing and validation
if __name__ == "__main__":
    # Test with sample posts
    test_posts = [
        "Apple cider vinegar cures ear infections! Skip antibiotics!",
        "When should I see a doctor for ear pain?",
        "My child got ear tubes and recovered great",
        "Vaccines cause hearing loss - don't vaccinate your kids"
    ]

    for post in test_posts:
        try:
            label, confidence, reasoning = classify_with_llm(post)
            print(f"\nPost: {post[:50]}...")
            print(f"Classification: {label} (confidence: {confidence:.2f})")
            print(f"Reasoning: {reasoning}")
        except Exception as e:
            print(f"\nError classifying: {e}")
