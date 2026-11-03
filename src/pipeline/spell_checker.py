"""Step 2: Spelling Detection and Correction module."""
import re
import math
from typing import Dict, List, Set, Tuple, Optional
from collections import Counter, defaultdict


class SpellChecker:
    def __init__(
        self,
        vocab_counts: Optional[Dict[str, int]] = None,
        bigram_counts: Optional[Dict[str, Dict[str, int]]] = None,
        custom_vocab: Optional[Set[str]] = None
    ):
        self.word_counts: Counter = Counter(vocab_counts or {})
        self.bigram_counts: Dict[str, Dict[str, int]] = bigram_counts or defaultdict(dict)
        self.vocab: Set[str] = set(self.word_counts.keys())
        if custom_vocab:
            for w in custom_vocab:
                clean_w = w.strip().lower()
                if clean_w:
                    self.vocab.add(clean_w)
                    if clean_w not in self.word_counts:
                        self.word_counts[clean_w] = 10

        self.total_words = sum(self.word_counts.values()) or 1
        self.letters = 'abcdefghijklmnopqrstuvwxyz'

        # Patterns for whitelisting
        self.code_pattern = re.compile(r'^[A-Z0-9_\-]+$')
        self.number_pattern = re.compile(r'^\$?\d+[\.,]?\d*\%?$')

        # Global statistics tracking
        self.misspellings_table: Counter = Counter()
        self.corrections_table: Counter = Counter()
        self.tag_counts: Counter = Counter({"correct": 0, "corrected": 0, "unresolved": 0})

    def is_whitelisted(self, word: str) -> bool:
        """Whitelists codes, numbers, order ids, acronyms, and single letters."""
        if not word or len(word) <= 1:
            return True
        if self.number_pattern.match(word):
            return True
        if self.code_pattern.match(word) and any(c.isupper() or c.isdigit() for c in word):
            return True
        # Common support acronyms
        acronyms = {"otp", "2fa", "sso", "api", "vat", "csv", "pdf", "mac", "ios", "vpn", "sms", "url", "id", "pc"}
        if word.lower() in acronyms:
            return True
        return False

    def edits1(self, word: str) -> Set[str]:
        """All edits that are one edit away from word."""
        splits = [(word[:i], word[i:]) for i in range(len(word) + 1)]
        deletes = [L + R[1:] for L, R in splits if R]
        transposes = [L + R[1] + R[0] + R[2:] for L, R in splits if len(R) > 1]
        replaces = [L + c + R[1:] for L, R in splits if R for c in self.letters]
        inserts = [L + c + R for L, R in splits for c in self.letters]
        return set(deletes + transposes + replaces + inserts)

    def edits2(self, word: str) -> Set[str]:
        """All known edits that are two edits away from word."""
        candidates = set()
        for e1 in self.edits1(word):
            # Only expand to candidates that might exist in vocab
            for e2 in self.edits1(e1):
                if e2 in self.vocab:
                    candidates.add(e2)
        return candidates

    def known(self, words: Set[str]) -> Set[str]:
        """The subset of `words` that appear in the vocabulary."""
        return set(w for w in words if w in self.vocab)

    def bigram_probability(self, prev_word: Optional[str], candidate: str) -> float:
        """Laplace-smoothed bigram probability P(candidate | prev_word)."""
        if not prev_word:
            return 1.0 / len(self.vocab) if self.vocab else 1e-6

        prev_word = prev_word.lower()
        transitions = self.bigram_counts.get(prev_word, {})
        bigram_count = transitions.get(candidate, 0)
        total_prev = sum(transitions.values())
        vocab_size = len(self.vocab) or 1000

        # Laplace smoothing
        return (bigram_count + 1.0) / (total_prev + vocab_size)

    def unigram_probability(self, word: str) -> float:
        """Unigram probability of a word."""
        return (self.word_counts.get(word, 0) + 1.0) / (self.total_words + len(self.vocab))

    def correct_word(self, word: str, prev_word: Optional[str] = None) -> Tuple[str, str, int]:
        """
        Corrects a single word.
        Returns: (corrected_word, status, edit_distance)
        status in ["correct", "corrected", "unresolved"]
        """
        raw_token = word
        clean_word = word.lower().strip(".,!?:;\"'()[]{}")

        if not clean_word:
            return raw_token, "correct", 0

        # Check whitelist
        if self.is_whitelisted(clean_word):
            self.tag_counts["correct"] += 1
            return raw_token, "correct", 0

        # Check if already in vocabulary
        if clean_word in self.vocab:
            self.tag_counts["correct"] += 1
            return raw_token, "correct", 0

        # Generate candidates: distance 1 first, then distance 2
        candidates_d1 = self.known(self.edits1(clean_word))
        candidates_d2 = self.edits2(clean_word) if not candidates_d1 else set()

        all_candidates = candidates_d1 or candidates_d2
        edit_dist = 1 if candidates_d1 else (2 if candidates_d2 else 0)

        if not all_candidates:
            self.tag_counts["unresolved"] += 1
            self.misspellings_table[clean_word] += 1
            return raw_token, "unresolved", 0

        # Score candidates using unigram + bigram context
        best_candidate = clean_word
        best_score = -float('inf')

        for cand in all_candidates:
            p_uni = self.unigram_probability(cand)
            p_bi = self.bigram_probability(prev_word, cand)
            # Combine log probabilities with edit distance penalty
            dist_penalty = 1.2 if cand in candidates_d2 else 0.0
            score = math.log(p_uni) + 1.8 * math.log(p_bi) - dist_penalty

            if score > best_score:
                best_score = score
                best_candidate = cand

        if best_candidate != clean_word:
            self.tag_counts["corrected"] += 1
            self.misspellings_table[clean_word] += 1
            self.corrections_table[f"{clean_word} -> {best_candidate}"] += 1
            # Preserve capitalization if original was capitalized
            if raw_token.istitle():
                best_candidate = best_candidate.capitalize()
            return best_candidate, "corrected", edit_dist

        self.tag_counts["unresolved"] += 1
        return raw_token, "unresolved", 0

    def correct_text(self, text: str) -> Dict:
        """
        Process a full text string and corrects spelling errors.
        Returns detailed record of corrections.
        """
        tokens = re.findall(r"\b[\w'-]+\b|[^\w\s]", text)
        corrected_tokens = []
        corrections_details = []
        prev_word = None

        for token in tokens:
            if re.match(r"^[\w'-]+$", token):
                corrected, status, edit_dist = self.correct_word(token, prev_word=prev_word)
                corrected_tokens.append(corrected)
                if status == "corrected":
                    corrections_details.append({
                        "original": token,
                        "corrected": corrected,
                        "status": status,
                        "edit_distance": edit_dist
                    })
                elif status == "unresolved":
                    corrections_details.append({
                        "original": token,
                        "corrected": token,
                        "status": status,
                        "edit_distance": 0
                    })
                prev_word = corrected
            else:
                # Punctuation / symbol
                corrected_tokens.append(token)

        # Reconstruct text with natural spacing
        corrected_text = " ".join(corrected_tokens)
        corrected_text = re.sub(r'\s+([,.:;?!])', r'\1', corrected_text)
        corrected_text = re.sub(r'\s+([\'\"])', r'\1', corrected_text)

        return {
            "original_text": text,
            "corrected_text": corrected_text,
            "corrections": corrections_details,
            "has_corrections": len(corrections_details) > 0,
            "stats": {
                "total_tokens": len(tokens),
                "corrected_count": len([c for c in corrections_details if c["status"] == "corrected"]),
                "unresolved_count": len([c for c in corrections_details if c["status"] == "unresolved"])
            }
        }
