# Backend / AI Engineer Assessment

**Company:** Task Harmony  
**Time Limit:** 3-4 hours  
**Submission:** GitHub repository link  
**Follow-up:** 15-20 min technical discussion on your submission

---

## Project Structure

```
th-backend-assessment/
├── input/                          # Input data files
│   ├── emails_input.json          # 50 sample emails
│   ├── ground_truth.json          # Expected outputs
│   └── port_codes_reference.json  # Port code mappings
├── output/                         # Generated output files
│   └── output.json                 # Extracted results (generated)
├── app/                           # Application code
│   ├── __init__.py
│   ├── schemas.py                 # Pydantic models
│   ├── prompts.py                 # LLM prompts
│   ├── extract.py                 # Main extraction script
│   └── evaluate.py                # Accuracy calculator
├── requirements.txt               # Python dependencies
├── README.md                      # This file
└── .env.example                   # Environment variable template
```

---

## Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set API Key
```bash
export GROQ_API_KEY="your_groq_api_key_here"
```

Or create a `.env` file:
```
GROQ_API_KEY=your_groq_api_key_here
```

### 3. Run Extraction
```bash
python -m app.extract
```

This will:
- Process all 50 emails from `input/emails_input.json`
- Extract structured shipment data using Groq LLM
- Save results to `output/output.json`
- Takes ~5-10 minutes (due to rate limits)

### 4. Evaluate Accuracy
```bash
python -m app.evaluate
```

Shows accuracy metrics for each field and overall accuracy.

---

## Overview

Build an LLM-powered email extraction system for freight forwarding pricing enquiries.

**What you'll do:**
1. Process 50 sample emails using an LLM
2. Extract structured shipment details
3. Measure accuracy against provided ground truth
4. Document your iteration process

**What we'll evaluate:**
- Your extraction accuracy on provided emails
- Your code quality and approach
- **Your solution on 171 hidden test emails** (not provided)

---

## Context

Freight forwarding companies receive pricing enquiry emails like:

```
Subject: RATE REQ // SEA // LCL // HONG KONG TO CHENNAI
Body: Dear Sir, Please quote LCL rate from Hong Kong to Chennai, 5 CBM, FOB terms.
```

Your system should extract:
```json
{
  "product_line": "pl_sea_import_lcl",
  "origin_port_code": "HKHKG",
  "destination_port_code": "INMAA",
  "incoterm": "FOB",
  "cargo_cbm": 5.0
}
```

---

## Business Rules

### Core Rules

| Rule | Logic |
|------|-------|
| **Product Line** | Destination is India → `pl_sea_import_lcl`; Origin is India → `pl_sea_export_lcl` (all emails in this assessment are LCL shipments) |
| **India Detection** | Indian ports have UN/LOCODE starting with `IN` (e.g., INMAA, INNSA, INBLR) |
| **Incoterm Default** | If not mentioned → `FOB` |
| **Null Handling** | Missing values → `null` (not `0` or `""`) |
| **Port Codes** | UN/LOCODE format (5 letters: 2-letter country + 3-letter location) |
| **Port Names** | Always use the canonical name from `port_codes_reference.json` for the matched code, regardless of how the port was named in the email. If code is `null`, name is also `null` |

### Valid Incoterms

Recognize these incoterms (normalize to uppercase): `FOB`, `CIF`, `CFR`, `EXW`, `DDP`, `DAP`, `FCA`, `CPT`, `CIP`, `DPU`

If incoterm is unrecognizable or ambiguous (e.g., email says "FOB or CIF terms"), default to `FOB`.

### Dangerous Goods Detection

| Condition | Result |
|-----------|--------|
| Contains: "DG", "dangerous", "hazardous", "Class" + number (e.g., Class 3, Class 9), "IMO", "IMDG" | `is_dangerous: true` |
| Contains negations: "non-hazardous", "non-DG", "not dangerous", "non hazardous" (with or without hyphen) | `is_dangerous: false` |
| No mention | `is_dangerous: false` |

### Conflict Resolution

| Scenario | Rule |
|----------|------|
| **Subject vs Body conflict** | Body takes precedence (more detailed context) |
| **Multiple shipments in one email** | Extract the shipment that appears first in the email body |
| **Multiple ports mentioned** | Use origin→destination pair, not intermediate/transshipment ports |

---

## Output Schema

```json
{
  "id": "EMAIL_001",
  "product_line": "pl_sea_import_lcl",
  "origin_port_code": "HKHKG",
  "origin_port_name": "Hong Kong",
  "destination_port_code": "INMAA",
  "destination_port_name": "Chennai",
  "incoterm": "FOB",
  "cargo_weight_kg": null,
  "cargo_cbm": 5.0,
  "is_dangerous": false
}
```

**Required:** Use Pydantic models for output validation. Numeric fields (`cargo_weight_kg`, `cargo_cbm`) should be `Optional[float]` type.

---

## LLM API

Use **Groq** (free, no credit card):
- Sign up: https://console.groq.com
- Model: `llama-3.3-70b-versatile` (or `llama-3.1-8b-instant` if unavailable)
- **Important:** Set `temperature=0` for reproducible results

**Rate Limits:** Groq free tier has rate limits (~30 requests/minute). Implement retry logic with exponential backoff. Processing 50 emails may take 5-10 minutes.

---

## Evaluation Criteria

| Criteria | Weight | What We Look For |
|----------|--------|------------------|
| **Accuracy** | 40% | Performance on provided + hidden test set |
| **Code Quality** | 30% | Clean code, type hints, Pydantic, error handling, graceful API timeout handling |
| **LLMOps Practices** | 20% | Prompt versioning, iteration evidence with specific examples, validation |
| **Documentation** | 10% | Clear reasoning, trade-offs explained |

### Accuracy Calculation

**Overall accuracy** = (total correct field values) / (total field values)

**Evaluated fields (9 per email):**
1. `product_line`
2. `origin_port_code`
3. `origin_port_name`
4. `destination_port_code`
5. `destination_port_name`
6. `incoterm`
7. `cargo_weight_kg`
8. `cargo_cbm`
9. `is_dangerous`

---

## Current Performance

**Overall Accuracy: 92%** (414/450 fields correct)

| Field | Accuracy |
|-------|----------|
| is_dangerous | 100% (50/50) |
| origin_port_code | 98% (49/50) |
| incoterm | 96% (48/50) |
| product_line | 94% (47/50) |
| destination_port_code | 94% (47/50) |
| cargo_cbm | 92% (46/50) |
| origin_port_name | 90% (45/50) |
| cargo_weight_kg | 86% (43/50) |
| destination_port_name | 78% (39/50) |

---

## Error Handling

- **API timeouts:** Implement retry with exponential backoff (3 retries recommended)
- **Failed extractions:** If an email fails after retries, include it in `output.json` with `null` for all extracted fields (preserve the `id`). Do not skip emails.
- **Malformed inputs:** Should not crash your script

---

## Submission

1. Push to a **public GitHub repository**
2. Verify: `pip install -r requirements.txt && python -m app.extract` works
3. Email link to: **hiring@taskharmony.co**
4. Subject: `Assessment Submission – [Your Name]`

---

## Questions?

Email hiring@taskharmony.co

We value clear thinking over perfect accuracy. Show us how you approach problems.
