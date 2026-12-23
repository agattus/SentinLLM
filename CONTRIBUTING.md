# Contributing to SentinLLM

Thanks for your interest in contributing to **SentinLLM**! Whether you are fixing a bug, adding a new PII pattern, improving NER handling, or updating documentation, contributions are welcome.

## Local Setup

1. Fork and clone the repository:
   ```bash
   git clone https://github.com/<your-username>/SentinLLM.git
   cd SentinLLM
   ```

2. Create a virtual environment and install the package in editable mode:
   ```bash
   python -m venv .venv
   source .venv/bin/activate

   # Regex-only (zero runtime dependencies)
   pip install -e .

   # With optional spaCy NLP support
   pip install -e ".[nlp]"
   python -m spacy download en_core_web_sm
   ```

## Running Tests

The unit test suite uses Python's standard library `unittest` module and works whether or not `spacy` is installed:

```bash
python -m unittest discover -s tests -v
```

If you have `spacy` and `en_core_web_sm` installed, you can also run the demo script:

```bash
python test_demo.py
```

## Ideas for Contributions

- **New detectors / locale rule packs:** API keys and secrets, IBAN, IP addresses, or region-specific IDs (with strict regexes and edge-case tests).
- **Streaming response rehydration:** Buffering partial tokens like `[PER` / `SON_1]` across chunked LLM responses.
- **Integrations:** Thin wrappers for OpenAI, Anthropic, LiteLLM, or LangChain.
- **Benchmarks & evaluation:** Synthetic datasets measuring latency, precision, and recall.

## Pull Request Checklist

1. Create a feature branch from `main` (e.g., `fix/phone-format` or `feat/api-key-pattern`).
2. Keep changes focused and backwards-compatible where possible.
3. Add or update unit tests in `tests/` for every behavioral change.
4. Confirm `python -m unittest discover -s tests -v` passes locally.
5. Open a pull request with a clear summary of what changed and why.

## Reporting Security Issues

If you discover a redaction bypass or security vulnerability, please avoid posting real PII in issues. Open an issue with a minimal **synthetic** reproduction example (fake names, emails, or numbers).
