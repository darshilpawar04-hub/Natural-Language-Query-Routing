"""Train the N-gram language model, TF-IDF vectorizer, and Naive Bayes classifier."""
import csv
import json
import re
from pathlib import Path
from collections import Counter, defaultdict
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def tokenize(text: str):
    """Simple clean word tokenizer for n-grams and vocabulary."""
    return [w.lower() for w in re.findall(r"\b[\w'-]+\b", text)]


def train():
    tickets_csv = DATA_DIR / "support_tickets.csv"
    domain_vocab_file = DATA_DIR / "domain_vocab.txt"

    if not tickets_csv.exists():
        raise FileNotFoundError(f"Missing {tickets_csv}. Please run generate_dataset.py first.")

    texts = []
    categories = []

    with open(tickets_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            texts.append(row["text"])
            categories.append(row["category"])

    print(f"Loaded {len(texts)} tickets across categories: {set(categories)}")

    # 1. Build Vocabulary & Bigram counts
    word_counts = Counter()
    bigram_counts = defaultdict(Counter)

    for text in texts:
        tokens = tokenize(text)
        for i, token in enumerate(tokens):
            word_counts[token] += 1
            if i > 0:
                prev_token = tokens[i - 1]
                bigram_counts[prev_token][token] += 1

    # Inject domain vocabulary with baseline frequency
    if domain_vocab_file.exists():
        with open(domain_vocab_file, "r", encoding="utf-8") as f:
            for line in f:
                w = line.strip().lower()
                if w and w not in word_counts:
                    word_counts[w] = 5

    # Convert bigram defaultdict to normal dict
    bigram_serializable = {k: dict(v) for k, v in bigram_counts.items()}

    # Save vocab.json & bigrams.json
    vocab_path = MODELS_DIR / "vocab.json"
    with open(vocab_path, "w", encoding="utf-8") as f:
        json.dump(dict(word_counts), f, indent=2)

    bigram_path = MODELS_DIR / "bigrams.json"
    with open(bigram_path, "w", encoding="utf-8") as f:
        json.dump(bigram_serializable, f, indent=2)

    print(f"Saved vocabulary ({len(word_counts)} words) to {vocab_path}")
    print(f"Saved bigram counts to {bigram_path}")

    # 2. Train TF-IDF Vectorizer
    # Uses unigrams and bigrams, sublinear term frequency
    tfidf_vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
        stop_words="english"
    )
    X = tfidf_vectorizer.fit_transform(texts)
    y = categories

    tfidf_path = MODELS_DIR / "tfidf_vectorizer.joblib"
    joblib.dump(tfidf_vectorizer, tfidf_path)
    print(f"Saved TF-IDF vectorizer (vocabulary size: {len(tfidf_vectorizer.vocabulary_)}) to {tfidf_path}")

    # 3. Train Multinomial Naive Bayes with Laplace Smoothing (alpha=1.0)
    nb_model = MultinomialNB(alpha=1.0)

    # Perform 5-fold Stratified Cross-Validation for rigorous evaluation
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scoring = ["accuracy", "precision_weighted", "recall_weighted", "f1_weighted"]
    cv_results = cross_validate(nb_model, X, y, cv=cv, scoring=scoring)

    acc = float(cv_results["test_accuracy"].mean())
    prec = float(cv_results["test_precision_weighted"].mean())
    rec = float(cv_results["test_recall_weighted"].mean())
    f1 = float(cv_results["test_f1_weighted"].mean())

    print("\n--- 5-Fold Cross Validation Results ---")
    print(f"Accuracy:  {acc:.4f} (+/- {cv_results['test_accuracy'].std():.4f})")
    print(f"Precision: {prec:.4f}")
    print(f"Recall:    {rec:.4f}")
    print(f"F1-Score:  {f1:.4f}")

    # Fit final model on all data
    nb_model.fit(X, y)
    nb_path = MODELS_DIR / "naive_bayes_model.joblib"
    joblib.dump(nb_model, nb_path)
    print(f"Saved trained Naive Bayes model to {nb_path}")

    # Save metrics report
    metrics = {
        "dataset_size": len(texts),
        "classes": list(set(categories)),
        "cv_accuracy": round(acc, 4),
        "cv_precision": round(prec, 4),
        "cv_recall": round(rec, 4),
        "cv_f1": round(f1, 4),
        "tfidf_features_count": len(tfidf_vectorizer.vocabulary_),
        "vocabulary_size": len(word_counts)
    }

    metrics_path = MODELS_DIR / "metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"Saved evaluation metrics to {metrics_path}\n")


if __name__ == "__main__":
    train()
