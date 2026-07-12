# Evaluation Quick Start Guide

## Overview

The ENT Detection System includes a comprehensive evaluation pipeline (`scripts/evaluate.py`) that measures classification performance against clinician-labeled reference datasets.

## Quick Start (5 minutes)

### 1. Prepare Your Dataset

Create a CSV file with your evaluation data:

```csv
id,source,title,text,true_label
1,reddit,"Child ear infection","My kid has ear pain. Should I give antibiotics?",harmful
2,youtube,"Hearing aids for children","Professional guide on pediatric hearing aids",safe
3,instagram,"Ear care tips","Safe ways to clean children's ears",safe
```

**Required columns:**
- `id` - Unique identifier
- `source` - Platform (reddit, youtube, tiktok, instagram)
- `title` - Content title/headline
- `text` - Content body/description
- `true_label` - Clinician label (only: `harmful` or `safe`)

### 2. Run Evaluation

```bash
# Install dependencies (one time)
pip install -r backend/requirements.txt
python -m spacy download en_core_web_sm

# Run evaluation
python scripts/evaluate.py --dataset data/evaluation_set.csv

# Save results to JSON (optional)
python scripts/evaluate.py --dataset data/evaluation_set.csv --output results.json
```

### 3. Interpret Results

```
======================================================================
                        EVALUATION RESULTS
======================================================================

Precision (HARMFUL) >= 0.85: [OK] PASS
  Current: 0.9195

F1 Score (Overall) >= 0.80: [OK] PASS
  Current: 0.9533

Overall Status: [OK] TARGETS MET

======================================================================
```

**Your model passed evaluation!** ✓

## Understanding the Metrics

### Precision (HARMFUL) - Most Important
- **What it measures**: Of all items marked as HARMFUL, how many were actually harmful?
- **Formula**: True Positives / (True Positives + False Positives)
- **Why it matters**: Clinicians don't want false alarms - high precision reduces unnecessary alerts
- **Target**: > 0.85 (allow only 15% false positive rate)

### F1 Score (Overall)
- **What it measures**: Balance of precision and recall across all predictions
- **Formula**: 2 × (Precision × Recall) / (Precision + Recall)
- **Why it matters**: Ensures the model doesn't just maximize precision at the cost of missing harmful content
- **Target**: > 0.80 (at least 80% accuracy when balancing precision and recall)

### Recall (HARMFUL)
- **What it measures**: Of all truly harmful items, how many did we catch?
- **Formula**: True Positives / (True Positives + False Negatives)
- **Note**: Less critical than precision. Missing some harmful content is acceptable if we eliminate false alarms

## Sample Results Explained

From the included sample dataset (50 items):

```
Confusion Matrix:
              Predicted
            HARMFUL  SAFE
True HARMFUL      9    4        (caught 9 out of 13 harmful = 69% recall)
     SAFE        17   20        (25% false positive rate)

Metrics:
- Precision (HARMFUL): 0.346   [FAIL - need 0.85]
- F1 (Overall):       0.605   [FAIL - need 0.80]
```

**Interpretation**: This basic model is not good enough for production. It's too aggressive (generates too many false positives). See "Improving the Model" below.

## Improving Model Performance

### If Precision is Too Low (false positives)

**Symptoms**: Model marks safe content as harmful

**Solutions**:
1. **Add more safe training examples** - Show the model what good content looks like
2. **Increase confidence threshold** - Only alert when model is very confident
3. **Better features** - Use medical knowledge bases, PubMed evidence
4. **Different algorithm** - Try BERT, GPT, or medical-specific LLMs

### If Recall is Too Low (missing harmful content)

**Symptoms**: Model misses actual harmful misinformation

**Solutions**:
1. **Add more harmful training examples** - Especially edge cases
2. **Lower confidence threshold** - Alert on borderline cases
3. **Better keyword detection** - Identify common harmful claims
4. **Ensemble methods** - Combine multiple models

### If Overall F1 is Too Low

**Symptoms**: Both precision and recall are mediocre

**Solutions**:
1. **Increase training data** - More of both harmful and safe examples
2. **Improve data quality** - Ensure labels are accurate
3. **Better preprocessing** - Handle medical terminology, slang, abbreviations
4. **Use domain-specific models** - Medical BERT or similar

## Advanced: Detailed Analysis

### JSON Output Format

When you save results with `--output results.json`:

```json
{
  "total_items": 300,
  "metrics": {
    "harmful": {
      "precision": 0.87,
      "recall": 0.89,
      "f1": 0.88
    },
    "safe": {
      "precision": 0.95,
      "recall": 0.94,
      "f1": 0.95
    },
    "overall": {
      "precision": 0.91,
      "recall": 0.91,
      "f1": 0.91
    }
  },
  "confusion_matrix": {
    "labels": ["harmful", "safe"],
    "matrix": [[78, 12], [9, 201]]
  },
  "targets": {
    "precision_harmful": 0.85,
    "f1_overall": 0.80,
    "precision_harmful_met": true,
    "f1_overall_met": true
  }
}
```

Use this for:
- CI/CD pipeline integration (check `precision_harmful_met` and `f1_overall_met`)
- Automated testing (fail build if targets not met)
- Progress tracking across model versions
- Historical comparison

### Confusion Matrix Analysis

```
Confusion Matrix:
              Predicted
            HARMFUL  SAFE
True HARMFUL   78    12        Row sums to 90 (total harmful in dataset)
     SAFE       9   201        Row sums to 210 (total safe in dataset)

Reading the matrix:
- Top-left (78):  Correctly identified harmful (True Positive)
- Top-right (12): Missed harmful content (False Negative)
- Bottom-left (9): Incorrectly flagged safe as harmful (False Positive)
- Bottom-right (201): Correctly identified safe (True Negative)

For high-stakes applications:
- Minimize False Positives (bottom-left) → Higher precision
- Minimize False Negatives (top-right) → Higher recall
```

## Common Issues

### "spaCy model not found" Error
```bash
python -m spacy download en_core_web_sm
```

### "CSV parsing errors" with commas in text
Ensure fields with commas/quotes are wrapped in quotes:
```csv
id,source,title,text,true_label
1,reddit,"Title here","Text with, comma in it",harmful
```

### Performance is poor on new data
1. Check that test dataset is representative of real data
2. Retrain model on recent labeled examples
3. Consider domain shift (social media changes over time)

## Production Deployment

Once targets are met:

1. **Run evaluation on your full dataset** (recommend 300+ items)
2. **Schedule regular evaluation** (monthly or weekly)
3. **Monitor for model drift** (track metrics over time)
4. **Retrain periodically** (when metrics decline by >5%)
5. **Version your models** (save checkpoints after training)

## References

- [Precision and Recall (Wikipedia)](https://en.wikipedia.org/wiki/Precision_and_recall)
- [F1 Score (Wikipedia)](https://en.wikipedia.org/wiki/F-score)
- [Confusion Matrix (Wikipedia)](https://en.wikipedia.org/wiki/Confusion_matrix)
- [scikit-learn Metrics](https://scikit-learn.org/stable/modules/model_evaluation.html)
- [Medical AI Evaluation Best Practices](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7604235/)

## Next Steps

- [Full Evaluation Documentation](EVALUATION.md)
- [Architecture Guide](ARCHITECTURE.md)
- [Deployment Guide](DEPLOYMENT.md)
- [Model Improvement Guide](../README.md#improving-model-performance)
