"""Comprehensive evaluation suite for the Intelligent Customer Support Agent."""
import json
import time
import sys
from pathlib import Path
from typing import Dict, Any, List

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import numpy as np
from sklearn.metrics import confusion_matrix, classification_report

from src.pipeline.coordinator import PipelineCoordinator
from src.config import MODELS_DIR, DATA_DIR, CATEGORIES


def run_evaluation():
    print("=" * 65)
    print("       INTELLIGENT CUSTOMER SUPPORT AGENT - EVALUATION REPORT")
    print("=" * 65)

    coordinator = PipelineCoordinator()
    coordinator.load_artifacts()

    # 1. Spelling Correction Evaluation on Held-Out Typo Dataset
    typo_eval_path = DATA_DIR / "typo_eval_set.json"
    with open(typo_eval_path, "r", encoding="utf-8") as f:
        eval_items = json.load(f)

    total_injected_typos = 0
    correctly_fixed_typos = 0
    false_positives = 0  # Clean words wrongly changed
    routing_successes = 0
    total_samples = len(eval_items)

    compression_rates_words = []
    compression_rates_chars = []
    latencies_ms = []

    y_true = []
    y_pred = []

    print("\n--- 1. Evaluating Typo Correction & Routing on Test Queries ---")
    for item in eval_items:
        raw = item["raw_text"]
        expected_cat = item["target_category"]
        expected_dept = item["expected_department"]
        expected_corrections = item.get("corrections", {})

        total_injected_typos += len(expected_corrections)

        # Process through pipeline
        t0 = time.time()
        result = coordinator.process_message(raw)
        elapsed_ms = (time.time() - t0) * 1000
        latencies_ms.append(elapsed_ms)

        pred_cat = result["step_5_classification"]["predicted_category"]
        pred_dept = result["step_6_routing"]["target_department"]
        y_true.append(expected_cat)
        y_pred.append(pred_cat)

        if pred_dept == expected_dept:
            routing_successes += 1

        # Check typo fixes
        corrections = result["step_2_spelling"]["corrections"]
        for c in corrections:
            orig = c["original"].lower()
            fixed = c["corrected"].lower()
            if orig in expected_corrections:
                if fixed == expected_corrections[orig].lower():
                    correctly_fixed_typos += 1
            else:
                # Altered a word that wasn't an intended typo
                false_positives += 1

        # Compression rate
        reduction = result["step_4_clauses"]["reduction"]
        compression_rates_words.append(reduction["word_reduction_percent"])
        compression_rates_chars.append(reduction["char_reduction_percent"])

        print(f"\n[Ticket #{item['id']}] Category: {expected_cat}")
        print(f"  Raw Input:       \"{raw}\"")
        print(f"  Spelling Fixed:  \"{result['step_2_spelling']['corrected_text']}\"")
        print(f"  Critical Clause: \"{result['step_4_clauses']['critical_query']}\"")
        print(f"  Routed To:       {pred_dept} (Confidence: {result['step_5_classification']['confidence_percentage']})")
        print(f"  Latency:         {elapsed_ms:.1f}ms")

    typo_accuracy = (correctly_fixed_typos / max(1, total_injected_typos)) * 100
    routing_accuracy = (routing_successes / max(1, total_samples)) * 100
    avg_word_compression = np.mean(compression_rates_words)
    avg_char_compression = np.mean(compression_rates_chars)
    avg_latency = np.mean(latencies_ms)

    print("\n" + "=" * 65)
    print("                      METRICS SUMMARY")
    print("=" * 65)
    print(f"Total Injected Typos Evaluated:   {total_injected_typos}")
    print(f"Typos Correctly Recovered:        {correctly_fixed_typos} ({typo_accuracy:.1f}%)")
    print(f"False Positives (Valid altered):  {false_positives}")
    print(f"Routing Accuracy to Department:   {routing_accuracy:.1f}% ({routing_successes}/{total_samples})")
    print(f"Average Token / Word Reduction:   {avg_word_compression:.1f}%")
    print(f"Average Character Reduction:      {avg_char_compression:.1f}%")
    print(f"Average End-to-End Latency:       {avg_latency:.2f} ms")

    # Confusion Matrix
    unique_labels = sorted(list(set(y_true + y_pred)))
    cm = confusion_matrix(y_true, y_pred, labels=unique_labels)
    report_dict = classification_report(y_true, y_pred, labels=unique_labels, output_dict=True, zero_division=0)

    print("\n--- Confusion Matrix ---")
    header = f"{'Label':<18} " + " ".join([f"{l[:5]:>7}" for l in unique_labels])
    print(header)
    print("-" * len(header))
    for i, row in enumerate(cm):
        row_str = f"{unique_labels[i]:<18} " + " ".join([f"{val:>7}" for val in row])
        print(row_str)

    # Save comprehensive evaluation report
    report_data = {
        "typo_evaluation": {
            "total_injected_typos": total_injected_typos,
            "correctly_fixed_typos": correctly_fixed_typos,
            "typo_accuracy_percent": round(typo_accuracy, 2),
            "false_positives": false_positives,
        },
        "routing_evaluation": {
            "total_test_queries": total_samples,
            "successful_routes": routing_successes,
            "routing_accuracy_percent": round(routing_accuracy, 2)
        },
        "query_compression": {
            "avg_word_reduction_percent": round(float(avg_word_compression), 2),
            "avg_char_reduction_percent": round(float(avg_char_compression), 2)
        },
        "system_performance": {
            "avg_latency_ms": round(float(avg_latency), 2)
        },
        "classification_metrics": report_dict,
        "confusion_matrix": {
            "labels": unique_labels,
            "matrix": cm.tolist()
        }
    }

    report_file = MODELS_DIR / "evaluation_report.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)

    print(f"\n[Saved full evaluation report to {report_file}]")
    print("=" * 65)


if __name__ == "__main__":
    run_evaluation()
