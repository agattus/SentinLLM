# SentinLLM 🛡️

**The lightweight, open-source privacy firewall for the GenAI era.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

## 🚨 The Problem
Every developer in Fintech, Healthcare, and Enterprise wants to use LLMs (ChatGPT, Claude, Bedrock), but they are terrified of leaking **PII** (Personally Identifiable Information) to third-party clouds.

Existing solutions are heavy, complex to deploy, and slow down inference.

## 💡 The Solution
**SentinLLM** is a drop-in Python library that sanitizes your prompts *before* they leave your infrastructure. It combines **Deterministic Regex** (for SSNs, Emails) with **Local NLP** (for Names, Organizations) to replace sensitive data with reversible tokens.

**Zero training required. Zero data leakage.**

## 🚀 Quick Start

### Installation
```bash
# Clone the repo
git clone https://github.com/agattus/SentinLLM.git
cd SentinLLM

# Install dependencies
pip install spacy
python -m spacy download en_core_web_sm
```

### Usage (The Magic)
```python
from sentinllm import Sentinel

# 1. Initialize the Guard
# It automatically handles strict PII (SSN, Email, Phone, Credit Card).
# You just define which AI entities to look for (PERSON, ORG, GPE).
guard = Sentinel(entities=["PERSON", "ORG", "GPE"])

# 2. The Unsafe Prompt
prompt = "Draft an email for Arun Kumar at Barclays regarding the outage."

# 3. Sanitize (What OpenAI sees)
safe_prompt, map_key = guard.sanitize(prompt)
# Output sent to LLM: "Draft an email for [PERSON_1] at [ORG_2] regarding the outage."

# ... [Send safe_prompt to OpenAI/Claude] ...
# LLM Response: "Dear [PERSON_1], regarding the [ORG_2] situation..."

# 4. Rehydrate (What you see)
final_email = guard.restore(llm_response, map_key)
# Final Output: "Dear Arun Kumar, regarding the Barclays situation..."
```

### 🛡️ Features
- **Hybrid Engine:** Uses Regex for precision (SSNs/IDs) and Spacy NLP for context (Names/Companies).
- **Deterministic Tokenization:** Ensures the AI understands context (`[PERSON_1]` implies a human).
- **Local-Only Processing:** No PII ever leaves your server.

### 🤝 Contributing
We welcome contributions! Please see CONTRIBUTING.md for details.

### 📜 License
MIT