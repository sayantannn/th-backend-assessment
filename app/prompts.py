from typing import Dict, List


def build_port_reference(port_codes: List[Dict]) -> str:
    """Build grouped port code reference for the LLM prompt."""
    grouped: Dict[str, List[str]] = {}
    for port in port_codes:
        code, name = port["code"], port["name"]
        grouped.setdefault(code, [])
        if name not in grouped[code]:
            grouped[code].append(name)
    return "\n".join(
        f"{code}: {' | '.join(names)}" for code, names in sorted(grouped.items())
    )


def get_extraction_prompt(subject: str, body: str, port_reference: str) -> str:
    """Generate the LLM extraction prompt."""
    return f"""Extract shipment data from this freight forwarding pricing enquiry email.

EMAIL SUBJECT: {subject}
EMAIL BODY: {body}

PORT CODES REFERENCE (you MUST use an exact code and one of the listed names):
{port_reference}

RULES:

1. PRODUCT LINE
   - Destination port code starts with "IN" (India) → "pl_sea_import_lcl"
   - Origin port code starts with "IN" (India) → "pl_sea_export_lcl"
   - Determine AFTER resolving port codes

2. PORT MATCHING
   - Match ports to the reference above; return the 5-letter UN/LOCODE and EXACTLY one of the listed canonical names for that code
   - Abbreviations: SHA=CNSHA, MAA=INMAA, SIN=SGSIN, HK/HKG=HKHKG, YOK=JPYOK, SUB=IDSUB, JBL/JEA=AEJEA, HAM=DEHAM, PKG=MYPKG, MNL=PHMNL, PUS=KRPUS, CPT=ZACPT, HOU=USHOU, LAX/LGB=USLAX, KEL=TWKEL, DAM/RUH=SAJED, HCM=VNSGN, LCH=THLCH, QIN=CNQIN, BLR=INBLR
   - "via" / "routed via" = transshipment port; use the FINAL destination, not the transit port (e.g. "Hamburg to ICD Whitefield via Chennai" → destination is ICD Whitefield INWFD)
   - Ignore transshipment/intermediate ports entirely for origin and destination
   - Multi-route emails listing several origin→dest pairs (e.g. "JBL→MAA ICD; JBL→HYD ICD; JBL→BLR ICD"): choose the combined/slash-separated name variant from the reference that covers ALL listed locations (e.g. "Chennai ICD / Hyderabad ICD / Bangalore ICD" for INMAA)
   - Multiple origins under one code (e.g. "Shenzhen or Guangzhou"): use the combined variant if available (e.g. "Shenzhen / Guangzhou" for CNSZX)
   - Similarly for multiple origin cities under different codes mapped to the same group (e.g. "Ambarli→...; Izmir→..." → use "Ambarli / Izmir" for TRAMR)
   - Vague country destination with no specific city (e.g. "Busan to India"): use the name variant including the country if available (e.g. "India (Chennai)" for INMAA)
   - If port code is null, port name must also be null

3. INCOTERM
   - Valid: FOB, CIF, CFR, EXW, DDP, DAP, FCA, CPT, CIP, DPU
   - Body takes precedence over subject
   - Multiple or ambiguous → "FOB"
   - Not mentioned → "FOB"

4. CARGO
   - cargo_weight_kg: in kilograms; convert lbs×0.453592, tonnes/MT×1000
   - cargo_cbm: in cubic meters
   - RT (Revenue Ton): set BOTH cargo_cbm = RT value AND cargo_weight_kg = RT × 1000
   - "TBD" / "N/A" / "TBC" → null
   - Multi-item shipments (e.g. "650 KG + 320 KG"): use weight and CBM of the FIRST item ONLY, not the total
   - Multi-route emails (e.g. "JED→MAA 1.9 cbm; DAM→BLR 850kg"): extract cargo_cbm from the first route mentioning CBM, and cargo_weight_kg from the first route mentioning weight (they may be different routes)

5. DANGEROUS GOODS
   - true: "DG", "dangerous", "hazardous", "Class"+number, "IMO", "IMDG", "UN"+number
   - false: "non-DG", "non-hazardous", "not dangerous", "non hazardous"
   - Default: false

Return ONLY the JSON object. No markdown, no explanation.
{{
  "product_line": "pl_sea_import_lcl or pl_sea_export_lcl",
  "origin_port_code": "5-letter code or null",
  "origin_port_name": "exact name from reference or null",
  "destination_port_code": "5-letter code or null",
  "destination_port_name": "exact name from reference or null",
  "incoterm": "valid incoterm or FOB",
  "cargo_weight_kg": number_or_null,
  "cargo_cbm": number_or_null,
  "is_dangerous": true_or_false
}}"""

