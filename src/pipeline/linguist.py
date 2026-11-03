"""Step 3: Lemmatization and POS Tagging module with robust serverless fallbacks."""
import os
import re
from typing import List, Dict, Tuple
from pathlib import Path

# Safe NLTK import and setup for serverless environments (e.g. Vercel read-only filesystem)
import nltk

# Ensure /tmp/nltk_data is included if in a serverless environment
tmp_nltk = Path("/tmp/nltk_data")
if tmp_nltk.exists() or os.name != 'nt':
    try:
        tmp_nltk.mkdir(parents=True, exist_ok=True)
        if str(tmp_nltk) not in nltk.data.path:
            nltk.data.path.append(str(tmp_nltk))
    except Exception:
        pass

# Attempt to import WordNet and POS tagger
HAS_NLTK_DATA = False
try:
    from nltk.corpus import wordnet
    from nltk.stem import WordNetLemmatizer
    lemmatizer_instance = WordNetLemmatizer()
    # Test lemmatizer
    lemmatizer_instance.lemmatize("testing", pos=wordnet.VERB)
    HAS_NLTK_DATA = True
except Exception:
    HAS_NLTK_DATA = False


class TextLinguist:
    def __init__(self):
        self.has_nltk = HAS_NLTK_DATA
        if self.has_nltk:
            try:
                from nltk.stem import WordNetLemmatizer
                self.lemmatizer = WordNetLemmatizer()
            except Exception:
                self.has_nltk = False
                self.lemmatizer = None
        else:
            self.lemmatizer = None

        self.fillers = {
            "so", "honestly", "actually", "basically", "literally",
            "just", "well", "like", "hey", "hello", "hi", "anyway",
            "please", "kindly", "thanks", "thank", "you", "appreciate",
            "regards", "dear", "sir", "madam", "hope"
        }

        # Fallback noun / verb patterns when NLTK data is not available on serverless cold starts
        self.verb_endings = ("ing", "ed", "ize", "ise", "ate", "ify")
        self.noun_endings = ("tion", "sion", "ment", "ness", "ity", "ance", "ence", "ship", "er", "or")

    def _get_wordnet_pos(self, treebank_tag: str):
        """Maps Treebank POS tag to WordNet POS."""
        try:
            from nltk.corpus import wordnet
            if treebank_tag.startswith('J'):
                return wordnet.ADJ
            elif treebank_tag.startswith('V'):
                return wordnet.VERB
            elif treebank_tag.startswith('N'):
                return wordnet.NOUN
            elif treebank_tag.startswith('R'):
                return wordnet.ADV
            return wordnet.NOUN
        except Exception:
            return 'n'

    def _rule_based_pos_and_lemma(self, word: str) -> Tuple[str, str, bool, bool]:
        """Fast, robust fallback for serverless cold-starts without downloaded NLTK corpus."""
        w = word.lower()
        is_filler = w in self.fillers
        lemma = w
        pos_tag = "NN"
        is_noun = False
        is_verb = False

        if w.endswith("ing") and len(w) > 4:
            lemma = w[:-3]
            pos_tag = "VBG"
            is_verb = True
        elif w.endswith("ed") and len(w) > 3:
            lemma = w[:-2] if not w.endswith("eed") else w[:-1]
            pos_tag = "VBD"
            is_verb = True
        elif w.endswith("s") and len(w) > 3 and not w.endswith("ss"):
            lemma = w[:-1]
            pos_tag = "NNS"
            is_noun = True
        elif any(w.endswith(ne) for ne in self.noun_endings):
            pos_tag = "NN"
            is_noun = True
        elif any(w.endswith(ve) for ve in self.verb_endings):
            pos_tag = "VB"
            is_verb = True
        else:
            # Default content heuristic
            if len(w) > 3 and not is_filler:
                is_noun = True
                pos_tag = "NN"

        return lemma, pos_tag, is_noun, is_verb

    def analyze_tokens(self, tokens: List[str]) -> List[Dict]:
        """
        Takes word tokens and performs POS tagging and POS-guided lemmatization.
        Returns detailed list of analyzed tokens.
        """
        if not tokens:
            return []

        analyzed = []

        if self.has_nltk:
            try:
                pos_tags = nltk.pos_tag(tokens)
                for word, tag in pos_tags:
                    wn_pos = self._get_wordnet_pos(tag)
                    lemma = self.lemmatizer.lemmatize(word.lower(), pos=wn_pos)
                    is_noun = tag.startswith('N')
                    is_verb = tag.startswith('V')
                    is_filler = word.lower() in self.fillers

                    analyzed.append({
                        "word": word,
                        "lemma": lemma,
                        "pos_tag": tag,
                        "wn_pos": str(wn_pos),
                        "is_noun": is_noun,
                        "is_verb": is_verb,
                        "is_content_word": is_noun or is_verb,
                        "is_filler": is_filler
                    })
                return analyzed
            except Exception:
                # Fallback to rule-based below
                pass

        # Rule-based fallback
        for word in tokens:
            lemma, tag, is_noun, is_verb = self._rule_based_pos_and_lemma(word)
            analyzed.append({
                "word": word,
                "lemma": lemma,
                "pos_tag": tag,
                "wn_pos": "n" if is_noun else ("v" if is_verb else "a"),
                "is_noun": is_noun,
                "is_verb": is_verb,
                "is_content_word": is_noun or is_verb,
                "is_filler": word.lower() in self.fillers
            })

        return analyzed

    def get_content_density(self, analyzed_tokens: List[Dict]) -> float:
        """Calculates proportion of nouns and verbs in tokens."""
        if not analyzed_tokens:
            return 0.0
        words_only = [t for t in analyzed_tokens if t["word"].isalnum()]
        if not words_only:
            return 0.0
        content_count = sum(1 for t in words_only if t["is_content_word"] and not t["is_filler"])
        return content_count / len(words_only)
