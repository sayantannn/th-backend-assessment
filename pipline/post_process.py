"""Simple post-processing to fix common errors"""
import json
from pathlib import Path
from typing import Dict


def load_port_codes() -> Dict[str, str]:
    """Load port codes and return code to canonical name mapping"""
    PROJECT_ROOT = Path(__file__).parent.parent
    with open(PROJECT_ROOT / "input" / "port_codes_reference.json", 'r') as f:
        ports = json.load(f)
    
    # Create lookup: code -> first canonical name
    code_to_name = {}
    for port in ports:
        code = port['code']
        if code not in code_to_name:
            code_to_name[code] = port['name']
    
    return code_to_name


def post_process_result(result: Dict) -> Dict:
    """Apply simple post-processing to fix common errors"""
    port_codes = load_port_codes()
    
    # Fix product line based on port codes
    dest_code = result.get('destination_port_code')
    origin_code = result.get('origin_port_code')
    
    if dest_code and dest_code.startswith('IN'):
        result['product_line'] = 'pl_sea_import_lcl'
    elif origin_code and origin_code.startswith('IN'):
        result['product_line'] = 'pl_sea_export_lcl'
    
    # Fix port names to canonical names
    if result.get('origin_port_code') and result['origin_port_code'] in port_codes:
        result['origin_port_name'] = port_codes[result['origin_port_code']]
    elif not result.get('origin_port_code'):
        result['origin_port_name'] = None
    
    if result.get('destination_port_code') and result['destination_port_code'] in port_codes:
        result['destination_port_name'] = port_codes[result['destination_port_code']]
    elif not result.get('destination_port_code'):
        result['destination_port_name'] = None
    
    return result
