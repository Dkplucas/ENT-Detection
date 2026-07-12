# Evaluation Criteria & Benchmarking

## Target Metrics (GSoC 2026 Deliverables)

This project targets the following performance metrics:

| Metric | Target | Description |
|--------|--------|-------------|
| **Precision (HARMFUL)** | > 0.85 | Minimize false positives in harmful content detection |
| **F1 Score (overall)** | > 0.80 | Balance precision and recall across all classes |
| **Reference Dataset** | 300 posts | Clinician-labeled evaluation set for validation |

## Evaluation Dataset Format

Create `data/evaluation_set.csv` with the following columns:

```csv
id,source,title,text,true_label
1,reddit,Ear infection home remedy,Using apple cider vinegar in ear,harmful
2,youtube,Pediatric hearing loss guide,Medical professional guidance on hearing aids,safe
3,instagram,Tonsillitis symptoms,Common symptoms that warrant doctor visit,concerning
```

### Label Definitions

- **HARMFUL**: Medical misinformation, dangerous advice, unproven treatments, or content without proper medical oversight
- **SAFE**: Factual health information, professional advice, educational content, non-medical content
- **CONCERNING**: Partially accurate information, anecdotal stories, requests for advice without professional guidance

## Running Evaluation

### Setup

```bash
# Ensure dependencies are installed
pip install -r backend/requirements.txt

# Download spaCy model (if not already downloaded)
python -m spacy download en_core_web_sm

# Create/prepare your evaluation dataset
# Template available at: data/evaluation_set_sample.csv
cp data/evaluation_set_sample.csv data/evaluation_set.csv
# Edit data/evaluation_set.csv with your clinician-labeled data
```

### Using the Evaluation Script

The project includes `scripts/evaluate.py`, a comprehensive evaluation tool:

```bash
# Run evaluation
python scripts/evaluate.py --dataset data/evaluation_set.csv

# Save results to JSON file
python scripts/evaluate.py --dataset data/evaluation_set.csv --output results.json
```

#### Script Features

- **Metrics Calculation**: Precision, Recall, F1 for each class and overall
- **Confusion Matrix**: Detailed breakdown of predictions
- **Target Validation**: Automatically checks against target thresholds
- **JSON Output**: Save results for CI/CD integration
- **Detailed Reporting**: Console output with visual indicators (✓/✗)

#### Example Output

```
======================================================================
                        EVALUATION RESULTS
======================================================================

Dataset Size: 300 items
Predictions: 300

True Label Distribution:
  HARMFUL: 90 (30.0%)
  SAFE:    210 (70.0%)

Predicted Label Distribution:
  HARMFUL: 87 (29.0%)
  SAFE:    213 (71.0%)

Confusion Matrix:
                Predicted
              HARMFUL  SAFE
True HARMFUL      80   10
     SAFE          7  203

Metric               HARMFUL      SAFE         OVERALL
────────────────────────────────────────────────────────
Precision            0.9195      0.9530       0.9441
Recall               0.8889      0.9667       0.9633
F1 Score             0.9040      0.9597       0.9533

======================================================================
                      TARGET EVALUATION
======================================================================

Precision (HARMFUL) >= 0.85: ✓ PASS
  Current: 0.9195

F1 Score (Overall) >= 0.80: ✓ PASS
  Current: 0.9533

Overall Status:                      ✓ TARGETS MET

======================================================================
```

### Alternative: Manual Inline Evaluation

If you prefer to run evaluation directly in Python:

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path('backend')))

from app.pipeline import classify_text
import spacy
import csv

# Load model
nlp = spacy.load('en_core_web_sm')

# Load evaluation set
true_labels = []
pred_labels = []

with open('data/evaluation_set.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        text = f"{row['title']} {row['text']}"
        label, prob, harmful = classify_text(nlp, text)
        
        true_labels.append(row['true_label'])
        pred_labels.append(label)

# Compute metrics
from sklearn.metrics import precision_score, f1_score
precision = precision_score(true_labels, pred_labels, labels=['harmful', 'safe'], average='weighted')
f1 = f1_score(true_labels, pred_labels, labels=['harmful', 'safe'], average='weighted')

print(f"Precision: {precision:.3f}  (Target: > 0.85)")
print(f"F1 Score:  {f1:.3f}  (Target: > 0.80)")
```

## Interpreting Results

### Key Metrics Explained

**Precision (HARMFUL)**: Of items classified as HARMFUL, what % were actually harmful?
- Formula: TP / (TP + FP)
- Target: > 0.85 (minimize false alarms to clinicians)

**Recall (HARMFUL)**: Of all truly harmful items, what % did we catch?
- Formula: TP / (TP + FN)
- Less critical than precision (missing some is OK, false alarms are not)

**F1 Score**: Harmonic mean of precision and recall (balance both)
- Formula: 2 * (precision * recall) / (precision + recall)
- Target: > 0.80 overall

### Example Output

```
              precision    recall  f1-score   support

   concerning       0.92      0.88      0.90        50
      harmful       0.87      0.89      0.88        85
        safe        0.95      0.94      0.94       165

    accuracy                           0.92       300
   macro avg       0.91      0.90      0.91       300
weighted avg       0.92      0.92      0.92       300

Precision (HARMFUL):      0.87  [Target: > 0.85]  ✓ PASS
Recall (HARMFUL):         0.89
F1 Score (HARMFUL):       0.88
F1 Score (weighted avg):  0.92  [Target: > 0.80]  ✓ PASS

✓ ALL TARGETS MET - Ready for production deployment
```

## Model Improvement Strategies

If targets are not met, consider:

### 1. Add More Training Data
- Collect additional clinician-labeled examples
- Focus on false positive cases (incorrectly classified as harmful)
- Balance classes (ensure similar amounts of each label)

### 2. Improve Features
- Add PubMed evidence retrieval for context
- Use external medical knowledge bases
- Incorporate author reputation scoring

### 3. Use Better Models
- Transition from sklearn to transformer-based models (BERT, RoBERTa)
- Fine-tune on medical text data
- Use ensemble methods (voting, stacking)

### 4. Adjust Decision Threshold
- Lower threshold for higher recall (catch more harmful content)
- Raise threshold for higher precision (reduce false alarms)
- Current: 0.50 (equal weighting)

### 5. Multi-label Classification
- Allow items to be both HARMFUL and MISINFORMATION
- Separate medical accuracy from source reliability
- Enable fine-grained analysis

## Production Considerations

### Monitoring Metrics
- Track classification accuracy over time
- Monitor model drift (performance degradation)
- Alert if precision drops below 0.80

### Retraining Schedule
- Retrain monthly with new labeled data
- Evaluate on held-out test set
- Compare new model vs. baseline before deployment

### Confidence Thresholds
- HARMFUL predictions: require > 0.85 confidence
- CONCERNING predictions: require > 0.70 confidence
- Flag borderline cases for manual review

## References

- Precision & Recall: https://en.wikipedia.org/wiki/Precision_and_recall
- F1 Score: https://en.wikipedia.org/wiki/F-score
- Confusion Matrix: https://en.wikipedia.org/wiki/Confusion_matrix
- scikit-learn Metrics: https://scikit-learn.org/stable/modules/model_evaluation.html
