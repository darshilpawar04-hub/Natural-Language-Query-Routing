"""Pipeline Coordinator: orchestrates all 6 NLP and routing steps."""
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional
import joblib

from src.config import MODELS_DIR, DATA_DIR, CONFIDENCE_THRESHOLD, DEPARTMENT_MAPPING
from src.pipeline.cleaner import TextCleaner
from src.pipeline.spell_checker import SpellChecker
from src.pipeline.linguist import TextLinguist
from src.pipeline.clause_extractor import ClauseExtractor
from src.pipeline.classifier import SupportClassifier
from src.pipeline.llm_agent import LLMAgent


class PipelineCoordinator:
    def __init__(self, models_dir: Path = MODELS_DIR, data_dir: Path = DATA_DIR):
        self.models_dir = Path(models_dir)
        self.data_dir = Path(data_dir)
        self.is_loaded = False

        # Sub-modules
        self.cleaner = TextCleaner()
        self.linguist = TextLinguist()
        self.spell_checker: Optional[SpellChecker] = None
        self.clause_extractor: Optional[ClauseExtractor] = None
        self.classifier: Optional[SupportClassifier] = None
        self.llm_agent = LLMAgent()

    def load_artifacts(self):
        """Loads all artifacts once at startup."""
        print("[Coordinator] Loading models, vocabulary, and feature extractors...")
        vocab_path = self.models_dir / "vocab.json"
        bigrams_path = self.models_dir / "bigrams.json"
        tfidf_path = self.models_dir / "tfidf_vectorizer.joblib"
        nb_path = self.models_dir / "naive_bayes_model.joblib"
        domain_vocab_path = self.data_dir / "domain_vocab.txt"

        # Load domain vocabulary
        custom_vocab = set()
        if domain_vocab_path.exists():
            with open(domain_vocab_path, "r", encoding="utf-8") as f:
                for line in f:
                    w = line.strip().lower()
                    if w:
                        custom_vocab.add(w)

        # Load vocab & bigrams
        vocab_counts = {}
        if vocab_path.exists():
            with open(vocab_path, "r", encoding="utf-8") as f:
                vocab_counts = json.load(f)

        bigram_counts = {}
        if bigrams_path.exists():
            with open(bigrams_path, "r", encoding="utf-8") as f:
                bigram_counts = json.load(f)

        # Load scikit-learn models
        tfidf_vec = None
        if tfidf_path.exists():
            tfidf_vec = joblib.load(tfidf_path)

        nb_model = None
        if nb_path.exists():
            nb_model = joblib.load(nb_path)

        # Initialize sub-modules with loaded artifacts
        self.spell_checker = SpellChecker(
            vocab_counts=vocab_counts,
            bigram_counts=bigram_counts,
            custom_vocab=custom_vocab
        )

        self.clause_extractor = ClauseExtractor(
            bigram_counts=bigram_counts,
            vocab=vocab_counts,
            tfidf_vectorizer=tfidf_vec,
            linguist=self.linguist
        )

        self.classifier = SupportClassifier(
            model=nb_model,
            tfidf_vectorizer=tfidf_vec,
            confidence_threshold=CONFIDENCE_THRESHOLD,
            department_mapping=DEPARTMENT_MAPPING
        )

        self.is_loaded = True
        print("[Coordinator] All pipeline artifacts loaded successfully!")

    def process_message(self, raw_message: str) -> Dict[str, Any]:
        """
        Executes the full 6-step text processing, classification, routing, and LLM drafting pipeline.
        Returns exhaustive details for every step for visualization and auditing.
        """
        if not self.is_loaded:
            self.load_artifacts()

        start_time = time.time()

        # Step 1: Clean text
        cleaned_initial = self.cleaner.clean_text(raw_message)
        initial_tokens = self.cleaner.tokenize_words(cleaned_initial)

        # Step 2: Spelling Detection & Correction
        spell_result = self.spell_checker.correct_text(cleaned_initial)
        corrected_text = spell_result["corrected_text"]

        # Step 3: Lemmas & POS tagging
        corrected_tokens = self.cleaner.tokenize_words(corrected_text)
        linguistic_analysis = self.linguist.analyze_tokens(corrected_tokens)
        nouns_found = [t["word"] for t in linguistic_analysis if t["is_noun"]]
        verbs_found = [t["word"] for t in linguistic_analysis if t["is_verb"]]
        content_density = self.linguist.get_content_density(linguistic_analysis)

        # Step 4: Critical Clause Extraction (N-gram score + TF-IDF)
        clause_result = self.clause_extractor.extract_critical_clauses(corrected_text)
        critical_query = clause_result["critical_query"]

        # Step 5 & 6: Naive Bayes Classification & Department Routing
        classification_result = self.classifier.predict_and_route(critical_query)

        # Step 7: Draft LLM Reply
        llm_result = self.llm_agent.draft_reply(
            critical_query=critical_query,
            category=classification_result["category"],
            department=classification_result["target_department"],
            is_low_confidence=classification_result["is_low_confidence"]
        )

        total_elapsed_ms = round((time.time() - start_time) * 1000, 2)

        return {
            "metadata": {
                "processing_time_ms": total_elapsed_ms,
                "timestamp": time.time()
            },
            "step_1_clean": {
                "raw_input": raw_message,
                "cleaned_text": cleaned_initial,
                "tokens_count": len(initial_tokens)
            },
            "step_2_spelling": {
                "corrected_text": corrected_text,
                "has_corrections": spell_result["has_corrections"],
                "corrections": spell_result["corrections"],
                "stats": spell_result["stats"]
            },
            "step_3_linguistics": {
                "content_density": round(content_density, 3),
                "nouns": nouns_found,
                "verbs": verbs_found,
                "sample_lemmas": [
                    {"word": t["word"], "lemma": t["lemma"], "pos": t["pos_tag"]}
                    for t in linguistic_analysis[:10]
                ]
            },
            "step_4_clauses": {
                "critical_query": critical_query,
                "full_corrected_backup": clause_result["full_corrected_backup"],
                "reduction": clause_result["reduction"],
                "scored_clauses": clause_result["scored_clauses"]
            },
            "step_5_classification": {
                "predicted_category": classification_result["category"],
                "confidence": classification_result["confidence"],
                "confidence_percentage": classification_result["confidence_percentage"],
                "all_probabilities": classification_result["all_probabilities"]
            },
            "step_6_routing": {
                "target_department": classification_result["target_department"],
                "route_status": classification_result["route_status"],
                "is_low_confidence": classification_result["is_low_confidence"],
                "routing_reason": classification_result["routing_reason"]
            },
            "step_7_llm_draft": {
                "draft_reply": llm_result["draft_reply"],
                "source": llm_result["source"],
                "prompt_used": llm_result["prompt_used"]
            }
        }
