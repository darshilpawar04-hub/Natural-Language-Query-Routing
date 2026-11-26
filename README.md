# NLP Query Normalization & Routing

A lightweight statistical NLP pipeline for cleaning noisy support queries, fixing spelling errors, extracting key clauses, classifying intent, routing to the right team, and generating a deterministic template response.

## Pipeline Stages

1. **Text Normalization** (`src/pipeline/cleaner.py`) — Removes URLs and emojis, collapses repeated punctuation, and normalizes quotes and whitespace.
2. **Spelling Correction** (`src/pipeline/spell_checker.py`) — Repairs typos using edit-distance candidates ($d \in \{1, 2\}$) ranked by Laplace-smoothed unigram and bigram probabilities.
3. **POS Tagging & Lemmatization** (`src/pipeline/linguist.py`) — Extracts nouns, verbs, lemmas, and content density.
4. **Critical Clause Extraction** (`src/pipeline/clause_extractor.py`) — Splits multi-clause text and retains the highest-scoring clauses using N-gram typicality, TF-IDF weights, and content density.
5. **Intent Classification** (`src/pipeline/classifier.py`) — Classifies queries into 5 categories (`Billing`, `Technical Issue`, `Account Access`, `Delivery`, `General Enquiry`) using TF-IDF + Multinomial Naive Bayes.
6. **Queue Routing** (`src/pipeline/classifier.py`) — Routes to the mapped department or escalates to `Human Review / Triage Queue` when confidence is below the threshold (default `0.35`).
7. **Template Response** (`src/pipeline/response_generator.py`) — Generates a structured response with a ticket reference from the extracted query, category, and routing status.

## Project Structure

- `main.py` — FastAPI server (`/` UI, `/api/process`, `/api/metrics`, `/api/config`, `/ws`)
- `api/` — Serverless entry points
- `src/pipeline/` — NLP modules and `PipelineCoordinator`
- `data/` — Support ticket dataset, domain vocabulary, and typo evaluation set
- `models/` — Saved vectorizer, Naive Bayes model, n-gram counts, and evaluation metrics
- `scripts/` — Training, evaluation, and test scripts
- `static/` & `public/` — Web interface

## Quick Start

```bash
# 1. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run tests
python scripts/test_pipeline.py
python scripts/evaluate.py
python scripts/test_server.py

# 4. Start the server
python main.py
```

Open `http://127.0.0.1:8000` in your browser.
