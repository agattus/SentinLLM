# SentinLLM 🛡️

**The lightweight, open-source privacy firewall for the GenAI era.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

## 🚨 The Problem
Every developer in Fintech, Healthcare, and Enterprise wants to use LLMs (ChatGPT, Claude, Bedrock), but they are terrified of leaking **PII** (Personally Identifiable Information) to third-party clouds.

Existing solutions (like Microsoft Presidio) are heavy, complex to deploy, and slow down inference.

## 💡 The Solution
**SentinLLM** is a drop-in Python library that sanitizes your prompts *before* they leave your infrastructure. It detects sensitive entities (SSN, Credit Cards, Names), replaces them with reversible tokens, and "rehydrates" the AI's response with the original data.

**Zero training required. Zero data leakage.**

## 🚀 Quick Start

### Installation
```bash
pip install sentinllm

```

### Usage (The Magic)
from sentinllm import Sentinel

# 1. Initialize the Guard
# Define what you want to protect (uses local NLP, no API calls)
guard = Sentinel(redact=["PERSON", "SSN", "PHONE", "EMAIL", "CREDIT_CARD"])

# 2. The Unsafe Prompt
prompt = "Draft a mortgage email for John Smith (SSN: 123-45-6789) regarding loan #9988."

# 3. Sanitize (What OpenAI sees)
safe_prompt, map_key = guard.sanitize(prompt)
# Output sent to LLM: "Draft a mortgage email for [PERSON_1] (SSN: [ID_TAX_1]) regarding loan [ID_2]."

# ... [Send safe_prompt to OpenAI/Claude] ...
# LLM Response: "Dear [PERSON_1], regarding your [ID_TAX_1] application..."

# 4. Rehydrate (What you see)
final_email = guard.restore(llm_response, map_key)
# Final Output: "Dear John Smith, regarding your 123-45-6789 application..."

### 🛡️ Features
# Deterministic Tokenization: Ensures the AI understands context ([PERSON_1] implies a human) without seeing the name.

# Local-Only Processing: No PII ever leaves your server.

# Lightweight: Minimal dependencies, designed for high-throughput pipelines.

### 🤝 Contributing
We welcome contributions! Please see CONTRIBUTING.md for details.

### 📜 License
MIT
