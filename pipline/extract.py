"""Main extraction script to process emails and extract shipment data"""
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, List
from groq import Groq

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from pipline.schemas import ShipmentData, ExtractedData
from pipline.prompts import get_extraction_prompt
from pipline.post_process import post_process_result

# Get project root directory
PROJECT_ROOT = Path(__file__).parent.parent
INPUT_DIR = PROJECT_ROOT / "input"
OUTPUT_DIR = PROJECT_ROOT / "output"

# Load API key
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("Please set GROQ_API_KEY environment variable")

client = Groq(api_key=api_key)


def load_json(filepath: Path) -> List[Dict]:
    """Load JSON file"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def format_port_codes(port_codes: List[Dict]) -> str:
    """Format port codes for prompt"""
    lines = []
    for port in port_codes:
        lines.append(f"{port['code']} - {port['name']}")
    return "\n".join(lines)


def extract_with_retry(email_subject: str, email_body: str, port_codes_str: str, max_retries: int = 3) -> ExtractedData:
    """Extract data from email with retry logic"""
    prompt = get_extraction_prompt(email_subject, email_body, port_codes_str)
    
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                temperature=0
            )
            
            content = response.choices[0].message.content.strip()
            
            # Extract JSON from response
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            # Parse and validate with Pydantic
            raw_data = json.loads(content)
            return ExtractedData(**raw_data)
            
        except json.JSONDecodeError as e:
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # Exponential backoff
                continue
            print(f"JSON decode error after {max_retries} attempts: {e}")
            return ExtractedData()
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
                continue
            print(f"Error after {max_retries} attempts: {e}")
            return ExtractedData()
    
    return ExtractedData()


def create_shipment_data(email_id: str, extracted: ExtractedData) -> ShipmentData:
    """Create validated shipment data from extracted data"""
    # Convert ExtractedData to dict for post-processing
    result_dict = extracted.model_dump()
    result_dict['id'] = email_id
    
    # Set defaults
    if not result_dict.get('product_line'):
        result_dict['product_line'] = 'pl_sea_import_lcl'
    if not result_dict.get('incoterm'):
        result_dict['incoterm'] = 'FOB'
    
    # Post-process to fix common errors
    result_dict = post_process_result(result_dict)
    
    # Create and validate with Pydantic
    return ShipmentData(**result_dict)


def process_emails():
    """Main function to process all emails"""
    print("Loading emails and port codes...")
    
    # Load input files
    emails = load_json(INPUT_DIR / "emails_input.json")
    port_codes = load_json(INPUT_DIR / "port_codes_reference.json")
    port_codes_str = format_port_codes(port_codes)
    
    results = []
    total = len(emails)
    
    for idx, email in enumerate(emails, 1):
        print(f"Processing {idx}/{total}: {email['id']}")
        
        # Extract data using Pydantic model
        extracted = extract_with_retry(
            email['subject'],
            email['body'],
            port_codes_str
        )
        
        # Create validated shipment data
        try:
            shipment = create_shipment_data(email['id'], extracted)
            results.append(shipment.model_dump())
        except Exception as e:
            print(f"Validation error for {email['id']}: {e}")
            # Create default shipment on error
            default_shipment = ShipmentData(
                id=email['id'],
                product_line='pl_sea_import_lcl',
                incoterm='FOB',
                is_dangerous=False
            )
            results.append(default_shipment.model_dump())
        
        # Rate limiting - wait between requests
        if idx < total:
            time.sleep(2)
    
    # Ensure output directory exists
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # Save results
    output_file = OUTPUT_DIR / "output.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\nDone! Processed {total} emails. Results saved to {output_file}")


# if __name__ == "__main__":
#     process_emails()
