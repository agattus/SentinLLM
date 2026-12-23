import sys
import types
import unittest
from unittest.mock import MagicMock, patch


def _make_fake_ent(text, start_char, label):
    return types.SimpleNamespace(
        text=text,
        start_char=start_char,
        end_char=start_char + len(text),
        label_=label,
    )


if "spacy" not in sys.modules:
    fake_spacy = types.ModuleType("spacy")
    fake_spacy.load = MagicMock()
    sys.modules["spacy"] = fake_spacy

from sentinllm import Sentinel  # noqa: E402
from sentinllm.guard import spacy as guard_spacy  # noqa: E402


class TestSentinel(unittest.TestCase):
    def setUp(self):
        load_patcher = patch.object(guard_spacy, "load")
        self.mock_load = load_patcher.start()
        self.addCleanup(load_patcher.stop)

    def _make_guard_with_ents(self, entities_by_text, entities=None, custom_patterns=None, validate_luhn=False):
        fake_nlp = MagicMock(
            side_effect=lambda text: types.SimpleNamespace(ents=entities_by_text.get(text, []))
        )
        self.mock_load.return_value = fake_nlp
        return Sentinel(entities=entities, custom_patterns=custom_patterns, validate_luhn=validate_luhn), fake_nlp

    def test_empty_entities_enables_regex_only_mode(self):
        guard = Sentinel(entities=[])
        self.assertEqual(guard.target_entities, [])
        self.assertIsNone(guard.nlp)
        self.mock_load.assert_not_called()

        safe, entity_map = guard.sanitize("Email me at a@example.com")
        self.assertEqual(safe, "Email me at [EMAIL_1]")
        self.assertEqual(entity_map, {"[EMAIL_1]": "a@example.com"})

    def test_duplicate_regex_pii_reuses_token_and_redacts_all(self):
        guard = Sentinel(entities=[])
        text = "Send to alice@example.com and cc alice@example.com, SSN 123-45-6789 / 123-45-6789."
        safe, entity_map = guard.sanitize(text)

        self.assertNotIn("alice@example.com", safe)
        self.assertNotIn("123-45-6789", safe)
        self.assertEqual(
            safe,
            "Send to [EMAIL_1] and cc [EMAIL_1], SSN [SSN_2] / [SSN_2].",
        )
        self.assertEqual(guard.restore(safe, entity_map), text)

    def test_email_regex_rejects_pipe_in_tld(self):
        guard = Sentinel(entities=[])
        text = "Not an email: user@example.c|m"
        safe, entity_map = guard.sanitize(text)
        self.assertEqual(safe, text)
        self.assertEqual(entity_map, {})

    def test_phone_formats_supported(self):
        guard = Sentinel(entities=[])
        phones = [
            "123-456-7890",
            "123.456.7890",
            "1234567890",
            "(123) 456-7890",
            "+1 123 456 7890",
            "+1-800-555-0199",
            "1-800-555-0199",
        ]
        for phone in phones:
            with self.subTest(phone=phone):
                text = f"Call me at {phone} today."
                safe, entity_map = guard.sanitize(text)
                self.assertEqual(safe, "Call me at [PHONE_1] today.")
                self.assertEqual(guard.restore(safe, entity_map), text)

    def test_credit_card_default_and_luhn_validation(self):
        # Non-Luhn demo card is still redacted by default
        default_guard = Sentinel(entities=[])
        safe, entity_map = default_guard.sanitize("Card: 1234-5678-9012-3456")
        self.assertEqual(safe, "Card: [CREDIT_CARD_1]")
        self.assertEqual(entity_map, {"[CREDIT_CARD_1]": "1234-5678-9012-3456"})

        # With validate_luhn=True, non-Luhn number is skipped, valid Luhn card is redacted
        luhn_guard = Sentinel(entities=[], validate_luhn=True)
        text = "Fake 1234-5678-9012-3456 vs real 4111-1111-1111-1111"
        safe, entity_map = luhn_guard.sanitize(text)
        self.assertEqual(safe, "Fake 1234-5678-9012-3456 vs real [CREDIT_CARD_1]")
        self.assertEqual(entity_map, {"[CREDIT_CARD_1]": "4111-1111-1111-1111"})

    def test_custom_pattern_with_capturing_group(self):
        guard = Sentinel(entities=[], custom_patterns={"EMP_ID": r"\b(EMP-\d{4})\b"})
        text = "Employee EMP-1234 and EMP-5678"
        safe, entity_map = guard.sanitize(text)
        self.assertEqual(safe, "Employee [EMP_ID_1] and [EMP_ID_2]")
        self.assertEqual(guard.restore(safe, entity_map), text)

    def test_custom_pattern_zero_length_match_skipped(self):
        guard = Sentinel(entities=[], custom_patterns={"EMPTY": r"z*"})
        safe, entity_map = guard.sanitize("hello")
        self.assertEqual(safe, "hello")
        self.assertEqual(entity_map, {})

    def test_ner_uses_exact_span_slicing_not_first_substring(self):
        text = "Al is friends with Al Gore and Al."
        # Only tag the last "Al" as PERSON to prove exact span slicing is used
        ents = [_make_fake_ent("Al", text.rindex("Al"), "PERSON")]
        guard, fake_nlp = self._make_guard_with_ents({text: ents}, entities=["PERSON"])

        safe, entity_map = guard.sanitize(text)
        fake_nlp.assert_called_once_with(text)
        self.assertEqual(safe, "Al is friends with Al Gore and [PERSON_1].")
        self.assertEqual(entity_map, {"[PERSON_1]": "Al"})
        self.assertEqual(guard.restore(safe, entity_map), text)

    def test_ner_entity_containing_brackets_is_not_skipped(self):
        text = "Invoice from Acme [Holdings] for Arun."
        ents = [
            _make_fake_ent("Acme [Holdings]", text.index("Acme [Holdings]"), "ORG"),
            _make_fake_ent("Arun", text.index("Arun"), "PERSON"),
        ]
        guard, _ = self._make_guard_with_ents({text: ents}, entities=["ORG", "PERSON"])

        safe, entity_map = guard.sanitize(text)
        self.assertEqual(safe, "Invoice from [ORG_1] for [PERSON_2].")
        self.assertEqual(guard.restore(safe, entity_map), text)

    def test_regex_takes_priority_over_overlapping_ner_entity(self):
        text = "Contact xyz@company.com about the outage."
        # Simulate spaCy falsely tagging the email or its domain as PERSON/ORG
        ents = [_make_fake_ent("xyz@company.com", text.index("xyz@company.com"), "PERSON")]
        guard, _ = self._make_guard_with_ents({text: ents}, entities=["PERSON", "ORG"])

        safe, entity_map = guard.sanitize(text)
        self.assertEqual(safe, "Contact [EMAIL_1] about the outage.")
        self.assertEqual(entity_map, {"[EMAIL_1]": "xyz@company.com"})

    def test_duplicate_ner_entities_reuse_token(self):
        text = "Google hired Arun Kumar after Google acquired his startup."
        ents = [
            _make_fake_ent("Google", 0, "ORG"),
            _make_fake_ent("Arun Kumar", text.index("Arun Kumar"), "PERSON"),
            _make_fake_ent("Google", text.rindex("Google"), "ORG"),
        ]
        guard, _ = self._make_guard_with_ents({text: ents}, entities=["PERSON", "ORG"])

        safe, entity_map = guard.sanitize(text)
        self.assertEqual(safe, "[ORG_1] hired [PERSON_2] after [ORG_1] acquired his startup.")
        self.assertEqual(guard.restore(safe, entity_map), text)

    def test_restore_is_single_pass(self):
        guard = Sentinel(entities=[])
        entity_map = {
            "[PERSON_1]": "User [EMAIL_2]",
            "[EMAIL_2]": "real@example.com",
        }
        restored = guard.restore("Hello [PERSON_1], sent to [EMAIL_2]", entity_map)
        self.assertEqual(restored, "Hello User [EMAIL_2], sent to real@example.com")

    def test_restore_empty_map_returns_original(self):
        guard = Sentinel(entities=[])
        self.assertEqual(guard.restore("unchanged text", {}), "unchanged text")

    def test_missing_spacy_model_raises_helpful_import_error(self):
        self.mock_load.side_effect = OSError("Model not found")
        with self.assertRaisesRegex(ImportError, "en_core_web_sm"):
            Sentinel(entities=["PERSON"])

    def test_missing_spacy_package_raises_helpful_import_error(self):
        with patch("sentinllm.guard.spacy", None):
            with self.assertRaisesRegex(ImportError, r"sentinllm\[nlp\]"):
                Sentinel(entities=["PERSON"])
            # Regex-only mode still works without spaCy
            guard = Sentinel(entities=[])
            safe, entity_map = guard.sanitize("Email: test@example.com")
            self.assertEqual(safe, "Email: [EMAIL_1]")
            self.assertEqual(entity_map, {"[EMAIL_1]": "test@example.com"})


if __name__ == "__main__":
    unittest.main()
