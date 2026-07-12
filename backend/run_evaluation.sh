#!/bin/bash

# Evaluation script for pediatric ENT health classifier
# Usage: ./run_evaluation.sh

set -e

echo "================================"
echo "Pediatric ENT Classifier Evaluation"
echo "================================"
echo ""

# Check if environment variables are set
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "⚠️  Warning: ANTHROPIC_API_KEY not set"
    echo "Please set it before running:"
    echo "  export ANTHROPIC_API_KEY=your_key_here"
    echo ""
fi

# Check if spaCy model is installed
python -c "import spacy; spacy.load('en_core_web_sm')" 2>/dev/null || {
    echo "📥 Installing spaCy model..."
    python -m spacy download en_core_web_sm
}

# Check dataset exists
if [ ! -f "evaluation_dataset.csv" ]; then
    echo "❌ Error: evaluation_dataset.csv not found"
    echo "Please create the evaluation dataset first"
    exit 1
fi

echo "📊 Running evaluation..."
echo ""

# Run evaluation
python evaluation.py

EXIT_CODE=$?

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ Evaluation completed successfully"
    echo "📄 Results saved to evaluation_results.json"
else
    echo "⚠️  Evaluation completed with issues"
    echo "📄 Check evaluation_results.json for details"
fi

exit $EXIT_CODE
