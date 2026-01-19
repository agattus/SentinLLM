import re
import spacy

class Sentinel:
    def __init__(self, entities=None, custom_patterns=None):
        """
        Initialize the Sentinel guard.
        :param entities: List of NLP entity types to redact (e.g., ['PERSON', 'ORG', 'GPE'])
        :param custom_patterns: Dict of regex patterns for strict matching (e.g., {'SSN': r'...'})
        """
        # 1. Load the AI Brain (Lightweight English model)
        # We handle the import error gracefully for users who forgot to download the model
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            raise ImportError("Please download the model: python -m spacy download en_core_web_sm")

        # Default NLP entities to look for
        self.target_entities = entities if entities else ["PERSON", "ORG", "GPE"]
        
        # 2. Define Regex Patterns (Strict rules)
        # We merge default sensitive patterns with any custom ones the user provides
        self.patterns = {
            "EMAIL": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "PHONE": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            "SSN": r'\b\d{3}-\d{2}-\d{4}\b',
            "CREDIT_CARD": r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b'
        }
        if custom_patterns:
            self.patterns.update(custom_patterns)

    def sanitize(self, text):
        """
        Redacts sensitive data using both AI (NER) and Regex.
        """
        entity_map = {}
        safe_text = text
        counter = 1

        # --- PHASE 1: REGEX (High Precision) ---
        # We run regex first because it's strict (e.g., capture Email before AI thinks it's a Person)
        for label, pattern in self.patterns.items():
            matches = re.findall(pattern, safe_text)
            for match in matches:
                if match in entity_map.values(): continue # Skip if already captured
                
                token = f"[{label}_{counter}]"
                entity_map[token] = match
                safe_text = safe_text.replace(match, token, 1)
                counter += 1

        # --- PHASE 2: NLP / AI (Contextual) ---
        # Now we let the AI read the text to find Names, Companies, etc.
        doc = self.nlp(safe_text)
        
        # We iterate in reverse to avoid messing up indices when replacing
        for ent in reversed(doc.ents):
            if ent.label_ in self.target_entities:
                # Skip if we already redacted this part via regex (overlap check)
                if "[" in ent.text and "]" in ent.text:
                    continue

                token = f"[{ent.label_}_{counter}]"
                
                # Check if this exact string was already mapped to save tokens
                # (Optional optimization, but for now we create unique tokens for safety)
                entity_map[token] = ent.text
                
                # Replace the text. Note: String replace is risky if names are duplicates, 
                # but valid for MVP. (Prod version would use index slicing).
                safe_text = safe_text.replace(ent.text, token, 1)
                counter += 1

        return safe_text, entity_map

    def restore(self, text, entity_map):
        """
        Rehydrates the text by swapping tokens back to original data.
        """
        restored_text = text
        for token, original_value in entity_map.items():
            restored_text = restored_text.replace(token, original_value)
        
        return restored_text