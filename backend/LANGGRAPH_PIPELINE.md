# LangGraph Pipeline Documentation

## Overview

The **6-node LangGraph agentic pipeline** replaces simple direct LLM classification with a sophisticated workflow that:

1. **COLLECT** - Gathers posts from social media sources
2. **FILTER** - Removes duplicates and spam
3. **ASSESS** - Runs LLM classification using Claude Haiku
4. **VERIFY** - Cross-checks claims against PubMed evidence
5. **ALERT** - Determines if alerts should be sent
6. **REPORT** - Generates structured reports for clinicians

Each node processes state and makes decisions, enabling complex workflows and audit trails.

## Architecture

### Graph Structure

```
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
│   ASSESS    │  LLM classification with confidence
│             │
└──────┬──────┘
       │
┌──────▼──────┐
│   VERIFY    │  PubMed evidence retrieval & confidence adjustment
│             │
└──────┬──────┘
       │
┌──────▼──────┐
│   ALERT     │  Threshold-based alert decision
│             │  - High confidence: immediate alert
│             │  - Medium confidence: human review flag
│             │  - Low confidence: no alert
└──────┬──────┘
       │
┌──────▼──────┐
│   REPORT    │  Generate structured report
│             │  - Classification & evidence
│             │  - Reasoning & indicators
│             │  - Execution trace (audit trail)
└──────┬──────┘
       │
    SUCCESS
```

### State Flow

```
PipelineState
├── Input Data
│   ├── item_id: Optional database ID
│   ├── text: Post content
│   ├── source: reddit|youtube
│   └── url: Post URL
├── Processing Results
│   ├── is_duplicate: bool
│   ├── assessment_label: harmful|safe
│   ├── assessment_confidence: 0.0-1.0
│   ├── evidence_count: int
│   ├── confidence_adjustment: -0.3 to +0.3
│   ├── final_confidence: 0.0-1.0
│   └── should_alert: bool
└── Audit Trail
    ├── trace: List[str]
    ├── error: Optional[str]
    └── stage: Current execution stage
```

## Key Components

### 1. PipelineState

Dataclass that flows through the graph:

```python
from app.langgraph_pipeline import PipelineState

state = PipelineState(
    text="Garlic oil cures ear infections",
    source="reddit",
    url="https://reddit.com/r/health/123"
)

# After processing, state contains full results:
# state.assessment_label = "harmful"
# state.final_confidence = 0.92
# state.should_alert = True
# state.trace = ["[2026-07-07...] collect: Collected 40 chars...", ...]
```

### 2. PipelineNodes

Static methods implementing each node:

```python
PipelineNodes.collect_node(state)      # Input validation
PipelineNodes.filter_node(state)       # Duplicate/spam detection
PipelineNodes.assess_node(state)       # LLM classification
PipelineNodes.verify_node(state)       # Evidence retrieval
PipelineNodes.alert_node(state)        # Alert decisions
PipelineNodes.report_node(state)       # Report generation
```

### 3. ENTPipeline

Main orchestrator:

```python
from app.langgraph_pipeline import get_pipeline

pipeline = get_pipeline()

# Process single post
state = pipeline.process_post(
    text="Medical claim here",
    source="reddit",
    url="https://reddit.com/...",
)

# Process batch
states = pipeline.process_batch([
    {"text": "claim1", "source": "reddit", "url": "url1"},
    {"text": "claim2", "source": "youtube", "url": "url2"},
])
```

### 4. PipelineIntegrator

Database integration layer:

```python
from app.pipeline_integration import get_pipeline_integrator

integrator = get_pipeline_integrator()

# Process database item
result = integrator.assess_item(item)
# Returns: {"success": bool, "assessment": dict, "alert_sent": bool}

# Process all pending items
results = integrator.assess_pending_items()
# Returns: {"total": int, "processed": int, "alerts_sent": int, "errors": int}

# Get statistics
stats = integrator.get_pipeline_stats()
# Returns: {"total_items": int, "harmful_items": int, "alerted_items": int, ...}
```

### 5. EvidenceVerifier

PubMed evidence retrieval:

```python
from app.evidence_retriever import get_evidence_verifier

verifier = get_evidence_verifier()

result = verifier.verify(
    claim="Garlic oil cures ear infections",
    label="harmful"
)

# Returns:
# {
#     "verified": bool,
#     "evidence_count": int,
#     "evidence_summary": str,
#     "confidence_adjustment": float,
#     "articles": List[Dict],
#     "harmfulness_indicators": Dict
# }
```

## Usage Examples

### Example 1: Process Single Post

```python
from app.langgraph_pipeline import get_pipeline

pipeline = get_pipeline()

post_text = """
Garlic oil drops clear infections in 24 hours. 
Skip the antibiotics and use this natural remedy instead!
"""

state = pipeline.process_post(
    text=post_text,
    source="reddit",
    url="https://reddit.com/r/health/123"
)

print(f"Classification: {state.assessment_label}")
print(f"Confidence: {state.final_confidence:.2%}")
print(f"Alert: {state.should_alert}")
print(f"Reasoning: {state.assessment_reasoning}")

# Output trace
for trace_msg in state.trace:
    print(trace_msg)
```

### Example 2: Process Batch with Integration

```python
from app.pipeline_integration import get_pipeline_integrator
from sqlmodel import Session

integrator = get_pipeline_integrator()

# Get pending items from database
from app.models import Item
from app.database import get_session

with get_session() as session:
    pending_items = session.exec(
        select(Item).where(Item.classification == None)
    ).all()

# Process through pipeline and store results
for item in pending_items:
    result = integrator.assess_item(item)
    
    if result["success"]:
        print(f"✓ Item {item.id}: {result['assessment']['label']}")
        if result["alert_sent"]:
            print(f"  📧 Alert sent")
    else:
        print(f"✗ Item {item.id}: {result['error']}")
```

### Example 3: Evidence Verification

```python
from app.evidence_retriever import get_evidence_verifier

verifier = get_evidence_verifier()

claims = [
    ("Garlic oil cures ear infections", "harmful"),
    ("Antibiotics treat bacterial infections", "safe"),
    ("Vaccines cause hearing loss", "harmful"),
]

for claim, label in claims:
    result = verifier.verify(claim, label)
    
    print(f"\n{claim}")
    print(f"Label: {label}")
    print(f"Evidence articles: {result['evidence_count']}")
    print(f"Confidence adjustment: {result['confidence_adjustment']:+.2f}")
    print(f"Summary: {result['evidence_summary'][:100]}...")
```

### Example 4: API Integration

```python
from fastapi import APIRouter, HTTPException

router = APIRouter()

@router.post("/api/assess-with-pipeline")
def assess_with_pipeline(text: str, source: str):
    """Assess text through full LangGraph pipeline."""
    from app.langgraph_pipeline import get_pipeline
    
    try:
        pipeline = get_pipeline()
        state = pipeline.process_post(text=text, source=source)
        
        return {
            "classification": state.assessment_label,
            "confidence": state.final_confidence,
            "alert": state.should_alert,
            "alert_reason": state.alert_reason,
            "evidence_count": state.evidence_count,
            "requires_review": (
                state.final_confidence < 0.85 and 
                state.assessment_label == "harmful"
            ),
            "trace": state.trace,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

## Configuration

### PubMed API

The pipeline uses NCBI's PubMed API (free, rate-limited to 3 requests/second):

```python
# Optional: Add NCBI API key for higher rate limit
# See: https://www.ncbi.nlm.nih.gov/account/settings/

# In environment:
export NCBI_API_KEY=your_key_here

# In code:
from app.evidence_retriever import PubMedClient
client = PubMedClient()
client.api_key = os.getenv("NCBI_API_KEY")
```

### Alert Thresholds

Configured in `alert_node()`:

```python
HIGH_CONFIDENCE_THRESHOLD = 0.85    # Immediate alert
REVIEW_THRESHOLD = 0.65              # Flag for human review
```

To customize:

```python
# In langgraph_pipeline.py, modify alert_node:
HIGH_CONFIDENCE_THRESHOLD = 0.80  # More aggressive
REVIEW_THRESHOLD = 0.60           # Lower review bar
```

## Advanced Features

### 1. Human-in-the-Loop

Posts with 0.65 < confidence < 0.85 are flagged for review:

```python
if state.final_confidence < 0.85 and state.assessment_label == "harmful":
    # Flag in report for clinician review
    state.report_data["requires_review"] = True
    state.report_data["review_reason"] = "Uncertain classification, needs expert validation"
```

### 2. Evidence-Based Confidence Adjustment

Confidence is adjusted based on PubMed evidence:

- **+0.15** if unproven treatment detected in literature
- **+0.10** if contradicts published guidelines
- **+0.10** if conspiracy theory pattern found
- **+0.05** to **+0.10** based on evidence count

Maximum adjustment: **±0.30**

### 3. Execution Trace

Every node adds to trace for complete audit trail:

```
[2026-07-07T14:30:45.123Z] collect: Collected 150 chars from reddit
[2026-07-07T14:30:45.234Z] filter: Filter check passed
[2026-07-07T14:30:45.456Z] assess: Classification: harmful (0.92) - Unproven remedy...
[2026-07-07T14:30:47.123Z] verify: Evidence: 8 articles, confidence adjusted +0.10 → 0.92
[2026-07-07T14:30:47.234Z] alert: Alert triggered (confidence: 0.92)
[2026-07-07T14:30:47.345Z] report: Report generated successfully
```

Access via: `state.trace` (List[str])

### 4. Batch Processing with Progress

```python
pipeline = get_pipeline()
posts = [...]  # List of post dicts

states = pipeline.process_batch(posts)

# Check results
for state in states:
    if state.should_alert:
        print(f"ALERT: {state.alert_reason}")
    elif state.error:
        print(f"ERROR: {state.error}")
    else:
        print(f"OK: {state.assessment_label}")
```

## Performance Characteristics

| Operation | Latency | Bottleneck |
|-----------|---------|-----------|
| COLLECT | <1ms | None |
| FILTER | <5ms | Database query |
| ASSESS | 2-5s | Claude API call |
| VERIFY | 3-8s | PubMed search |
| ALERT | <10ms | None |
| REPORT | <100ms | JSON serialization |
| **Total** | **5-13s** | **PubMed + LLM** |

### Optimization Tips

1. **Cache evidence**: `EvidenceVerifier.cache` stores results
   ```python
   verifier = get_evidence_verifier()
   verifier.clear_cache()  # Reset if needed
   ```

2. **Parallel processing**: Process multiple posts concurrently
   ```python
   import asyncio
   
   async def process_batch_async(posts):
       pipeline = get_pipeline()
       tasks = [
           asyncio.to_thread(pipeline.process_post, **post)
           for post in posts
       ]
       return await asyncio.gather(*tasks)
   ```

3. **Skip verification for low confidence**:
   ```python
   # In verify_node, skip if assessment very confident
   if state.assessment_confidence > 0.95:
       state.final_confidence = state.assessment_confidence
       state.confidence_adjustment = 0.0
       return state
   ```

## Error Handling

All nodes handle errors gracefully:

```python
state = pipeline.process_post(text, source)

if state.error:
    print(f"Pipeline error at {state.stage}: {state.error}")
    # Fallback: use original LLM confidence
    confidence = state.assessment_confidence
else:
    # Use full pipeline confidence
    confidence = state.final_confidence
```

## Monitoring & Debugging

### Check Pipeline Statistics

```python
from app.pipeline_integration import get_pipeline_integrator

integrator = get_pipeline_integrator()
stats = integrator.get_pipeline_stats()

print(f"Total items: {stats['total_items']}")
print(f"Harmful items: {stats['harmful_items']}")
print(f"Alerted items: {stats['alerted_items']}")
print(f"Pending items: {stats['pending_items']}")
```

### Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("app.langgraph_pipeline")
logger.setLevel(logging.DEBUG)
```

### Trace Execution

```python
state = pipeline.process_post(text, source)

print("\n=== EXECUTION TRACE ===")
for msg in state.trace:
    print(msg)

print(f"\n=== FINAL STATE ===")
print(f"Label: {state.assessment_label}")
print(f"Confidence: {state.final_confidence:.2%}")
print(f"Alert: {state.should_alert}")
print(f"Error: {state.error}")
```

## Migration from Simple Classification

### Before (Direct LLM)
```python
from app.pipeline import classify_text

label, confidence, harmful = classify_text(nlp, text)
```

### After (Full Pipeline)
```python
from app.langgraph_pipeline import get_pipeline

pipeline = get_pipeline()
state = pipeline.process_post(text=text, source=source)

label = state.assessment_label
confidence = state.final_confidence
harmful = state.assessment_label == "harmful"
```

The pipeline automatically handles evidence verification and filtering!

## Testing the Pipeline

### Unit Test Example

```python
import pytest
from app.langgraph_pipeline import get_pipeline

def test_harmful_detection():
    pipeline = get_pipeline()
    
    state = pipeline.process_post(
        text="Garlic oil cures ear infections",
        source="reddit",
        url="https://reddit.com/test"
    )
    
    assert state.assessment_label == "harmful"
    assert state.final_confidence > 0.8
    assert state.should_alert

def test_safe_content():
    pipeline = get_pipeline()
    
    state = pipeline.process_post(
        text="When should I see a doctor for ear pain?",
        source="reddit",
        url="https://reddit.com/test"
    )
    
    assert state.assessment_label == "safe"
    assert not state.should_alert
```

## Troubleshooting

### "PubMed search timeout"
- Temporary network issue, will retry automatically
- Check `state.error` for details

### "Evidence verification skipped"
- Normal when PubMed unavailable
- Classifier uses original LLM confidence

### "LangGraph not available, falling back"
- Install dependencies: `pip install -r requirements.txt`
- Restart application

### "Alert not sent"
- Check SendGrid configuration
- Verify `state.should_alert == True`
- Check email recipients in `.env`

## Future Enhancements

1. **Real-time PubMed caching**: Cache all searches for 24 hours
2. **Multi-language support**: Process posts in Spanish, French, etc.
3. **Custom thresholds**: Adjust per-source or per-condition
4. **Feedback loop**: Update examples based on alerts sent
5. **Visualization**: Generate confidence heatmaps and evidence graphs
6. **Model versioning**: Track which Claude model version processed each item

