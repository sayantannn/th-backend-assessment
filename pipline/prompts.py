"""LLM prompt generation for email extraction"""
from pathlib import Path


def get_extraction_prompt(email_subject: str, email_body: str, port_codes: str) -> str:
    """Generate prompt for LLM to extract shipment data"""
    
    prompt = f"""You are an expert freight forwarding data extraction system. Extract shipping details from this email.

EMAIL SUBJECT: {email_subject}
EMAIL BODY: {email_body}

AVAILABLE PORT CODES (match port names to these codes):
{port_codes}

CRITICAL EXTRACTION RULES:

1. PRODUCT LINE DETERMINATION:
   - Check destination port code FIRST
   - If destination port code starts with "IN" (India) → "pl_sea_import_lcl"
   - If origin port code starts with "IN" (India) → "pl_sea_export_lcl"
   - IMPORTANT: Always check the actual port codes, not just port names

2. PORT CODE MATCHING:
   - Match port names from email to the reference list above
   - Use exact UN/LOCODE format (5 letters: 2-letter country + 3-letter location)
   - For multiple ports mentioned: Extract the FIRST origin→destination pair
   - For ICD destinations: Match to the correct ICD code (e.g., "Chennai ICD" → INMAA, "Bangalore ICD" → INBLR)
   - Common abbreviations: "HK" = Hong Kong (HKHKG), "SIN" = Singapore (SGSIN), "SHA" = Shanghai (CNSHA)

3. PORT NAME EXTRACTION:
   - Use the EXACT canonical name from port_codes_reference.json for the matched code
   - If multiple ports in one email, use the format from reference (e.g., "Chennai ICD / Bangalore ICD / Hyderabad ICD")
   - If port code is null, port name must also be null

4. INCOTERM EXTRACTION:
   - Valid incoterms: FOB, CIF, CFR, EXW, DDP, DAP, FCA, CPT, CIP, DPU
   - Extract from body text (body takes precedence over subject)
   - If multiple incoterms mentioned or ambiguous → default to "FOB"
   - If not mentioned → default to "FOB"
   - Look for patterns: "FOB [port]", "CIF terms", "terms: FOB", etc.

5. CARGO WEIGHT EXTRACTION:
   - Extract in kilograms (kg)
   - Convert lbs to kg: multiply by 0.453592
   - Convert tonnes/MT to kg: multiply by 1000
   - Round to 2 decimal places
   - If "TBD", "N/A", "to be confirmed", "TBC" → null
   - If explicit "0 kg" or "0 KGS" → 0.0
   - Look for patterns: "500 KGS", "1.5 tonnes", "2000 lbs", etc.
   - For multiple shipments, extract weight for FIRST shipment only

6. CARGO CBM EXTRACTION:
   - Extract in cubic meters
   - Round to 2 decimal places
   - If "TBD", "N/A", "to be confirmed", "TBC" → null
   - Look for patterns: "3.5 CBM", "2 CBM", "1.2 cbm", etc.
   - RT (Revenue Ton) is NOT CBM - if only RT mentioned, CBM should be null
   - For multiple shipments, extract CBM for FIRST shipment only

7. DANGEROUS GOODS DETECTION:
   - TRUE if contains: "DG", "dangerous", "hazardous", "Class" + number (Class 3, Class 9), "IMO", "IMDG", "UN" + number
   - FALSE if contains: "non-DG", "non-hazardous", "not dangerous", "non hazardous", "non-DG"
   - Default FALSE if no mention
   - Check both subject and body

CONFLICT RESOLUTION:
- Subject vs Body: Body takes precedence (body has more context)
- Multiple shipments: Extract ONLY the FIRST shipment mentioned in body
- Multiple ports: Use origin→destination pair, ignore intermediate/transshipment ports
- Multiple destinations: If email lists multiple destinations (e.g., "JBL→MAA ICD; JBL→HYD ICD"), extract the FIRST one only

OUTPUT FORMAT (JSON only, no explanation text):
{{
  "product_line": "pl_sea_import_lcl" or "pl_sea_export_lcl",
  "origin_port_code": "5-letter UN/LOCODE or null",
  "origin_port_name": "exact canonical name from reference or null",
  "destination_port_code": "5-letter UN/LOCODE or null",
  "destination_port_name": "exact canonical name from reference or null",
  "incoterm": "FOB/CIF/CFR/etc or FOB if not mentioned",
  "cargo_weight_kg": number or null,
  "cargo_cbm": number or null,
  "is_dangerous": true or false
}}

IMPORTANT: Return ONLY valid JSON, no explanations, no markdown code blocks, just the JSON object.

Extract now:"""
    
    return prompt
