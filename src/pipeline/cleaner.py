"""Step 1: Text Cleaning and Normalization module."""
import re
from typing import List, Tuple
import nltk

try:
    nltk.data.find('tokenizers/punkt')
    from nltk.tokenize import sent_tokenize, word_tokenize
except Exception:
    # Reliable regex fallback if NLTK punkt is unavailable
    def sent_tokenize(text: str) -> List[str]:
        return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]

    def word_tokenize(text: str) -> List[str]:
        return re.findall(r"\b[\w'-]+\b|[^\w\s]", text)


class TextCleaner:
    def __init__(self):
        # Regex patterns
        self.url_pattern = re.compile(r'https?://\S+|www\.\S+')
        self.email_pattern = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
        self.repeated_punct = re.compile(r'([!?.])\1+')
        self.multiple_spaces = re.compile(r'\s+')
        self.emoji_pattern = re.compile(r'[\U00010000-\U0010ffff]', flags=re.UNICODE)

    def clean_text(self, text: str) -> str:
        """Cleans and normalizes raw customer message."""
        if not text:
            return ""

        # Remove emojis or convert
        cleaned = self.emoji_pattern.sub(' ', text)

        # Replace URLs with placeholder or clean
        cleaned = self.url_pattern.sub(' ', cleaned)

        # Collapse repeated punctuation: '??!!' -> '?'
        cleaned = self.repeated_punct.sub(r'\1', cleaned)

        # Normalize quotes and special characters
        cleaned = cleaned.replace("’", "'").replace("“", '"').replace("”", '"')

        # Collapse excess whitespace
        cleaned = self.multiple_spaces.sub(' ', cleaned).strip()

        return cleaned

    def tokenize_sentences(self, text: str) -> List[str]:
        """Splits text into sentences."""
        cleaned = self.clean_text(text)
        if not cleaned:
            return []
        try:
            return sent_tokenize(cleaned)
        except Exception:
            return [s.strip() for s in re.split(r'(?<=[.!?])\s+', cleaned) if s.strip()]

    def tokenize_words(self, text: str) -> List[str]:
        """Tokenizes text into words and punctuation tokens."""
        if not text:
            return []
        try:
            return word_tokenize(text)
        except Exception:
            return re.findall(r"\b[\w'-]+\b|[^\w\s]", text)
