"""
Evaluation framework for pediatric ENT health misinformation classifier.

Validates classifier performance against clinician-labeled reference dataset.
Target metrics:
- Precision on HARMFUL class: > 0.85
- F1 score overall: > 0.80
"""

import csv
import json
import logging
from typing import List, Tuple, Dict
from pathlib import Path
from dataclasses import dataclass

import spacy
from sklearn.metrics import (
    precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)

from app.pipeline import classify_text
from app.llm_classifier import classify_with_llm

logger = logging.getLogger(__name__)


@dataclass
class LabeledPost:
    """Clinician-labeled post for evaluation."""
    text: str
    label: str  # 'harmful' or 'safe'
    source: str
    notes: str = ""


class EvaluationDataset:
    """Load and manage evaluation dataset."""

    def __init__(self, csv_path: str):
        self.csv_path = Path(csv_path)
        self.posts: List[LabeledPost] = []
        self.load()

    def load(self):
        """Load labeled posts from CSV."""
        if not self.csv_path.exists():
            logger.error(f"Dataset not found: {self.csv_path}")
            raise FileNotFoundError(f"Dataset CSV not found: {self.csv_path}")

        with open(self.csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if not row.get('text') or not row.get('label'):
                    continue

                post = LabeledPost(
                    text=row['text'].strip(),
                    label=row['label'].strip().lower(),
                    source=row.get('source', 'unknown'),
                    notes=row.get('notes', '')
                )

                if post.label not in ['harmful', 'safe']:
                    logger.warning(f"Skipping post with invalid label: {post.label}")
                    continue

                self.posts.append(post)

        logger.info(f"Loaded {len(self.posts)} labeled posts from {self.csv_path}")

        # Print distribution
        harmful_count = sum(1 for p in self.posts if p.label == 'harmful')
        safe_count = sum(1 for p in self.posts if p.label == 'safe')
        logger.info(f"Distribution - HARMFUL: {harmful_count}, SAFE: {safe_count}")

    def __len__(self):
        return len(self.posts)

    def __iter__(self):
        return iter(self.posts)


class ClassifierEvaluator:
    """Evaluate classifier performance on labeled dataset."""

    def __init__(self, use_llm: bool = True):
        self.use_llm = use_llm
        if not use_llm:
            self.nlp = spacy.load('en_core_web_sm')
        self.predictions = []
        self.ground_truth = []

    def evaluate_post(self, post: LabeledPost) -> Tuple[str, float]:
        """Classify a single post and return prediction + confidence."""
        try:
            if self.use_llm:
                label, confidence, _ = classify_with_llm(post.text)
            else:
                label, confidence, _ = classify_text(self.nlp, post.text)
            return label, confidence
        except Exception as e:
            logger.error(f"Classification failed for post: {e}")
            return 'safe', 0.5  # Default to safe on error

    def run_evaluation(self, dataset: EvaluationDataset) -> Dict:
        """Run evaluation on entire dataset."""
        logger.info(f"Starting evaluation on {len(dataset)} posts...")

        self.predictions = []
        self.ground_truth = []

        for i, post in enumerate(dataset):
            if (i + 1) % 10 == 0:
                logger.info(f"Processed {i + 1}/{len(dataset)} posts...")

            pred_label, confidence = self.evaluate_post(post)
            self.predictions.append(pred_label)
            self.ground_truth.append(post.label)

        return self.compute_metrics()

    def compute_metrics(self) -> Dict:
        """Compute evaluation metrics."""
        if not self.predictions:
            raise ValueError("No predictions to evaluate")

        metrics = {
            'total_samples': len(self.predictions),
            'accuracy': self._compute_accuracy(),
            'precision_harmful': precision_score(
                self.ground_truth, self.predictions,
                labels=['harmful', 'safe'], pos_label='harmful'
            ),
            'recall_harmful': recall_score(
                self.ground_truth, self.predictions,
                labels=['harmful', 'safe'], pos_label='harmful'
            ),
            'precision_safe': precision_score(
                self.ground_truth, self.predictions,
                labels=['harmful', 'safe'], pos_label='safe'
            ),
            'recall_safe': recall_score(
                self.ground_truth, self.predictions,
                labels=['harmful', 'safe'], pos_label='safe'
            ),
            'f1_harmful': f1_score(
                self.ground_truth, self.predictions,
                labels=['harmful', 'safe'], pos_label='harmful'
            ),
            'f1_safe': f1_score(
                self.ground_truth, self.predictions,
                labels=['harmful', 'safe'], pos_label='safe'
            ),
            'f1_macro': f1_score(
                self.ground_truth, self.predictions,
                labels=['harmful', 'safe'], average='macro'
            ),
        }

        # Confusion matrix
        cm = confusion_matrix(
            self.ground_truth, self.predictions,
            labels=['harmful', 'safe']
        )
        metrics['confusion_matrix'] = {
            'true_harmful': int(cm[0, 0]),
            'false_safe': int(cm[0, 1]),
            'false_harmful': int(cm[1, 0]),
            'true_safe': int(cm[1, 1]),
        }

        # Classification report
        metrics['classification_report'] = classification_report(
            self.ground_truth, self.predictions,
            labels=['harmful', 'safe'],
            output_dict=True
        )

        return metrics

    def _compute_accuracy(self) -> float:
        """Compute overall accuracy."""
        if not self.predictions:
            return 0.0
        correct = sum(1 for pred, true in zip(self.predictions, self.ground_truth) if pred == true)
        return correct / len(self.predictions)

    def print_report(self, metrics: Dict):
        """Print formatted evaluation report."""
        print("\n" + "="*80)
        print("CLASSIFIER EVALUATION REPORT")
        print("="*80)

        print(f"\nDataset: {metrics['total_samples']} samples")
        print(f"Accuracy: {metrics['accuracy']:.4f}")

        print("\n--- HARMFUL CLASS (Primary Target) ---")
        print(f"Precision: {metrics['precision_harmful']:.4f} (Target: > 0.85)")
        print(f"Recall:    {metrics['recall_harmful']:.4f}")
        print(f"F1 Score:  {metrics['f1_harmful']:.4f}")

        print("\n--- SAFE CLASS ---")
        print(f"Precision: {metrics['precision_safe']:.4f}")
        print(f"Recall:    {metrics['recall_safe']:.4f}")
        print(f"F1 Score:  {metrics['f1_safe']:.4f}")

        print("\n--- OVERALL ---")
        print(f"Macro F1:  {metrics['f1_macro']:.4f} (Target: > 0.80)")

        print("\n--- CONFUSION MATRIX ---")
        cm = metrics['confusion_matrix']
        print(f"True Harmful:   {cm['true_harmful']}")
        print(f"False Safe:     {cm['false_safe']}")
        print(f"False Harmful:  {cm['false_harmful']}")
        print(f"True Safe:      {cm['true_safe']}")

        print("\n--- TARGETS ---")
        harmful_met = metrics['precision_harmful'] > 0.85
        f1_met = metrics['f1_macro'] > 0.80
        print(f"Precision > 0.85 (HARMFUL): {'✓ PASS' if harmful_met else '✗ FAIL'}")
        print(f"F1 > 0.80 (Overall):        {'✓ PASS' if f1_met else '✗ FAIL'}")

        if harmful_met and f1_met:
            print("\n🎉 All targets met!")
        else:
            print("\n⚠️  Targets not met. Review classifier improvements.")

        print("="*80 + "\n")

    def save_results(self, output_path: str, metrics: Dict):
        """Save evaluation results to JSON."""
        with open(output_path, 'w') as f:
            json.dump(metrics, f, indent=2)
        logger.info(f"Results saved to {output_path}")


def main():
    """Run evaluation."""
    import sys

    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Use LLM by default, can pass --no-llm to use spaCy fallback
    use_llm = '--no-llm' not in sys.argv

    try:
        # Load dataset
        dataset_path = 'evaluation_dataset.csv'
        dataset = EvaluationDataset(dataset_path)

        # Run evaluation
        evaluator = ClassifierEvaluator(use_llm=use_llm)
        metrics = evaluator.run_evaluation(dataset)

        # Print and save results
        evaluator.print_report(metrics)
        evaluator.save_results('evaluation_results.json', metrics)

        # Return exit code based on targets
        if metrics['precision_harmful'] > 0.85 and metrics['f1_macro'] > 0.80:
            return 0
        else:
            return 1

    except Exception as e:
        logger.error(f"Evaluation failed: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    import sys
    sys.exit(main())
