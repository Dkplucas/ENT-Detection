# LangGraph Pipeline - Quick Start Guide

## Installation

1. **Install dependencies**:
```bash
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

2. **Configure environment**:
```bash
export ANTHROPIC_API_KEY=your_api_key_here
# Optional: NCBI_API_KEY for higher PubMed rate limits
```

## 5-Minute Setup

### Option 1: Use in Existing Application (Recommended)

The pipeline is **automatically used** by the existing assessment workflow:

```bash
# Backend still uses pipeline for all assessments
python -m uvicorn app.main:app --reload

# Assessment workflow automatically:
# 1. COLLECT posts from Reddit/YouTube
# 2. FILTER duplicates
# 3. ASSESS with LLM
# 4. VERIFY with PubMed evidence
# 5. ALERT if harmful
# 6. REPORT results
```

**No code changes needed** - existing `/api/assess` endpoint now uses the full pipeline!

### Option 2: Direct Usage in Code

```python
from app.langgraph_pipeline import get_pipeline

# Get pipeline instance
pipeline = get_pipeline()

# Process a single post
state = pipeline.process_post(
    text="Garlic oil cures ear infections",
    source="reddit",
    url="https://reddit.com/..."
)

print(f"Classification: {state.assessment_label}")  # "harmful"
print(f"Confidence: {state.final_confidence:.2%}")   # 92%
print(f"Alert: {state.should_alert}")                 # True
print(f"Evidence: {state.evidence_count} articles")  # 8
```

## Test the Pipeline

### Run Example Tests

```bash
cd backend

# Test with environment variable set
ANTHROPIC_API_KEY=your_key python tests_langgraph_examples.py
```

**Output**:
```
================================================================================
# LangGraph Pipeline Test Suite
================================================================================

[Test 1: Single Harmful Post]
Text: Garlic oil drops clear ear infections...
Classification: harmful
Confidence: 92.50%
Alert: True
Alert Reason: High confidence harmful content

Execution Trace:
  [2026-07-07T14:30:45.123Z] collect: Collected 80 chars from reddit
  [2026-07-07T14:30:45.234Z] filter: Filter check passed
  [2026-07-07T14:30:45.456Z] assess: Classification: harmful (0.925)
  [2026-07-07T14:30:47.123Z] verify: Evidence: 8 articles, adjusted +0.05 → 0.925
  [2026-07-07T14:30:47.234Z] alert: Alert triggered (confidence: 0.925)
  [2026-07-07T14:30:47.345Z] report: Report generated successfully

✓ Test passed

[Test 2: Single Safe Post]
...

✓ All tests passed!
```

### Test Single Post Manually

```python
import os
os.environ['ANTHROPIC_API_KEY'] = 'your_key_here'

from app.langgraph_pipeline import get_pipeline

pipeline = get_pipeline()

# Example 1: Harmful content
state = pipeline.process_post(
    text="Essential oils cure ear infections. Don't use antibiotics!",
    source="reddit",
    url="https://reddit.com/example1"
)

print(f"Result: {state.assessment_label} ({state.final_confidence:.0%})")
print(f"Alert: {state.should_alert}")

# Example 2: Safe content  
state = pipeline.process_post(
    text="When should I see a doctor for my child's ear pain?",
    source="reddit",
    url="https://reddit.com/example2"
)

print(f"Result: {state.assessment_label} ({state.final_confidence:.0%})")
print(f"Alert: {state.should_alert}")
```

## API Endpoints

The pipeline is integrated with existing endpoints:

### Assess Pending Items
```bash
curl -X GET http://localhost:8000/api/assess \
  -H "x-api-key: your_api_key"
```

Response:
```json
{
  "status": "assessment started",
  "message": "Assessment jobs queued"
}
```

Monitor progress via `/api/alerts` (SSE stream).

### Manual Collection + Assessment
```bash
# Trigger collection
curl -X POST http://localhost:8000/api/collect \
  -H "x-api-key: your_api_key"

# Wait a few seconds...

# Then trigger assessment
curl -X GET http://localhost:8000/api/assess \
  -H "x-api-key: your_api_key"
```

### Real-time Alerts (SSE)
```bash
curl -N http://localhost:8000/api/alerts
```

Streams real-time updates as pipeline processes items.

## Pipeline Architecture

```
POST content
    ↓
┌───────────────────────────────────┐
│  COLLECT                          │
│  └─ Gather from sources           │
└───────────────┬───────────────────┘
                ↓
┌───────────────────────────────────┐
│  FILTER                           │
│  └─ Remove duplicates/spam        │
└───────────────┬───────────────────┘
                ↓
┌───────────────────────────────────┐
│  ASSESS                           │
│  └─ LLM classification (Claude)   │
└───────────────┬───────────────────┘
                ↓
┌───────────────────────────────────┐
│  VERIFY                           │
│  └─ PubMed evidence lookup        │
│  └─ Confidence adjustment         │
└───────────────┬───────────────────┘
                ↓
┌───────────────────────────────────┐
│  ALERT                            │
│  └─ Threshold-based decision      │
│  └─ High conf → immediate alert   │
│  └─ Medium conf → review flag     │
└───────────────┬───────────────────┘
                ↓
┌───────────────────────────────────┐
│  REPORT                           │
│  └─ Generate structured report    │
│  └─ Store in database             │
│  └─ Send email alert (if needed)  │
└───────────────┬───────────────────┘
                ↓
            SUCCESS
         (Results stored)
```

## Key Features

### 1. Evidence-Based Classification
Posts are cross-checked against PubMed literature:
- Unproven remedies detected
- Contradictions with guidelines found
- Conspiracy theories flagged
- Confidence adjusted based on evidence

### 2. Human-in-the-Loop
Uncertain cases (65-85% confidence) flagged for review:
```python
if state.final_confidence < 0.85 and state.assessment_label == "harmful":
    requires_human_review = True
```

### 3. Complete Audit Trail
Every processing step is logged:
```python
for trace_msg in state.trace:
    print(trace_msg)
    
# Output:
# [2026-07-07T14:30:45.123Z] collect: Collected 80 chars
# [2026-07-07T14:30:45.234Z] filter: Filter check passed
# [2026-07-07T14:30:45.456Z] assess: Classification: harmful (0.92)
# [2026-07-07T14:30:47.123Z] verify: Evidence: 8 articles, adjusted +0.05
# [2026-07-07T14:30:47.234Z] alert: Alert triggered
# [2026-07-07T14:30:47.345Z] report: Report generated
```

### 4. Flexible Alert Thresholds
Configure confidence thresholds:
- **High confidence (>0.85)**: Immediate alert to clinicians
- **Medium confidence (0.65-0.85)**: Flag for review
- **Low confidence (<0.65)**: No action

## Monitoring

### Pipeline Statistics
```python
from app.pipeline_integration import get_pipeline_integrator

integrator = get_pipeline_integrator()
stats = integrator.get_pipeline_stats()

print(f"Total items: {stats['total_items']}")
print(f"Harmful items: {stats['harmful_items']}")
print(f"Alerted items: {stats['alerted_items']}")
print(f"Pending items: {stats['pending_items']}")
```

### Performance Metrics
| Stage | Latency | Notes |
|-------|---------|-------|
| COLLECT | <1ms | Input handling |
| FILTER | <5ms | Database query |
| ASSESS | 2-5s | Claude API call |
| VERIFY | 3-8s | PubMed search |
| ALERT | <10ms | Threshold check |
| REPORT | <100ms | JSON generation |
| **Total** | **5-13s** | Per post |

## Troubleshooting

### "LangGraph not available"
```bash
pip install -r requirements.txt
# Then restart the application
```

### "ANTHROPIC_API_KEY not configured"
```bash
export ANTHROPIC_API_KEY=sk-ant-your-key-here
python -m uvicorn app.main:app
```

### "PubMed search failed"
- Normal - network transient issue
- Pipeline uses original LLM confidence
- Retries automatically

### "Assessment taking too long"
- VERIFY node queries PubMed (3-8s per post)
- Normal behavior, not a bug
- Processing 60 posts = ~6-13 minutes

### "No alerts being sent"
- Check SendGrid configuration in `.env`
- Verify `REPORT_RECIPIENTS` is set
- Test with `/api/test-alert` endpoint

## Next Steps

### 1. Run Full System
```bash
cd backend
docker-compose up
# or
ANTHROPIC_API_KEY=your_key python -m uvicorn app.main:app
```

### 2. Test with Real Data
- Use `/api/collect` to gather Reddit/YouTube posts
- Use `/api/assess` to process through pipeline
- Monitor real-time updates via `/api/alerts`

### 3. Expand Dataset
- Collect more posts (100+)
- Get clinician labels
- Run evaluation: `python evaluation.py`

### 4. Fine-tune Thresholds
- Monitor false positives/negatives
- Adjust alert thresholds in `alert_node()`
- Add domain-specific examples to LLM prompts

## Documentation

- **Full Reference**: `LANGGRAPH_PIPELINE.md`
- **Examples**: `tests_langgraph_examples.py`
- **Integration**: `pipeline_integration.py`
- **Architecture**: `langgraph_pipeline.py`

## Support

For issues or questions:
1. Check logs: `python -c "import logging; logging.basicConfig(level=logging.DEBUG)"`
2. Run tests: `python tests_langgraph_examples.py`
3. Review trace: `print(state.trace)` after processing

