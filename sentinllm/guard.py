import re

try:
    import spacy
except ImportError:
    spacy = None


class Sentinel:
    def __init__(self, entities=None, custom_patterns=None, validate_luhn=False):
        """
        Initialize the Sentinel guard.
        :param entities: List of NLP entity types to redact (e.g., ['PERSON', 'ORG', 'GPE']).
                         Pass an empty list [] for regex-only mode.
        :param custom_patterns: Dict of regex patterns for strict matching (e.g., {'SSN': r'...'})
        :param validate_luhn: If True, only redact CREDIT_CARD matches that pass the Luhn check.
        """
        # Default NLP entities to look for (preserve explicit empty list for regex-only mode)
        self.target_entities = list(entities) if entities is not None else ["PERSON", "ORG", "GPE"]
        self.validate_luhn = validate_luhn

        # 1. Load the AI Brain (Lightweight English model) only when NLP entities are enabled
        # We handle missing package/model errors gracefully with install instructions
        if self.target_entities:
            if spacy is None:
                raise ImportError(
                    "spaCy is required for NLP entity detection. "
                    "Install it with: pip install 'sentinllm[nlp]' && python -m spacy download en_core_web_sm"
                )
            try:
                self.nlp = spacy.load("en_core_web_sm")
            except OSError:
                raise ImportError("Please download the model: python -m spacy download en_core_web_sm")
        else:
            self.nlp = None

        # 2. Define Regex Patterns (Strict rules, ordered most-specific first)
        # We merge default sensitive patterns with any custom ones the user provides
        self.patterns = {
            "EMAIL": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b',
            "CREDIT_CARD": r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
            "SSN": r'\b\d{3}-\d{2}-\d{4}\b',
            "PHONE": r'(?<!\w)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}\b',
        }
        if custom_patterns:
            self.patterns.update(custom_patterns)

    @staticmethod
    def _is_valid_luhn(value):
        """Return True if the digits in value pass the Luhn checksum."""
        digits = [int(ch) for ch in value if ch.isdigit()]
        if not digits:
            return False
        total = 0
        for idx, digit in enumerate(reversed(digits)):
            if idx % 2 == 1:
                digit *= 2
                if digit > 9:
                    digit -= 9
            total += digit
        return total % 10 == 0

    @staticmethod
    def _overlaps(start, end, accepted_spans):
        """Return True if [start, end) overlaps any existing accepted span."""
        for existing_start, existing_end, _, _ in accepted_spans:
            if start < existing_end and existing_start < end:
                return True
        return False

    def sanitize(self, text):
        """
        Redacts sensitive data using both AI (NER) and Regex.
        """
        accepted_spans = []

        # --- PHASE 1: REGEX (High Precision) ---
        # Run regex on the original text first so exact spans take priority over NER
        for label, pattern in self.patterns.items():
            for match in re.finditer(pattern, text):
                start, end = match.span()
                matched_text = match.group(0)
                if start == end:
                    continue
                if label == "CREDIT_CARD" and self.validate_luhn and not self._is_valid_luhn(matched_text):
                    continue
                if self._overlaps(start, end, accepted_spans):
                    continue
                accepted_spans.append((start, end, label, matched_text))

        # --- PHASE 2: NLP / AI (Contextual) ---
        # Run spaCy on the original text so NER sees unmodified context and exact offsets
        if self.target_entities and self.nlp is not None:
            doc = self.nlp(text)
            for ent in doc.ents:
                if ent.label_ not in self.target_entities:
                    continue
                if ent.start_char == ent.end_char:
                    continue
                if self._overlaps(ent.start_char, ent.end_char, accepted_spans):
                    continue
                accepted_spans.append((ent.start_char, ent.end_char, ent.label_, ent.text))

        # Assign tokens left-to-right, reusing tokens for duplicate sensitive values
        accepted_spans.sort(key=lambda item: item[0])
        entity_map = {}
        value_to_token = {}
        replacements = []
        counter = 1

        for start, end, label, matched_text in accepted_spans:
            token = value_to_token.get(matched_text)
            if token is None:
                token = f"[{label}_{counter}]"
                value_to_token[matched_text] = token
                entity_map[token] = matched_text
                counter += 1
            replacements.append((start, end, token))

        # Apply replacements from right to left using exact index slicing
        safe_text = text
        for start, end, token in reversed(replacements):
            safe_text = safe_text[:start] + token + safe_text[end:]

        return safe_text, entity_map

    def restore(self, text, entity_map):
        """
        Rehydrates the text by swapping tokens back to original data in a single pass.
        """
        if not entity_map:
            return text
        pattern = re.compile(
            "|".join(re.escape(token) for token in sorted(entity_map, key=len, reverse=True))
        )
        return pattern.sub(lambda match: entity_map[match.group(0)], text)