# SentinLLM 🛡️

**A lightweight, local-only PII redaction and rehydration library for LLM prompts.**

[![CI](https://github.com/agattus/SentinLLM/actions/workflows/ci.yml/badge.svg)](https://github.com/agattus/SentinLLM/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

## 🚨 The Problem

Teams building with third-party LLMs (OpenAI, Anthropic, Bedrock, etc.) often need to reduce **PII** exposure in outbound prompts — emails, SSNs, phone numbers, card numbers, names, and company names — without sending sensitive text to *another* cloud redaction API or maintaining a heavy service just to tokenize strings.

## 💡 The Solution

**SentinLLM** is a small Python library that runs entirely locally to redact sensitive values *before* prompts leave your infrastructure and restore them in the LLM's response afterward:

- **Regex-only mode** with **zero runtime dependencies** for deterministic PII (`EMAIL`, `CREDIT_CARD`, `SSN`, `PHONE`, plus your own custom patterns).
- **Hybrid NLP mode** with optional **spaCy** (`en_core_web_sm`) for contextual entities (`PERSON`, `ORG`, `GPE`, etc.).
- **Reversible placeholder tokens** (`[PERSON_1]`, `[EMAIL_2]`) that preserve semantic cues for the LLM and map consistently back to the original values.

> Defense-in-depth, not a silver bullet: no regex or small NER model catches every form of sensitive data. Always pair local redaction with provider data-retention policies and access controls.

## 🔄 How It Works

```mermaid
flowchart LR
    U["App / User Prompt<br/>(contains PII)"] --> S["SentinLLM.sanitize()<br/>(local only)"]
    S -->|"Redacted prompt<br/>[PERSON_1], [ORG_2], [EMAIL_3]"| L["External LLM API"]
    S -.->|"In-memory entity_map"| R["SentinLLM.restore()<br/>(local only)"]
    L -->|"Response with tokens"| R
    R --> O["Final Output<br/>(original values restored)"]
```

## 🚀 Quick Start

### Installation

```bash
# Clone the repo
git clone https://github.com/agattus/SentinLLM.git
cd SentinLLM

# Option 1: Regex-only (zero runtime dependencies)
pip install -e .

# Option 2: Hybrid mode with spaCy NER
pip install -e ".[nlp]"
python -m spacy download en_core_web_sm
```

### Usage (Hybrid Regex + spaCy NER)

```python
from sentinllm import Sentinel

# 1. Initialize the Guard
# Automatically handles EMAIL, CREDIT_CARD, SSN, and PHONE.
# Specify which spaCy entity labels to redact (defaults to ["PERSON", "ORG", "GPE"]).
guard = Sentinel(entities=["PERSON", "ORG", "GPE"])

# 2. The raw prompt
prompt = "Draft an email for Arun Kumar at Barclays regarding the outage."

# 3. Sanitize locally (what the LLM sees)
safe_prompt, entity_map = guard.sanitize(prompt)
# safe_prompt -> "Draft an email for [PERSON_1] at [ORG_2] regarding the outage."

# ... send safe_prompt to OpenAI / Anthropic / Bedrock ...
llm_response = "Dear [PERSON_1], regarding the [ORG_2] situation..."

# 4. Restore locally (what your user sees)
final_output = guard.restore(llm_response, entity_map)
# final_output -> "Dear Arun Kumar, regarding the Barclays situation..."
```

### Usage (Zero-Dependency Regex-Only + Custom Patterns)

```python
from sentinllm import Sentinel

guard = Sentinel(
    entities=[],  # Disables spaCy loading entirely
    custom_patterns={"EMP_ID": r"\bEMP-\d{4}\b"},
    validate_luhn=True,  # Optional Luhn check for CREDIT_CARD matches
)

safe, entity_map = guard.sanitize("EMP-1234 emailed alice@example.com and cc alice@example.com")
# safe -> "[EMP_ID_1] emailed [EMAIL_2] and cc [EMAIL_2]"
restored = guard.restore(safe, entity_map)
```

## ⚖️ How SentinLLM Compares

| Feature | SentinLLM | Microsoft Presidio | LLM Guard | DIY Regex Script |
| :--- | :---: | :---: | :---: | :---: |
| **Zero-dependency install mode** | Yes (regex-only) | No | No | Yes |
| **Optional local NLP (spaCy)** | Yes | Yes | Yes (ML models) | No |
| **Reversible token mapping** | Built-in | Requires custom anonymizer | Vault-based | Manual |
| **Duplicate value token reuse** | Yes | With custom config | Yes | Manual |
| **Single-pass safe restore** | Yes | Manual | Yes | Manual |
| **Enterprise recognizer breadth** | Early (MVP) | Extensive | Extensive | Minimal |

*Choose Presidio or LLM Guard if you need large pre-built enterprise compliance suites out of the box. Choose SentinLLM if you want a minimal, easy-to-read local library you can embed in seconds.*

## ✨ Features

- **Zero-Dep Regex Engine:** Built-in patterns for `EMAIL`, `CREDIT_CARD` (with optional Luhn validation via `validate_luhn=True`), `SSN`, and `PHONE` (including parentheses, spaces, and optional `+1`/`1` country codes), ordered most-specific first.
- **Optional Local NLP:** Plug in spaCy's `en_core_web_sm` for contextual entity detection (`PERSON`, `ORG`, `GPE`, etc.) when needed.
- **Exact Span Handling:** Runs regex and NER against the unmodified original text, prevents overlaps by character span, and slices right-to-left to avoid substring collisions.
- **Consistent Tokenization:** Reuses the same token for repeated sensitive values and rehydrates responses in a single pass.
- **Local-Only Processing:** Redaction and restoration happen strictly in memory with no outbound network calls.

## ⚠️ Current Limitations

- **US-centric built-in regexes:** `SSN` and `PHONE` patterns currently target common US formats; international IDs can be passed via `custom_patterns`.
- **Single-message scope:** `entity_map` is returned per `sanitize()` call (multi-turn session vaults are on the roadmap).
- **Non-streaming restore:** `restore()` expects complete strings; chunk-buffered streaming rehydration is planned.
- **Small NER model:** `en_core_web_sm` trades some recall/precision for speed and small size.

## 🗺️ Roadmap

- [ ] Streaming response rehydration (buffering split tokens across SSE chunks)
- [ ] Built-in secret detectors (API keys, AWS keys, GitHub tokens, JWTs)
- [ ] Multi-turn conversation session vault
- [ ] Pluggable locale/domain rule packs (EU/GDPR, UK, India, HIPAA)
- [ ] Thin wrappers for OpenAI, Anthropic, and LiteLLM
- [ ] Synthetic evaluation & latency benchmark suite

## 🤝 Contributing

Contributions are welcome — especially new detectors, locale rule packs, benchmarks, and integration wrappers. Please see [CONTRIBUTING.md](CONTRIBUTING.md) for local setup, test instructions, and PR guidelines.

## 📜 License

Released under the [MIT License](LICENSE).