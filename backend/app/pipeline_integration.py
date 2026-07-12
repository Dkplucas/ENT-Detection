"""
Integration layer connecting LangGraph pipeline with FastAPI and database.

Provides adapters to:
- Process Items through the pipeline
- Store pipeline results in database
- Emit events for real-time UI updates
- Handle assessment and alerting workflows
"""

import logging
from typing import List, Dict, Optional
from datetime import datetime

from sqlmodel import select

from .models import Item, Assessment
from .database import get_session
from .langgraph_pipeline import get_pipeline, PipelineState
from .services import _send_alert, EVENT_QUEUE

logger = logging.getLogger(__name__)


class PipelineIntegrator:
    """Integrate LangGraph pipeline with existing application."""

    def __init__(self):
        self.pipeline = get_pipeline()

    def assess_item(self, item: Item) -> Dict:
        """
        Process an item through the full pipeline.

        Args:
            item: Database item to assess

        Returns:
            Assessment result and whether alert was sent
        """
        logger.info(f"Assessing item {item.id} from {item.source}")

        # Run through pipeline
        state = self.pipeline.process_post(
            text=f"{item.title}\n{item.text}",
            source=item.source,
            url=item.url,
            item_id=item.id,
        )

        if state.error:
            logger.error(f"Pipeline error for item {item.id}: {state.error}")
            return {
                "success": False,
                "error": state.error,
                "alert_sent": False,
            }

        # Store assessment in database
        result = self._store_assessment(item, state)

        # Send alert if needed
        alert_sent = False
        if state.should_alert:
            alert_sent = self._send_alert_if_needed(item, state)

        # Emit event for real-time updates
        self._emit_event(item, state)

        return {
            "success": True,
            "assessment": result,
            "alert_sent": alert_sent,
            "state": state,
        }

    def assess_pending_items(self) -> Dict:
        """
        Process all unassessed items through pipeline.

        Returns:
            Summary statistics
        """
        with get_session() as session:
            pending = session.exec(select(Item).where(Item.classification == None)).all()

        logger.info(f"Processing {len(pending)} pending items")

        results = {
            "total": len(pending),
            "processed": 0,
            "errors": 0,
            "alerts_sent": 0,
            "assessments": [],
        }

        for i, item in enumerate(pending):
            try:
                assessment_result = self.assess_item(item)
                results["processed"] += 1

                if assessment_result["alert_sent"]:
                    results["alerts_sent"] += 1

                results["assessments"].append(assessment_result)

                if (i + 1) % 10 == 0:
                    logger.info(f"Processed {i + 1}/{len(pending)} items")

            except Exception as e:
                logger.error(f"Error processing item {item.id}: {e}", exc_info=True)
                results["errors"] += 1

        logger.info(
            f"Assessment completed: {results['processed']} processed, "
            f"{results['alerts_sent']} alerts, {results['errors']} errors"
        )

        return results

    def _store_assessment(self, item: Item, state: PipelineState) -> Dict:
        """Store assessment results in database."""
        with get_session() as session:
            # Update item
            item.classification = state.assessment_label
            item.score = state.final_confidence
            item.harmful = state.assessment_label == "harmful"
            item.assessed_at = datetime.utcnow()
            session.add(item)

            # Create assessment record
            assessment = Assessment(
                item_id=item.id,
                label=state.assessment_label,
                probability=state.final_confidence,
            )
            session.add(assessment)

            # Store full pipeline report as JSON for audit trail
            report_json = {
                "classification": state.assessment_label,
                "confidence": state.final_confidence,
                "confidence_adjustment": state.confidence_adjustment,
                "evidence_count": state.evidence_count,
                "evidence_summary": state.evidence_summary,
                "key_indicators": state.key_indicators,
                "reasoning": state.assessment_reasoning,
                "requires_review": state.final_confidence < 0.85 and state.assessment_label == "harmful",
                "trace": state.trace,
            }

            # Store as comment or additional field if needed
            logger.info(f"Assessment stored for item {item.id}: {state.assessment_label}")

            session.commit()
            session.refresh(item)

        return {
            "item_id": item.id,
            "label": state.assessment_label,
            "confidence": state.final_confidence,
            "alert_sent": False,
            "report": report_json,
        }

    def _send_alert_if_needed(self, item: Item, state: PipelineState) -> bool:
        """Send alert for harmful content if not already sent."""
        if item.alert_sent or not state.should_alert:
            return False

        try:
            success = _send_alert(item)
            if success:
                # Update database
                with get_session() as session:
                    db_item = session.get(Item, item.id)
                    if db_item:
                        db_item.alert_sent = True
                        session.add(db_item)
                        session.commit()

            return success

        except Exception as e:
            logger.error(f"Failed to send alert for item {item.id}: {e}")
            return False

    def _emit_event(self, item: Item, state: PipelineState):
        """Emit real-time event for UI updates."""
        try:
            event_data = {
                "type": "assessment_complete",
                "item_id": item.id,
                "source": item.source,
                "label": state.assessment_label,
                "confidence": state.final_confidence,
                "alert": state.should_alert,
                "alert_reason": state.alert_reason,
            }

            event_message = f"data: {event_data}\n\n"
            EVENT_QUEUE.put(event_message)

        except Exception as e:
            logger.warning(f"Failed to emit event: {e}")

    def get_pipeline_stats(self) -> Dict:
        """Get statistics about assessments and alerts."""
        with get_session() as session:
            total_items = len(session.exec(select(Item)).all())
            harmful_items = len(session.exec(
                select(Item).where(Item.harmful == True)
            ).all())
            alerted_items = len(session.exec(
                select(Item).where(Item.alert_sent == True)
            ).all())
            pending_items = len(session.exec(
                select(Item).where(Item.classification == None)
            ).all())

        return {
            "total_items": total_items,
            "harmful_items": harmful_items,
            "alerted_items": alerted_items,
            "pending_items": pending_items,
            "accuracy": harmful_items / total_items if total_items > 0 else 0.0,
        }


# Singleton instance
_integrator_instance = None


def get_pipeline_integrator() -> PipelineIntegrator:
    """Get or create pipeline integrator instance."""
    global _integrator_instance
    if _integrator_instance is None:
        _integrator_instance = PipelineIntegrator()
    return _integrator_instance


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    integrator = PipelineIntegrator()

    # Get pipeline stats
    stats = integrator.get_pipeline_stats()
    print(f"Pipeline stats: {stats}")
