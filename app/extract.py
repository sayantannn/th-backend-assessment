import json
import os
import re
import time
from pathlib import Path
from typing import Dict, List, Optional

from openai import OpenAI

from app.prompts import build_port_reference, get_extraction_prompt
from app.schemas import ExtractedData, ShipmentData

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

PROJECT_ROOT = Path(__file__).parent.parent
INPUT_DIR = PROJECT_ROOT / "input"
OUTPUT_DIR = PROJECT_ROOT / "output"

XAI_BASE_URL = "https://api.x.ai/v1"
MODEL = "grok-3-mini-fast"
MAX_RETRIES = 3
RATE_LIMIT_DELAY = 1


def load_json(filepath: Path) -> List[Dict]:
    """Load a JSON file."""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def build_port_lookups(port_codes: List[Dict]) -> Dict[str, List[str]]:
    """Build code-to-names lookup from port reference."""
    code_to_names: Dict[str, List[str]] = {}
    for port in port_codes:
        code, name = port["code"], port["name"]
        code_to_names.setdefault(code, [])
        if name not in code_to_names[code]:
            code_to_names[code].append(name)
    return code_to_names


def resolve_port_name(
    code: Optional[str],
    llm_name: Optional[str],
    code_to_names: Dict[str, List[str]],
) -> Optional[str]:
    """Match LLM port name to canonical reference name."""
    if not code or code not in code_to_names:
        return None

    names = code_to_names[code]
    if not llm_name:
        return names[0]

    normalized = re.sub(r"\s*[/,]\s*", " / ", llm_name.strip())

    for name in names:
        if name.lower() == normalized.lower():
            return name

    best_match: Optional[str] = None
    best_len = 0
    for name in names:
        if name.lower() in normalized.lower() and len(name) > best_len:
            best_match = name
            best_len = len(name)
    if best_match:
        return best_match

    for name in names:
        if normalized.lower() in name.lower():
            return name

    return names[0]


def post_process(result: Dict, code_to_names: Dict[str, List[str]]) -> Dict:
    """Apply deterministic corrections to LLM output."""
    for key in ("origin_port_code", "destination_port_code"):
        if result.get(key):
            result[key] = str(result[key]).upper().strip()

    origin_code = result.get("origin_port_code")
    dest_code = result.get("destination_port_code")

    if dest_code and dest_code.startswith("IN"):
        result["product_line"] = "pl_sea_import_lcl"
    elif origin_code and origin_code.startswith("IN"):
        result["product_line"] = "pl_sea_export_lcl"

    result["origin_port_name"] = resolve_port_name(
        origin_code, result.get("origin_port_name"), code_to_names
    )
    result["destination_port_name"] = resolve_port_name(
        dest_code, result.get("destination_port_name"), code_to_names
    )

    if not origin_code:
        result["origin_port_name"] = None
    if not dest_code:
        result["destination_port_name"] = None

    return result


def parse_llm_response(content: str) -> ExtractedData:
    """Parse JSON from LLM response text."""
    text = content.strip()
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    elif "```" in text:
        text = text.split("```")[1].split("```")[0].strip()
    return ExtractedData(**json.loads(text))


def extract_single(
    client: OpenAI, subject: str, body: str, port_reference: str
) -> ExtractedData:
    """Extract shipment data from one email with retry logic."""
    prompt = get_extraction_prompt(subject, body, port_reference)

    for attempt in range(MAX_RETRIES):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
            )
            return parse_llm_response(response.choices[0].message.content)
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                wait = 2 ** (attempt + 1)
                print(f"  Retry {attempt + 1}/{MAX_RETRIES}: {e}")
                time.sleep(wait)
            else:
                print(f"  Failed after {MAX_RETRIES} attempts: {e}")
                return ExtractedData()

    return ExtractedData()


def build_shipment(
    email_id: str,
    extracted: ExtractedData,
    code_to_names: Dict[str, List[str]],
) -> ShipmentData:
    """Build validated ShipmentData from raw extraction."""
    data = extracted.model_dump()
    data["id"] = email_id
    if not data.get("product_line"):
        data["product_line"] = "pl_sea_import_lcl"
    if not data.get("incoterm"):
        data["incoterm"] = "FOB"

    data = post_process(data, code_to_names)
    return ShipmentData(**data)


def process_emails():
    """Process all emails and save extraction results."""
    api_key = os.getenv("XAI_KEY") or os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("XAI_KEY or GROQ_API_KEY environment variable is required")

    client = OpenAI(api_key=api_key, base_url=XAI_BASE_URL)

    emails = load_json(INPUT_DIR / "emails_input.json")
    port_codes = load_json(INPUT_DIR / "port_codes_reference.json")
    port_reference = build_port_reference(port_codes)
    code_to_names = build_port_lookups(port_codes)

    results = []
    total = len(emails)

    print(f"Processing {total} emails...\n")

    for idx, email in enumerate(emails, 1):
        email_id = email["id"]
        print(f"[{idx}/{total}] {email_id}")

        extracted = extract_single(
            client, email["subject"], email["body"], port_reference
        )

        try:
            shipment = build_shipment(email_id, extracted, code_to_names)
        except Exception as e:
            print(f"  Validation error: {e}")
            shipment = ShipmentData(id=email_id)

        results.append(shipment.model_dump())

        if idx < total:
            time.sleep(RATE_LIMIT_DELAY)

    OUTPUT_DIR.mkdir(exist_ok=True)
    output_path = OUTPUT_DIR / "output.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nDone! {total} emails processed. Results saved to {output_path}")


if __name__ == "__main__":
    process_emails()
