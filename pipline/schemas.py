"""Pydantic models for data validation and structure"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional

# Constants for validation
VALID_PRODUCT_LINES = ['pl_sea_import_lcl', 'pl_sea_export_lcl']
VALID_INCOTERMS = ['FOB', 'CIF', 'CFR', 'EXW', 'DDP', 'DAP', 'FCA', 'CPT', 'CIP', 'DPU']
DEFAULT_INCOTERM = 'FOB'
DEFAULT_PRODUCT_LINE = 'pl_sea_import_lcl'
PORT_CODE_LENGTH = 5
NUMERIC_DECIMAL_PLACES = 2


class PortInfo(BaseModel):
    """Port information model"""
    code: Optional[str] = Field(None, description="5-letter UN/LOCODE")
    name: Optional[str] = Field(None, description="Canonical port name")
    
    @field_validator('code')
    @classmethod
    def validate_code(cls, v):
        """Validate port code format"""
        if v is None:
            return None
        v = str(v).upper().strip()
        if len(v) == PORT_CODE_LENGTH and v.isalpha():
            return v
        return None


class ExtractedData(BaseModel):
    """Raw extracted data from LLM (before post-processing)"""
    product_line: Optional[str] = None
    origin_port_code: Optional[str] = None
    origin_port_name: Optional[str] = None
    destination_port_code: Optional[str] = None
    destination_port_name: Optional[str] = None
    incoterm: Optional[str] = None
    cargo_weight_kg: Optional[float] = None
    cargo_cbm: Optional[float] = None
    is_dangerous: bool = False


class ShipmentData(BaseModel):
    """Final validated shipment data"""
    id: str
    product_line: str = Field(..., description="pl_sea_import_lcl or pl_sea_export_lcl")
    origin_port_code: Optional[str] = None
    origin_port_name: Optional[str] = None
    destination_port_code: Optional[str] = None
    destination_port_name: Optional[str] = None
    incoterm: str = Field(default=DEFAULT_INCOTERM, description="Shipping terms")
    cargo_weight_kg: Optional[float] = Field(None, description="Weight in kg, rounded to 2 decimals")
    cargo_cbm: Optional[float] = Field(None, description="Volume in CBM, rounded to 2 decimals")
    is_dangerous: bool = Field(default=False, description="Dangerous goods flag")
    
    @field_validator('product_line')
    @classmethod
    def validate_product_line(cls, v):
        """Validate product line against valid options"""
        if v not in VALID_PRODUCT_LINES:
            return DEFAULT_PRODUCT_LINE
        return v
    
    @field_validator('incoterm')
    @classmethod
    def validate_incoterm(cls, v):
        """Validate and normalize incoterm against valid options"""
        if v and v.upper() in VALID_INCOTERMS:
            return v.upper()
        return DEFAULT_INCOTERM
    
    @field_validator('cargo_weight_kg', 'cargo_cbm', mode='before')
    @classmethod
    def round_numeric(cls, v):
        """Round numeric values to specified decimal places"""
        if v is None:
            return None
        try:
            return round(float(v), NUMERIC_DECIMAL_PLACES)
        except (ValueError, TypeError):
            return None
    
    @field_validator('origin_port_code', 'destination_port_code')
    @classmethod
    def validate_port_code(cls, v):
        """Validate port code format (UN/LOCODE standard)"""
        if v is None:
            return None
        v = str(v).upper().strip()
        if len(v) == PORT_CODE_LENGTH and v.isalpha():
            return v
        return None
