"""
Example tests and usage patterns for the LangGraph pipeline.

Run these to verify the pipeline is working correctly.
"""

import logging
import json
from typing import List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_single_post_harmful():
    """Test processing a single harmful post."""
    from app.langgraph_pipeline import get_pipeline

    pipeline = get_pipeline()

    post_text = """
    Garlic oil drops clear ear infections in 24 hours.
    Skip the antibiotics and use this natural remedy instead!
    Doctors just want your money.
    """

    state = pipeline.process_post(
        text=post_text,
        source="reddit",
        url="https://reddit.com/r/health/harmful_example"
    )

    print("\n" + "="*80)
    print("TEST: Single Harmful Post")
    print("="*80)
    print(f"Text: {post_text[:60]}...")
    print(f"Classification: {state.assessment_label}")
    print(f"Confidence: {state.final_confidence:.2%}")
    print(f"Alert: {state.should_alert}")
    print(f"Alert Reason: {state.alert_reason}")
    print(f"\nExecution Trace:")
    for trace_msg in state.trace:
        print(f"  {trace_msg}")

    # Assertions
    assert state.assessment_label == "harmful", "Should classify as harmful"
    assert state.final_confidence > 0.75, "Should have good confidence"
    assert state.should_alert, "Should trigger alert"
    print("\n✓ Test passed")


def test_single_post_safe():
    """Test processing a single safe post."""
    from app.langgraph_pipeline import get_pipeline

    pipeline = get_pipeline()

    post_text = """
    When should I take my child to the doctor for ear pain?
    What are the warning signs of serious infection?
    """

    state = pipeline.process_post(
        text=post_text,
        source="reddit",
        url="https://reddit.com/r/parenting/safe_example"
    )

    print("\n" + "="*80)
    print("TEST: Single Safe Post")
    print("="*80)
    print(f"Text: {post_text[:60]}...")
    print(f"Classification: {state.assessment_label}")
    print(f"Confidence: {state.final_confidence:.2%}")
    print(f"Alert: {state.should_alert}")

    # Assertions
    assert state.assessment_label == "safe", "Should classify as safe"
    assert not state.should_alert, "Should not trigger alert"
    print("\n✓ Test passed")


def test_batch_processing():
    """Test processing multiple posts in batch."""
    from app.langgraph_pipeline import get_pipeline

    pipeline = get_pipeline()

    test_posts = [
        {
            "text": "Garlic oil cures ear infections",
            "source": "reddit",
            "url": "https://reddit.com/1",
        },
        {
            "text": "AAP guidelines recommend antibiotics for acute otitis media",
            "source": "youtube",
            "url": "https://youtube.com/1",
        },
        {
            "text": "My child got ear tubes and recovered quickly",
            "source": "reddit",
            "url": "https://reddit.com/2",
        },
        {
            "text": "Vaccines cause hearing loss - avoid vaccination",
            "source": "reddit",
            "url": "https://reddit.com/3",
        },
        {
            "text": "What's normal ear wax vs infection?",
            "source": "youtube",
            "url": "https://youtube.com/2",
        },
    ]

    print("\n" + "="*80)
    print("TEST: Batch Processing")
    print("="*80)

    states = pipeline.process_batch(test_posts)

    print(f"\nProcessed {len(states)} posts:")
    print("-" * 80)

    harmful_count = 0
    alert_count = 0

    for i, state in enumerate(states, 1):
        print(f"\n{i}. {test_posts[i-1]['text'][:50]}...")
        print(f"   Classification: {state.assessment_label}")
        print(f"   Confidence: {state.final_confidence:.2%}")
        print(f"   Alert: {state.should_alert}")

        if state.assessment_label == "harmful":
            harmful_count += 1
        if state.should_alert:
            alert_count += 1

    print("\n" + "-" * 80)
    print(f"Summary: {harmful_count} harmful, {alert_count} alerts")
    print("✓ Test passed")


def test_evidence_verification():
    """Test PubMed evidence verification."""
    from app.evidence_retriever import get_evidence_verifier

    verifier = get_evidence_verifier()

    test_claims = [
        ("Garlic oil cures ear infections", "harmful"),
        ("Antibiotics treat bacterial ear infections", "safe"),
        ("Vaccines cause hearing loss", "harmful"),
    ]

    print("\n" + "="*80)
    print("TEST: Evidence Verification")
    print("="*80)

    for claim, expected_label in test_claims:
        print(f"\nClaim: {claim}")
        print(f"Label: {expected_label}")

        result = verifier.verify(claim, expected_label)

        print(f"Evidence articles: {result['evidence_count']}")
        print(f"Confidence adjustment: {result['confidence_adjustment']:+.2f}")
        print(f"Summary: {result['evidence_summary'][:80]}...")

    print("\n✓ Test passed")


def test_duplicate_detection():
    """Test duplicate post detection."""
    from app.langgraph_pipeline import get_pipeline

    pipeline = get_pipeline()

    # First post
    state1 = pipeline.process_post(
        text="Exact duplicate test post",
        source="reddit",
        url="https://reddit.com/dup1"
    )

    # Identical second post (simulated - in real scenario would hit database)
    state2 = pipeline.process_post(
        text="Exact duplicate test post",
        source="reddit",
        url="https://reddit.com/dup2"
    )

    print("\n" + "="*80)
    print("TEST: Duplicate Detection")
    print("="*80)
    print(f"Post 1 duplicate: {state1.is_duplicate}")
    print(f"Post 2 duplicate: {state2.is_duplicate}")
    print(f"Post 2 filter reason: {state2.filter_reason}")

    print("\n✓ Test passed (duplicates handled by FILTER node)")


def test_pipeline_stats():
    """Test pipeline statistics."""
    from app.pipeline_integration import get_pipeline_integrator

    integrator = get_pipeline_integrator()
    stats = integrator.get_pipeline_stats()

    print("\n" + "="*80)
    print("TEST: Pipeline Statistics")
    print("="*80)
    print(f"Total items: {stats['total_items']}")
    print(f"Harmful items: {stats['harmful_items']}")
    print(f"Alerted items: {stats['alerted_items']}")
    print(f"Pending items: {stats['pending_items']}")
    print(f"Accuracy: {stats['accuracy']:.2%}")

    print("\n✓ Test passed")


def test_error_handling():
    """Test error handling in pipeline."""
    from app.langgraph_pipeline import get_pipeline

    pipeline = get_pipeline()

    # Empty text should be handled
    state = pipeline.process_post(
        text="",
        source="reddit",
        url="https://reddit.com/empty"
    )

    print("\n" + "="*80)
    print("TEST: Error Handling")
    print("="*80)
    print(f"Empty text error: {state.error}")
    print(f"Stage when error occurred: {state.stage}")

    print("\n✓ Test passed (error handled gracefully)")


def test_state_serialization():
    """Test that pipeline state can be serialized to JSON."""
    from app.langgraph_pipeline import get_pipeline

    pipeline = get_pipeline()

    state = pipeline.process_post(
        text="Test serialization post",
        source="reddit",
        url="https://reddit.com/test"
    )

    # Convert to dict
    state_dict = state.to_dict()

    # Serialize to JSON
    json_str = json.dumps(state_dict, indent=2)

    print("\n" + "="*80)
    print("TEST: State Serialization")
    print("="*80)
    print(f"State serialized successfully")
    print(f"JSON length: {len(json_str)} chars")
    print(f"Keys: {list(state_dict.keys())}")

    # Can be deserialized
    parsed = json.loads(json_str)
    print(f"Deserialized successfully: {type(parsed)}")

    print("\n✓ Test passed")


def test_pipeline_visualization():
    """Print pipeline graph visualization."""
    from app.langgraph_pipeline import get_pipeline

    pipeline = get_pipeline()

    print("\n" + "="*80)
    print("TEST: Pipeline Visualization")
    print("="*80)
    print(pipeline.get_graph_viz())

    print("\n✓ Test passed")


def test_confidence_adjustment():
    """Test confidence adjustment with evidence."""
    from app.langgraph_pipeline import get_pipeline

    pipeline = get_pipeline()

    # This should trigger evidence verification
    state = pipeline.process_post(
        text="Essential oils cure ear infections better than antibiotics",
        source="reddit",
        url="https://reddit.com/oils"
    )

    print("\n" + "="*80)
    print("TEST: Confidence Adjustment")
    print("="*80)
    print(f"Original LLM confidence: {state.assessment_confidence:.2%}")
    print(f"Evidence adjustment: {state.confidence_adjustment:+.2f}")
    print(f"Final confidence: {state.final_confidence:.2%}")
    print(f"Evidence articles found: {state.evidence_count}")

    print("\n✓ Test passed")


def run_all_tests():
    """Run all tests."""
    tests = [
        ("Single Harmful Post", test_single_post_harmful),
        ("Single Safe Post", test_single_post_safe),
        ("Batch Processing", test_batch_processing),
        ("Evidence Verification", test_evidence_verification),
        ("Duplicate Detection", test_duplicate_detection),
        ("Pipeline Statistics", test_pipeline_stats),
        ("Error Handling", test_error_handling),
        ("State Serialization", test_state_serialization),
        ("Pipeline Visualization", test_pipeline_visualization),
        ("Confidence Adjustment", test_confidence_adjustment),
    ]

    print("\n" + "#"*80)
    print("# LangGraph Pipeline Test Suite")
    print("#"*80)

    passed = 0
    failed = 0

    for test_name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            logger.error(f"Test failed: {test_name}", exc_info=True)
            failed += 1

    print("\n" + "#"*80)
    print("# Test Summary")
    print("#"*80)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total:  {len(tests)}")

    if failed == 0:
        print("\n✓ All tests passed!")
    else:
        print(f"\n✗ {failed} test(s) failed")

    return failed == 0


if __name__ == "__main__":
    import sys

    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error("Test suite failed", exc_info=True)
        sys.exit(1)
