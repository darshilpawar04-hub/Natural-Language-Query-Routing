"""Step 4: N-gram Scoring, TF-IDF Keyword Weighting, and Critical Clause Extraction."""
import re
import math
from typing import List, Dict, Tuple, Optional, Any


class ClauseExtractor:
    def __init__(
        self,
        bigram_counts: Optional[Dict[str, Dict[str, int]]] = None,
        vocab: Optional[Dict[str, int]] = None,
        tfidf_vectorizer: Any = None,
        linguist: Any = None
    ):
        self.bigram_counts = bigram_counts or {}
        self.vocab = vocab or {}
        self.vocab_size = len(self.vocab) or 1000
        self.tfidf_vectorizer = tfidf_vectorizer
        self.linguist = linguist

        # Conjunctions, transitions, and punctuation for clause splitting
        self.split_regex = re.compile(
            r'(?<=[.!?])\s+|[;]\s*|\s+(?:but|however|although|nevertheless|yet|whereas|when|and\s+then|after\s+that)\s+',
            re.IGNORECASE
        )

        # Filler / preamble / small-talk patterns to filter out
        self.smalltalk_patterns = [
            re.compile(r'^(hello|hi|hey|good\s+(morning|afternoon|evening|day))', re.IGNORECASE),
            re.compile(r'^(thanks|thank\s+you|regards|sincerely|best\s+wishes)', re.IGNORECASE),
            re.compile(r'^(hope\s+you\s+are\s+doing\s+well|how\s+are\s+you)', re.IGNORECASE),
            re.compile(r'^(so\s+(honestly|basically)?|honestly|basically|just\s+to\s+let\s+you\s+know|look\s*,?)', re.IGNORECASE),
            re.compile(r'(sitting\s+at\s+home|drinking\s+.*coffee|having\s+breakfast|woke\s+up)', re.IGNORECASE)
        ]

    def split_into_clauses(self, text: str) -> List[Dict]:
        """Splits a message into candidate clauses with original positions."""
        raw_clauses = self.split_regex.split(text)
        clauses = []
        index = 0
        for rc in raw_clauses:
            cleaned = rc.strip(" ,.;:-")
            words = cleaned.split()
            # Retain clauses with at least 3 words
            if len(words) >= 3:
                clauses.append({
                    "clause_index": index,
                    "text": cleaned,
                    "word_count": len(words)
                })
                index += 1

        if not clauses and text.strip():
            clauses.append({
                "clause_index": 0,
                "text": text.strip(),
                "word_count": len(text.strip().split())
            })
        return clauses

    def score_ngram_typicality(self, words: List[str]) -> float:
        """
        Calculates Laplace-smoothed log probability of bigrams in clause.
        Higher score = more typical of support domain language.
        """
        if len(words) < 2:
            return 0.5

        log_prob_sum = 0.0
        for i in range(1, len(words)):
            w_prev = words[i - 1].lower()
            w_curr = words[i].lower()
            transitions = self.bigram_counts.get(w_prev, {})
            bigram_c = transitions.get(w_curr, 0)
            total_prev = sum(transitions.values())
            prob = (bigram_c + 1.0) / (total_prev + self.vocab_size)
            log_prob_sum += math.log(prob)

        avg_log_prob = log_prob_sum / (len(words) - 1)
        normalized = max(0.0, min(1.0, (avg_log_prob + 9.0) / 7.0))
        return normalized

    def score_tfidf_keywords(self, clause_text: str) -> float:
        """Calculates average TF-IDF weight of words in the clause."""
        if not self.tfidf_vectorizer or not hasattr(self.tfidf_vectorizer, "vocabulary_"):
            return 0.5

        try:
            vec = self.tfidf_vectorizer.transform([clause_text])
            val = vec.sum()
            words = clause_text.split()
            if words:
                return float(val / math.sqrt(len(words)))
            return 0.0
        except Exception:
            return 0.5

    def score_content_share(self, words: List[str]) -> float:
        """Returns the share of nouns and verbs in the clause."""
        if not self.linguist:
            return 0.5
        tokens_info = self.linguist.analyze_tokens(words)
        return self.linguist.get_content_density(tokens_info)

    def is_smalltalk(self, clause_text: str) -> bool:
        """Detects greeting, filler, or rambling preamble."""
        for pattern in self.smalltalk_patterns:
            if pattern.search(clause_text.strip()):
                return True
        return False

    def extract_critical_clauses(
        self,
        text: str,
        max_clauses: int = 2,
        return_backup: bool = True
    ) -> Dict:
        """
        Evaluates each clause and extracts the most informative clauses.
        Preserves original sequence order of selected clauses.
        """
        clauses = self.split_into_clauses(text)
        if len(clauses) <= 1:
            full_text = clauses[0]["text"] if clauses else text
            return {
                "critical_query": full_text,
                "full_corrected_backup": text,
                "selected_clauses": [full_text] if full_text else [],
                "reduction": {
                    "original_chars": len(text),
                    "critical_chars": len(full_text),
                    "char_reduction_percent": 0.0,
                    "original_words": len(text.split()),
                    "critical_words": len(full_text.split()),
                    "word_reduction_percent": 0.0
                },
                "scored_clauses": []
            }

        scored_clauses = []
        for c in clauses:
            clause_text = c["text"]
            words = clause_text.split()
            ngram_score = self.score_ngram_typicality(words)
            tfidf_score = self.score_tfidf_keywords(clause_text)
            content_share = self.score_content_share(words)
            is_st = self.is_smalltalk(clause_text)

            # Combined score: N-gram + TF-IDF keywords + Noun/Verb share
            penalty = 0.8 if is_st else 0.0
            combined_score = (0.30 * ngram_score) + (0.50 * tfidf_score) + (0.20 * content_share) - penalty

            scored_clauses.append({
                "clause_index": c["clause_index"],
                "text": clause_text,
                "ngram_score": round(ngram_score, 3),
                "tfidf_score": round(tfidf_score, 3),
                "content_share": round(content_share, 3),
                "is_smalltalk": is_st,
                "combined_score": round(combined_score, 3)
            })

        # Rank clauses by combined score descending
        ranked = sorted(scored_clauses, key=lambda x: x["combined_score"], reverse=True)
        # Filter out negative or small-talk clauses if better clauses exist
        good_clauses = [c for c in ranked if not c["is_smalltalk"] and c["combined_score"] > 0]
        if not good_clauses:
            good_clauses = ranked[:1]

        top_k = good_clauses[:max_clauses]

        # Re-sort top_k by original clause_index to preserve natural discourse order
        top_k_ordered = sorted(top_k, key=lambda x: x["clause_index"])

        selected_texts = [c["text"] for c in top_k_ordered]
        critical_query = ". ".join(selected_texts).strip()
        if not critical_query.endswith(('.', '!', '?')):
            critical_query += "."

        orig_chars = len(text)
        crit_chars = len(critical_query)
        char_red = round(((orig_chars - crit_chars) / max(1, orig_chars)) * 100, 1)

        orig_words = len(text.split())
        crit_words = len(critical_query.split())
        word_red = round(((orig_words - crit_words) / max(1, orig_words)) * 100, 1)

        return {
            "critical_query": critical_query,
            "full_corrected_backup": text if return_backup else None,
            "selected_clauses": selected_texts,
            "reduction": {
                "original_chars": orig_chars,
                "critical_chars": crit_chars,
                "char_reduction_percent": max(0.0, char_red),
                "original_words": orig_words,
                "critical_words": crit_words,
                "word_reduction_percent": max(0.0, word_red)
            },
            "scored_clauses": scored_clauses
        }
