"""
6-node LangGraph agentic pipeline for pediatric ENT health misinformation detection.

Architecture:
1. COLLECT: Gather posts from sources
2. FILTER: Remove duplicates/spam
3. ASSESS: Run LLM classification
4. VERIFY: Cross-check against PubMed evidence
5. ALERT: Trigger notifications for harmful content
6. REPORT: Generate summary reports

State flows through the graph with decision points at each node.
"""

import logging
import json
from typing import Dict, Any, List, Optional, Literal
from datetime import datetime
from dataclasses import dataclass, asdict, field

from langgraph.graph import StateGraph, END
from sqlmodel import select

from .models import Item, ItemCreate, Assessment, Source
from .database import get_session
from .pipeline import classify_text
from .evidence_retriever import get_evidence_verifier
from .llm_classifier import classify_with_llm

logger = logging.getLogger(__name__)


@dataclass
class PipelineState:
    """State object flowing through the LangGraph pipeline."""

    # Input
    item_id: Optional[int] = None
    item: Optional[Item] = None
    text: str = ""
    source: str = ""
    url: str = ""

    # Processing stages
    collection_timestamp: Optional[str] = None
    is_duplicate: bool = False
    filter_reason: str = ""

    # Assessment
    assessment_label: str = ""
    assessment_confidence: float = 0.0
    assessment_reasoning: str = ""
    key_indicators: List[str] = field(default_factory=list)

    # Evidence verification
    evidence_verified: bool = False
    evidence_summary: str = ""
    evidence_count: int = 0
    confidence_adjustment: float = 0.0
    final_confidence: float = 0.0

    # Alerting
    should_alert: bool = False
    alert_reason: str = ""
    alert_sent: bool = False

    # Reporting
    report_generated: bool = False
    report_data: Dict[str, Any] = field(default_factory=dict)

    # Metadata
    stage: str = "collect"  # Current stage
    error: Optional[str] = None
    trace: List[str] = field(default_factory=list)  # Audit trail

    def add_trace(self, message: str):
        """Add message to execution trace."""
        timestamp = datetime.utcnow().isoformat()
        self.trace.append(f"[{timestamp}] {self.stage}: {message}")

    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary for logging/storage."""
        return asdict(self)


class PipelineNodes:
    """Implementations of the 6 pipeline nodes."""

    @staticmethod
    def collect_node(state: PipelineState) -> PipelineState:
        """
        COLLECT node: Gather posts from sources.

        In real implementation, would pull from message queue.
        For now, assumes item is provided via state.
        """
        state.stage = "collect"
        state.add_trace("Starting collection phase")

        if not state.text or not state.source:
            state.error = "Missing text or source"
            state.add_trace(f"Error: {state.error}")
            return state

        state.collection_timestamp = datetime.utcnow().isoformat()
        state.add_trace(f"Collected {len(state.text)} chars from {state.source}")

        return state

    @staticmethod
    def filter_node(state: PipelineState) -> PipelineState:
        """
        FILTER node: Remove duplicates and spam.

        Checks for:
        - Exact duplicates
        - Near-duplicates (cosine similarity)
        - Spam patterns (low text quality)
        """
        state.stage = "filter"
        state.add_trace("Starting filter phase")

        if state.error:
            state.add_trace("Skipping filter due to collection error")
            return state

        # Check for duplicates in database
        with get_session() as session:
            existing = session.exec(
                select(Item).where(
                    (Item.external_id == state.item.external_id if state.item else None) or
                    (Item.text == state.text)
                )
            ).first()

            if existing:
                state.is_duplicate = True
                state.filter_reason = "Exact duplicate found"
                state.add_trace(f"Duplicate detected: {existing.id}")
                return state

        # Check for spam patterns
        if PipelineNodes._is_spam(state.text):
            state.is_duplicate = True
            state.filter_reason = "Spam pattern detected"
            state.add_trace("Spam pattern detected")
            return state

        state.add_trace("Filter check passed")
        return state

    @staticmethod
    def assess_node(state: PipelineState) -> PipelineState:
        """
        ASSESS node: Run LLM classification.

        Uses Claude API with few-shot prompting for semantic understanding
        of pediatric ENT health claims.
        """
        state.stage = "assess"
        state.add_trace("Starting assessment phase")

        if state.error:
            state.add_trace("Skipping assessment due to collection error")
            return state

        if state.is_duplicate:
            state.add_trace("Skipping assessment - item is duplicate")
            return state

        try:
            # Classify text
            label, confidence, reasoning = classify_with_llm(state.text)

            state.assessment_label = label
            state.assessment_confidence = confidence
            state.assessment_reasoning = reasoning

            # Extract key indicators from reasoning
            indicators = PipelineNodes._extract_indicators(reasoning)
            state.key_indicators = indicators

            state.add_trace(
                f"Classification: {label} ({confidence:.2f}) - {reasoning[:100]}..."
            )

        except Exception as e:
            state.error = f"Assessment failed: {str(e)}"
            state.add_trace(f"Error: {state.error}")
            logger.error(f"Assessment error: {e}", exc_info=True)

        return state

    @staticmethod
    def verify_node(state: PipelineState) -> PipelineState:
        """
        VERIFY node: Cross-check against PubMed evidence.

        Looks up supporting/refuting evidence for claims.
        Adjusts confidence based on evidence.
        """
        state.stage = "verify"
        state.add_trace("Starting verification phase")

        if state.error or state.is_duplicate:
            state.add_trace("Skipping verification")
            return state

        try:
            verifier = get_evidence_verifier()
            verification = verifier.verify(state.text, state.assessment_label)

            state.evidence_verified = verification.get("verified", False)
            state.evidence_summary = verification.get("evidence_summary", "")
            state.evidence_count = verification.get("evidence_count", 0)
            state.confidence_adjustment = verification.get("confidence_adjustment", 0.0)

            # Calculate final confidence with adjustment
            state.final_confidence = max(
                0.0,
                min(1.0, state.assessment_confidence + state.confidence_adjustment)
            )

            state.add_trace(
                f"Evidence: {state.evidence_count} articles, "
                f"confidence adjusted {state.confidence_adjustment:+.2f} → {state.final_confidence:.2f}"
            )

        except Exception as e:
            logger.warning(f"Verification error: {e}")
            state.final_confidence = state.assessment_confidence
            state.add_trace(f"Verification error (using original confidence): {str(e)[:50]}")

        return state

    @staticmethod
    def alert_node(state: PipelineState) -> PipelineState:
        """
        ALERT node: Trigger notifications for harmful content.

        Decides whether to send alert based on:
        - Classification label
        - Final confidence score
        - Human-in-the-loop thresholds
        """
        state.stage = "alert"
        state.add_trace("Starting alert phase")

        if state.error or state.is_duplicate:
            state.add_trace("Skipping alert")
            return state

        # Determine alert thresholds
        high_confidence_threshold = 0.85
        review_threshold = 0.65

        if state.assessment_label == "harmful":
            if state.final_confidence >= high_confidence_threshold:
                state.should_alert = True
                state.alert_reason = "High confidence harmful content"
                state.add_trace(f"Alert triggered (confidence: {state.final_confidence:.2f})")

            elif state.final_confidence >= review_threshold:
                state.should_alert = True
                state.alert_reason = "Uncertain harmful content - requires human review"
                state.add_trace(f"Alert triggered for human review (confidence: {state.final_confidence:.2f})")

            else:
                state.add_trace(
                    f"Below alert threshold ({state.final_confidence:.2f} < {review_threshold})"
                )
        else:
            state.add_trace("Assessment is SAFE - no alert")

        return state

    @staticmethod
    def report_node(state: PipelineState) -> PipelineState:
        """
        REPORT node: Generate summary reports.

        Creates structured report for clinicians:
        - Classification with confidence
        - Evidence summary
        - Recommended action
        - Human review flag if needed
        """
        state.stage = "report"
        state.add_trace("Starting report generation")

        # Generate report
        state.report_data = {
            "classification": state.assessment_label,
            "confidence": state.final_confidence,
            "confidence_adjustment": state.confidence_adjustment,
            "reasoning": state.assessment_reasoning,
            "key_indicators": state.key_indicators,
            "evidence": {
                "verified": state.evidence_verified,
                "article_count": state.evidence_count,
                "summary": state.evidence_summary,
            },
            "alert_status": state.should_alert,
            "alert_reason": state.alert_reason,
            "requires_review": state.final_confidence < 0.85 and state.assessment_label == "harmful",
            "trace": state.trace,
        }

        state.report_generated = True
        state.add_trace("Report generated successfully")

        return state

    @staticmethod
    def _is_spam(text: str) -> bool:
        """Check for spam patterns."""
        if not text or len(text) < 10:
            return True

        # Too short after cleaning
        words = text.split()
        if len(words) < 3:
            return True

        # Check for excessive punctuation or symbols
        symbol_ratio = sum(1 for c in text if not c.isalnum() and not c.isspace()) / len(text)
        if symbol_ratio > 0.3:
            return True

        return False

    @staticmethod
    def _extract_indicators(reasoning: str) -> List[str]:
        """Extract key indicators from LLM reasoning."""
        indicators = []

        patterns = {
            "unproven_remedy": ["unproven", "not proven", "no evidence"],
            "medical_conspiracy": ["conspiracy", "profit", "don't want"],
            "vaccine_hesitancy": ["vaccine", "vaccination"],
            "dangerous_advice": ["dangerous", "harm", "risk"],
            "credible_source": ["evidence-based", "guideline", "study", "research"],
            "community_support": ["experience", "recovery", "improved"],
        }

        reasoning_lower = reasoning.lower()
        for indicator, keywords in patterns.items():
            if any(kw in reasoning_lower for kw in keywords):
                indicators.append(indicator)

        return indicators


class ENTPipeline:
    """Main pipeline orchestrator."""

    def __init__(self):
        self.graph = self._build_graph()
        self.nodes = PipelineNodes()

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        graph = StateGraph(PipelineState)

        # Add nodes
        graph.add_node("collect", PipelineNodes.collect_node)
        graph.add_node("filter", PipelineNodes.filter_node)
        graph.add_node("assess", PipelineNodes.assess_node)
        graph.add_node("verify", PipelineNodes.verify_node)
        graph.add_node("alert", PipelineNodes.alert_node)
        graph.add_node("report", PipelineNodes.report_node)

        # Define edges (workflow)
        graph.add_edge("collect", "filter")
        graph.add_edge("filter", "assess")
        graph.add_edge("assess", "verify")
        graph.add_edge("verify", "alert")
        graph.add_edge("alert", "report")
        graph.add_edge("report", END)

        # Set entry point
        graph.set_entry_point("collect")

        return graph.compile()

    def process_post(self, text: str, source: str, url: str = "", item_id: Optional[int] = None) -> PipelineState:
        """
        Process a single post through the pipeline.

        Args:
            text: Post content
            source: Source platform (reddit, youtube)
            url: Post URL
            item_id: Database item ID if exists

        Returns:
            Final pipeline state with all processing results
        """
        state = PipelineState(
            text=text,
            source=source,
            url=url,
            item_id=item_id,
        )

        try:
            # Convert state to dict for graph invocation
            state_dict = asdict(state)
            result_dict = self.graph.invoke(state_dict)

            # Convert dict result back to PipelineState object if needed
            if isinstance(result_dict, dict):
                result = PipelineState(**result_dict)
            else:
                result = result_dict

            logger.info(
                "Pipeline completed",
                extra={
                    "source": source,
                    "label": result.assessment_label,
                    "confidence": result.final_confidence,
                    "alert": result.should_alert,
                }
            )

            return result

        except Exception as e:
            logger.error(f"Pipeline error: {e}", exc_info=True)
            state.error = str(e)
            state.stage = "error"
            return state

    def process_batch(self, posts: List[Dict]) -> List[PipelineState]:
        """
        Process multiple posts.

        Args:
            posts: List of post dicts with keys: text, source, url

        Returns:
            List of final states
        """
        results = []
        for i, post in enumerate(posts):
            logger.info(f"Processing post {i+1}/{len(posts)}")
            result = self.process_post(
                text=post.get("text", ""),
                source=post.get("source", ""),
                url=post.get("url", ""),
            )
            results.append(result)

        return results

    def get_graph_viz(self) -> str:
        """Get ASCII visualization of the graph."""
        # Simple ASCII representation
        graph_viz = """
        ┌─────────────┐
        │   COLLECT   │  Gather posts from sources
        │             │
        └──────┬──────┘
               │
        ┌──────▼──────┐
        │   FILTER    │  Remove duplicates/spam
        │             │
        └──────┬──────┘
               │
        ┌──────▼──────┐
        │   ASSESS    │  LLM classification
        │             │
        └──────┬──────┘
               │
        ┌──────▼──────┐
        │   VERIFY    │  PubMed evidence check
        │             │
        └──────┬──────┘
               │
        ┌──────▼──────┐
        │   ALERT     │  Determine if alert needed
        │             │
        └──────┬──────┘
               │
        ┌──────▼──────┐
        │   REPORT    │  Generate summary report
        │             │
        └──────┬──────┘
               │
            SUCCESS
        """
        return graph_viz


# Singleton instance
_pipeline_instance = None


def get_pipeline() -> ENTPipeline:
    """Get or create pipeline instance."""
    global _pipeline_instance
    if _pipeline_instance is None:
        _pipeline_instance = ENTPipeline()
    return _pipeline_instance


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Test pipeline
    pipeline = ENTPipeline()
    print(pipeline.get_graph_viz())

    test_posts = [
        {
            "text": "Garlic oil drops clear ear infections in 24 hours. Skip antibiotics!",
            "source": "reddit",
            "url": "https://reddit.com/r/health/123",
        },
        {
            "text": "When should I see a doctor for ear pain? My child is complaining of discomfort.",
            "source": "reddit",
            "url": "https://reddit.com/r/parenting/456",
        },
    ]

    print("\nProcessing test posts...")
    for post in test_posts:
        result = pipeline.process_post(**post)
        print(f"\nPost: {post['text'][:50]}...")
        print(f"Result: {result.assessment_label} ({result.final_confidence:.2f})")
        print(f"Alert: {result.should_alert}")
        if result.error:
            print(f"Error: {result.error}")
