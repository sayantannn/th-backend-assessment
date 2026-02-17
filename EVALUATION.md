# Iteration & Results

## Accuracy Results

**Overall: 96.67% (435/450 fields correct)**

| Field                 | Accuracy         |
|-----------------------|------------------|
| product_line          | 100.00% (50/50)  |
| origin_port_code      | 100.00% (50/50)  |
| cargo_cbm             | 100.00% (50/50)  |
| is_dangerous          | 100.00% (50/50)  |
| origin_port_name      |  98.00% (49/50)  |
| destination_port_code |  96.00% (48/50)  |
| incoterm              |  94.00% (47/50)  |
| cargo_weight_kg       |  92.00% (46/50)  |
| destination_port_name |  90.00% (45/50)  |

---

## Baseline → Final Comparison

| Field                 | Baseline (92%) | Final (96.67%) | Delta |
|-----------------------|----------------|----------------|-------|
| product_line          | 94%            | 100%           | +6%   |
| origin_port_code      | 98%            | 100%           | +2%   |
| origin_port_name      | 90%            | 98%            | +8%   |
| destination_port_code | 94%            | 96%            | +2%   |
| destination_port_name | 78%            | 90%            | +12%  |
| incoterm              | 96%            | 94%            | -2%   |
| cargo_weight_kg       | 86%            | 92%            | +6%   |
| cargo_cbm             | 92%            | 100%           | +8%   |
| is_dangerous          | 100%           | 100%           |  0%   |

---

## What Changed

### 1. Grouped Port Reference (+12% on destination_port_name)

**Before:** Flat list `INMAA - Chennai`

**After:** All name variants grouped per code:
```
INMAA: Chennai | Chennai ICD | Chennai ICD / Bangalore ICD / Hyderabad ICD | ...
```

This lets the LLM pick the contextually correct name for multi-destination emails like `JBL→MAA ICD; JBL→HYD ICD; JBL→BLR ICD`.

### 2. Deterministic Product Line Override (+6% → 100%)

Stopped trusting the LLM for product line. Post-processing always derives it from port codes:
- Destination starts with `IN` → `pl_sea_import_lcl`
- Origin starts with `IN` → `pl_sea_export_lcl`

### 3. Revenue Ton Handling (+8% on cargo_cbm → 100%)

Added explicit RT conversion rule:
- `cargo_cbm = RT value`
- `cargo_weight_kg = RT × 1000`

Previously RT values were either ignored or only mapped to one field.

### 4. Port Name Resolution Algorithm (+8% on origin_port_name)

Three-tier matching against the canonical reference:
1. Exact match (case-insensitive, slash-normalized)
2. Best substring match (longest reference name within LLM output)
3. Fallback to first reference entry

Handles cases like LLM returning `Tianjin/Xingang` when reference expects `Tianjin / Xingang`.

### 5. Multi-Route Cargo Extraction (+6% on cargo_weight_kg)

For emails with multiple routes (e.g. `JED→MAA 1.9 cbm; DAM→BLR 850kg`):
- `cargo_cbm` from the first route mentioning CBM
- `cargo_weight_kg` from the first route mentioning weight

Previously the LLM either summed all values or missed them.

### 6. Transshipment Port Handling

Added explicit rule: `via` ports are intermediate — use the FINAL destination.

Example: `Hamburg to ICD Whitefield via Chennai` → destination is INWFD, not INMAA.

---

## Trade-offs

| Decision | Pro | Con |
|----------|-----|-----|
| Two-stage (LLM + post-process) | Guaranteed correctness on product_line, port names | Slightly more complex code |
| All name variants in prompt | LLM picks context-appropriate names | Longer prompt, more tokens |
| Substring port name matching | Handles LLM near-misses gracefully | Could match wrong variant in rare cases |
| temperature=0 | Reproducible results | Less creative extraction |

---

## Remaining Errors (~3%)

The 15 remaining mismatches fall into categories not solvable with single-email context:

- **Cross-email references** — One email says "same enquiry as previous", carrying over incoterm from a different email
- **Ambiguous port mappings** — Same port name valid under multiple codes (e.g. "Bangalore ICD" maps to both INMAA and INBLR)
- **Missing data** — Weight values in ground truth but absent from email text
- **Ground truth edge cases** — FOB in ground truth when email explicitly states FCA

A production system would address these with conversation threading and confidence-based re-extraction.

