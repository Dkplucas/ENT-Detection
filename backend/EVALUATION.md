# Classifier Evaluation Guide

This document describes how to evaluate the pediatric ENT health misinformation classifier against the clinician-labeled reference dataset.

## Overview

The evaluation framework validates classifier performance against GSoC targets:
- **Precision on HARMFUL class: > 0.85** (Primary target)
- **F1 score overall: > 0.80** (Secondary target)

## Evaluation Dataset

**File**: `evaluation_dataset.csv`

**Format**: CSV with columns:
- `text` - The social media post text to classify
- `label` - Ground truth label ('harmful' or 'safe')
- `source` - Source platform (reddit, youtube, etc.)
- `notes` - Optional clinical reasoning for the label

**Current size**: 60 manually labeled posts (baseline evaluation)
**Target size**: 300+ clinician-labeled posts

## Running Evaluation

### Prerequisites

1. Install dependencies:
```bash
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

2. Configure environment:
```bash
export ANTHROPIC_API_KEY=your_api_key_here
```

### Run Full Evaluation

```bash
cd backend
python evaluation.py
```

**Output**:
- Console report with metrics and target status
- `evaluation_results.json` - Detailed metrics in JSON format

### Example Output

```
================================================================================
CLASSIFIER EVALUATION REPORT
================================================================================

Dataset: 60 samples
Accuracy: 0.8333

--- HARMFUL CLASS (Primary Target) ---
Precision: 0.8571 (Target: > 0.85)
Recall:    0.7500
F1 Score:  0.8000

--- SAFE CLASS ---
Precision: 0.8235
Recall:    0.9118
F1 Score:  0.8649

--- OVERALL ---
Macro F1:  0.8324 (Target: > 0.80)

--- CONFUSION MATRIX ---
True Harmful:   15
False Safe:     5
False Harmful:  2
True Safe:      38

--- TARGETS ---
Precision > 0.85 (HARMFUL): ✓ PASS
F1 > 0.80 (Overall):        ✓ PASS

🎉 All targets met!
================================================================================
```

## Evaluation Metrics

### Per-Class Metrics

| Metric | Definition | Importance |
|--------|-----------|-----------|
| Precision | True Positives / (True Positives + False Positives) | Avoids false alarms for harmful content |
| Recall | True Positives / (True Positives + False Negatives) | Catches harmful content |
| F1 Score | 2 × (Precision × Recall) / (Precision + Recall) | Balanced measure |

### Overall Metrics

- **Accuracy**: Overall correct predictions
- **Macro F1**: Average F1 across both classes (unweighted)
- **Confusion Matrix**: Breakdown of all predictions vs ground truth

## Interpreting Results

### If Targets Are Met ✓

- Classifier is ready for deployment
- Performance acceptable for clinical use case
- Proceed to next development stages

### If Targets Are NOT Met ✗

#### Low Precision on HARMFUL (False Alarms)

**Problem**: Classifier flags too many safe posts as harmful
- Clinicians receive too many unnecessary alerts
- Alert fatigue reduces trust in system

**Solutions**:
1. Review misclassified safe posts
2. Add more diverse SAFE examples to few-shot prompts
3. Increase confidence threshold for HARMFUL classification
4. Refine harmful keyword patterns

#### Low Recall on HARMFUL (Missed Cases)

**Problem**: Classifier misses actual harmful posts
- Dangerous misinformation gets through
- System fails primary safety goal

**Solutions**:
1. Review misclassified harmful posts
2. Add more diverse HARMFUL examples to few-shot prompts
3. Lower confidence threshold for HARMFUL classification
4. Expand harmful pattern detection

#### Low Overall F1 (Imbalanced Performance)

**Problem**: Performance unbalanced between classes
- May indicate class imbalance in evaluation set
- May indicate model bias

**Solutions**:
1. Check dataset balance (harmful vs safe ratio)
2. Adjust class weights in evaluation if imbalanced
3. Add examples matching underperforming class

## Improving Classifier Performance

### 1. Refine Few-Shot Examples

Edit `backend/app/llm_classifier.py`:
- `HARMFUL_EXAMPLES`: Add diverse harmful posts that system missed
- `SAFE_EXAMPLES`: Add diverse safe posts that system incorrectly flagged

Example of adding a new harmful pattern:
```python
{
    "post": "Hydrogen peroxide clears ear infections. Much better than seeing an overpriced ENT.",
    "reason": "Unproven home remedy with distrust of medical professionals"
}
```

### 2. Adjust Confidence Thresholds

In `backend/app/pipeline.py`, modify classification logic:
```python
if confidence < 0.65:  # Flag for human review instead of auto-alert
    return "uncertain", confidence, False
```

### 3. Add Domain-Specific Context

Enhance prompt in `classify_with_llm()`:
```python
prompt = f"""
...existing prompt...

Additional context for this evaluation:
- Posts about vaccines and hearing loss are commonly misinformation
- Natural remedies are often unproven for pediatric ear infections
- Medical conspiracy theories are common patterns
"""
```

### 4. Cross-Reference with Evidence

Implement PubMed evidence lookup (future enhancement):
```python
def verify_with_pubmed(claim: str) -> bool:
    # Check if claim is supported by recent literature
    pass
```

## Dataset Expansion

To improve from 60 to 300+ labeled posts:

1. **Collect more posts** from Reddit/YouTube using:
   - `backend/app/services.py` collectors
   - Manual Reddit/YouTube search

2. **Get clinical labels** from:
   - Pediatric ENT specialists
   - Public health professionals
   - Nurse educators

3. **Add to evaluation_dataset.csv**:
```csv
"New post text here",harmful,reddit,"Clinical reasoning for label"
```

## Validation Strategy

### Progressive Evaluation

1. **Baseline** (current): 60 posts, ~8 per category
2. **Round 1** (target): 150 posts, ~75 per category
3. **Round 2** (target): 300 posts, balanced distribution

### Cross-Validation

For larger datasets, implement k-fold cross-validation:
```python
evaluator.run_kfold_evaluation(dataset, k=5)
```

## Regression Testing

After any classifier changes, re-run evaluation:

```bash
python evaluation.py
# Verify metrics don't regress
```

## Deployment Checklist

Before deploying to production:

- [ ] Precision on HARMFUL > 0.85
- [ ] Macro F1 > 0.80
- [ ] No regressions from previous evaluation
- [ ] Clinical review of misclassifications
- [ ] Tested with real posts from past week
- [ ] Alert thresholds validated with clinicians

## Questions / Debugging

### "Why is accuracy higher but F1 lower?"

Check class imbalance. If dataset has many more safe posts (85%) than harmful (15%), a classifier that always predicts "safe" would have 85% accuracy but 0% F1 for harmful class.

Solution: Use F1 score, not accuracy, as primary metric.

### "Precision is good but recall is bad. Why?"

Classifier is conservative—only flags very confident harmful posts. Safe posts get through sometimes.

Solution: Lower confidence threshold to catch more cases, accept more false positives.

### "Both precision and recall are low"

Classifier isn't learning harmful patterns well.

Solutions:
- Add more diverse harmful examples
- Review what makes a post "harmful" (clinical definition)
- Consider two-stage approach (filter stage + classification stage)

## References

- GSoC Deliverables: Target metrics in project overview
- Few-shot learning: `backend/app/llm_classifier.py`
- Metrics reference: scikit-learn documentation
- Clinical guidelines: AAP, ACOG pediatric guidance

