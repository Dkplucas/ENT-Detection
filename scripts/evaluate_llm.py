#!/usr/bin/env python3
"""
Evaluate the LLM-based classifier against the 300-post evaluation dataset.

This script tests the new Claude API classifier and compares performance
against the targets (Precision > 0.85, F1 > 0.80).

Usage:
    python scripts/evaluate_llm.py --dataset data/evaluation_set.csv
    python scripts/evaluate_llm.py --dataset data/evaluation_set.csv --output llm_results.json
"""

import sys
import os
import csv
import json
import argparse
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass

import numpy as np
from sklearn.metrics import (
    precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv(Path(__file__).parent.parent / 'backend' / '.env')

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'backend'))

from app.llm_classifier import classify_with_llm


@dataclass
class EvaluationResult:
    """Stores LLM evaluation metrics."""
    total_items: int
    true_labels: List[str]
    predicted_labels: List[str]
    confidences: List[float]

    precision_harmful: float
    recall_harmful: float
    f1_harmful: float

    precision_safe: float
    recall_safe: float
    f1_safe: float

    precision_overall: float
    recall_overall: float
    f1_overall: float

    confusion_matrix: List[List[int]]


class LLMEvaluator:
    """Evaluates the LLM classifier."""

    def __init__(self):
        """Initialize evaluator."""
        pass

    def load_dataset(self, filepath: str) -> List[Dict]:
        """Load evaluation dataset from CSV."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Dataset not found: {filepath}")

        items = []
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            required_fields = {'id', 'source', 'title', 'text', 'true_label'}

            if not reader.fieldnames or not required_fields.issubset(set(reader.fieldnames)):
                raise ValueError(f"CSV must contain fields: {required_fields}")

            for i, row in enumerate(reader, 1):
                if not row.get('text') or not row.get('true_label'):
                    print(f"Warning: Row {i} missing text or true_label, skipping")
                    continue

                label = row['true_label'].lower().strip()
                if label not in ['harmful', 'safe']:
                    print(f"Warning: Row {i} has invalid label '{label}', skipping")
                    continue

                items.append(row)

        if not items:
            raise ValueError("No valid items loaded from dataset")

        print(f"[OK] Loaded {len(items)} evaluation items from {filepath}")
        return items

    def evaluate(self, items: List[Dict]) -> EvaluationResult:
        """Run evaluation on dataset using LLM classifier."""
        true_labels = []
        predicted_labels = []
        confidences = []

        print(f"\nEvaluating {len(items)} items with LLM classifier...")
        print("(This may take a few minutes - Claude API called for each post)\n")

        for i, item in enumerate(items, 1):
            if i % 10 == 0 or i == 1:
                print(f"  Processing item {i}/{len(items)}...", flush=True)

            text = f"{item.get('title', '')} {item.get('text', '')}".strip()
            true_label = item['true_label'].lower().strip()

            try:
                predicted_label, confidence, reasoning = classify_with_llm(text)

                true_labels.append(true_label)
                predicted_labels.append(predicted_label)
                confidences.append(confidence)

            except Exception as e:
                print(f"[SKIP] Item {i}: {e}")
                continue

        if not true_labels:
            raise ValueError("No items were successfully evaluated")

        print(f"[OK] Successfully evaluated {len(true_labels)} items")

        # Calculate metrics
        result = self._calculate_metrics(true_labels, predicted_labels, confidences)
        return result

    def _calculate_metrics(
        self,
        true_labels: List[str],
        predicted_labels: List[str],
        confidences: List[float]
    ) -> EvaluationResult:
        """Calculate evaluation metrics."""
        true_array = np.array(true_labels)
        pred_array = np.array(predicted_labels)

        # Confusion matrix
        cm = confusion_matrix(true_array, pred_array, labels=['harmful', 'safe'])

        # Per-class metrics
        precision_h = precision_score(true_array, pred_array, pos_label='harmful', zero_division=0)
        recall_h = recall_score(true_array, pred_array, pos_label='harmful', zero_division=0)
        f1_h = f1_score(true_array, pred_array, pos_label='harmful', zero_division=0)

        precision_s = precision_score(true_array, pred_array, pos_label='safe', zero_division=0)
        recall_s = recall_score(true_array, pred_array, pos_label='safe', zero_division=0)
        f1_s = f1_score(true_array, pred_array, pos_label='safe', zero_division=0)

        # Overall metrics
        precision_overall = precision_score(true_array, pred_array, average='weighted', zero_division=0)
        recall_overall = recall_score(true_array, pred_array, average='weighted', zero_division=0)
        f1_overall = f1_score(true_array, pred_array, average='weighted', zero_division=0)

        return EvaluationResult(
            total_items=len(true_labels),
            true_labels=true_labels,
            predicted_labels=predicted_labels,
            confidences=confidences,
            precision_harmful=precision_h,
            recall_harmful=recall_h,
            f1_harmful=f1_h,
            precision_safe=precision_s,
            recall_safe=recall_s,
            f1_safe=f1_s,
            precision_overall=precision_overall,
            recall_overall=recall_overall,
            f1_overall=f1_overall,
            confusion_matrix=cm.tolist(),
        )


class LLMReporter:
    """Generates LLM evaluation reports."""

    TARGET_PRECISION_HARMFUL = 0.85
    TARGET_F1_OVERALL = 0.80

    @staticmethod
    def print_report(result: EvaluationResult) -> None:
        """Print evaluation report."""
        print("\n" + "="*70)
        print("LLM CLASSIFIER EVALUATION RESULTS".center(70))
        print("="*70)

        print(f"\nDataset Size: {result.total_items} items")
        print(f"Evaluations: {len(result.predicted_labels)}")

        # Class distribution
        harmful_true = sum(1 for l in result.true_labels if l == 'harmful')
        safe_true = sum(1 for l in result.true_labels if l == 'safe')
        print(f"\nTrue Label Distribution:")
        print(f"  HARMFUL: {harmful_true} ({100*harmful_true/len(result.true_labels):.1f}%)")
        print(f"  SAFE:    {safe_true} ({100*safe_true/len(result.true_labels):.1f}%)")

        # Confusion matrix
        print(f"\nConfusion Matrix:")
        print(f"                Predicted")
        print(f"              HARMFUL  SAFE")
        print(f"True HARMFUL  {result.confusion_matrix[0][0]:6d} {result.confusion_matrix[0][1]:6d}")
        print(f"     SAFE     {result.confusion_matrix[1][0]:6d} {result.confusion_matrix[1][1]:6d}")

        # Detailed metrics
        print(f"\n{'Metric':<20} {'HARMFUL':<12} {'SAFE':<12} {'OVERALL':<12}")
        print("-" * 56)
        print(f"{'Precision':<20} {result.precision_harmful:<12.4f} {result.precision_safe:<12.4f} {result.precision_overall:<12.4f}")
        print(f"{'Recall':<20} {result.recall_harmful:<12.4f} {result.recall_safe:<12.4f} {result.recall_overall:<12.4f}")
        print(f"{'F1 Score':<20} {result.f1_harmful:<12.4f} {result.f1_safe:<12.4f} {result.f1_overall:<12.4f}")

        # Confidence analysis
        avg_confidence = np.mean(result.confidences)
        min_confidence = np.min(result.confidences)
        max_confidence = np.max(result.confidences)
        print(f"\nConfidence Scores:")
        print(f"  Average: {avg_confidence:.4f}")
        print(f"  Min:     {min_confidence:.4f}")
        print(f"  Max:     {max_confidence:.4f}")

        # Targets
        print(f"\n" + "="*70)
        print("TARGET EVALUATION".center(70))
        print("="*70)

        harmful_precision_ok = result.precision_harmful >= LLMReporter.TARGET_PRECISION_HARMFUL
        f1_overall_ok = result.f1_overall >= LLMReporter.TARGET_F1_OVERALL

        status_h = "[OK] PASS" if harmful_precision_ok else "[FAIL] FAIL"
        print(f"\nPrecision (HARMFUL) >= {LLMReporter.TARGET_PRECISION_HARMFUL}: {status_h}")
        print(f"  Current: {result.precision_harmful:.4f}")
        if not harmful_precision_ok:
            gap = LLMReporter.TARGET_PRECISION_HARMFUL - result.precision_harmful
            print(f"  Gap: {gap:.4f} (need +{gap:.2%})")
        else:
            gained = result.precision_harmful - 0.2577  # Baseline
            print(f"  Improvement from baseline (0.2577): +{gained:.4f} ({100*gained/0.2577:.1f}%)")

        status_f1 = "[OK] PASS" if f1_overall_ok else "[FAIL] FAIL"
        print(f"\nF1 Score (Overall) >= {LLMReporter.TARGET_F1_OVERALL}: {status_f1}")
        print(f"  Current: {result.f1_overall:.4f}")
        if not f1_overall_ok:
            gap = LLMReporter.TARGET_F1_OVERALL - result.f1_overall
            print(f"  Gap: {gap:.4f} (need +{gap:.2%})")
        else:
            gained = result.f1_overall - 0.4650  # Baseline
            print(f"  Improvement from baseline (0.4650): +{gained:.4f} ({100*gained/0.4650:.1f}%)")

        # Overall status
        overall_status = "[OK] TARGETS MET" if (harmful_precision_ok and f1_overall_ok) else "[FAIL] TARGETS NOT MET"
        print(f"\nOverall Status: {overall_status}")
        print("="*70 + "\n")

    @staticmethod
    def save_json(result: EvaluationResult, filepath: str) -> None:
        """Save results to JSON."""
        output = {
            'total_items': result.total_items,
            'model': 'LLM-based (Claude API with few-shot prompting)',
            'metrics': {
                'harmful': {
                    'precision': result.precision_harmful,
                    'recall': result.recall_harmful,
                    'f1': result.f1_harmful
                },
                'safe': {
                    'precision': result.precision_safe,
                    'recall': result.recall_safe,
                    'f1': result.f1_safe
                },
                'overall': {
                    'precision': result.precision_overall,
                    'recall': result.recall_overall,
                    'f1': result.f1_overall
                }
            },
            'confusion_matrix': {
                'labels': ['harmful', 'safe'],
                'matrix': result.confusion_matrix
            },
            'targets': {
                'precision_harmful': LLMReporter.TARGET_PRECISION_HARMFUL,
                'f1_overall': LLMReporter.TARGET_F1_OVERALL,
                'precision_harmful_met': result.precision_harmful >= LLMReporter.TARGET_PRECISION_HARMFUL,
                'f1_overall_met': result.f1_overall >= LLMReporter.TARGET_F1_OVERALL
            },
            'baseline_comparison': {
                'baseline_precision_harmful': 0.2577,
                'baseline_f1_overall': 0.4650,
                'precision_improvement_percent': 100 * (result.precision_harmful - 0.2577) / 0.2577,
                'f1_improvement_percent': 100 * (result.f1_overall - 0.4650) / 0.4650
            }
        }

        with open(filepath, 'w') as f:
            json.dump(output, f, indent=2)
        print(f"[OK] Results saved to {filepath}")


def main():
    parser = argparse.ArgumentParser(
        description='Evaluate LLM-based classifier on labeled dataset',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/evaluate_llm.py --dataset data/evaluation_set.csv
  python scripts/evaluate_llm.py --dataset data/evaluation_set.csv --output llm_results.json
        """
    )
    parser.add_argument('--dataset', required=True, help='Path to evaluation dataset CSV')
    parser.add_argument('--output', help='Path to save JSON results (optional)')

    args = parser.parse_args()

    # Check for API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("\n[ERROR] ANTHROPIC_API_KEY environment variable not set!")
        print("Please set your Anthropic API key:")
        print("  export ANTHROPIC_API_KEY='your-key-here'")
        sys.exit(1)

    try:
        # Load and evaluate
        evaluator = LLMEvaluator()
        items = evaluator.load_dataset(args.dataset)
        result = evaluator.evaluate(items)

        # Report
        LLMReporter.print_report(result)

        # Save if requested
        if args.output:
            LLMReporter.save_json(result, args.output)

        # Exit with status
        targets_met = (
            result.precision_harmful >= LLMReporter.TARGET_PRECISION_HARMFUL and
            result.f1_overall >= LLMReporter.TARGET_F1_OVERALL
        )

        sys.exit(0 if targets_met else 1)

    except Exception as e:
        print(f"\n[ERROR] {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == '__main__':
    main()
