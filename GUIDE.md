# Quick Start Guide

## Setup (One Time)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set API key
export GROQ_API_KEY="your_groq_api_key_here"
```

## Run Pipeline

### Option 1: Single Command (Recommended)
```bash
python -m pipline.main
```

This will:
- Extract data from 50 emails
- Save results to `output/output.json`
- Show accuracy metrics

**Time:** ~5-10 minutes

---

### Option 2: Individual Steps

```bash
# Step 1: Extract data
python -m pipline.extract

# Step 2: Check accuracy
python -m pipline.evaluate
```

---

## Project Structure

```
th-backend-assessment/
├── input/              # Input data
│   ├── emails_input.json
│   ├── ground_truth.json
│   └── port_codes_reference.json
├── output/             # Generated results
│   └── output.json
├── pipline/            # Application code
│   ├── main.py         # Single pipeline runner
│   ├── extract.py      # Extraction script
│   ├── evaluate.py     # Accuracy calculator
│   ├── schemas.py      # Pydantic models
│   ├── prompts.py      # LLM prompts
│   └── post_process.py # Error correction
└── requirements.txt     # Dependencies
```

---

## What It Does

1. **Loads** 50 emails from `input/emails_input.json`
2. **Extracts** shipment data using Groq LLM
3. **Validates** data with Pydantic models
4. **Fixes** common errors (post-processing)
5. **Saves** results to `output/output.json`
6. **Evaluates** accuracy against ground truth

---

## Expected Output

```
STEP 1: Extracting data from emails...
Processing 1/50: EMAIL_001
Processing 2/50: EMAIL_002
...
Done! Processed 50 emails.

STEP 2: Evaluating accuracy...
ACCURACY METRICS
product_line         :  94.00%
origin_port_code     :  98.00%
...
OVERALL ACCURACY     :  92.00%
```

---

## Troubleshooting

**Error: Module not found**
```bash
export PYTHONPATH="./packages:$PYTHONPATH"
python -m pipline.main
```

**Error: API key not set**
```bash
export GROQ_API_KEY="your_key_here"
```

**Error: Output file not found**
- Run extraction first: `python -m pipline.extract`

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `python -m pipline.main` | Run complete pipeline |
| `python -m pipline.extract` | Extract data only |
| `python -m pipline.evaluate` | Check accuracy only |

---

**That's it! One command to run everything.** 🚀
