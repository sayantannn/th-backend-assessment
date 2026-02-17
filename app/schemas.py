from pydantic import BaseModel, Field, field_validator
from typing import Optional

VALID_PRODUCT_LINES = ["pl_sea_import_lcl", "pl_sea_export_lcl"]
VALID_INCOTERMS = ["FOB", "CIF", "CFR", "EXW", "DDP", "DAP", "FCA", "CPT", "CIP", "DPU"]
DEFAULT_INCOTERM = "FOB"
DEFAULT_PRODUCT_LINE = "pl_sea_import_lcl"
PORT_CODE_LENGTH = 5


class ExtractedData(BaseModel):
    """Raw LLM extraction output."""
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
    """Validated shipment extraction result."""
    id: str
    product_line: str = Field(default=DEFAULT_PRODUCT_LINE)
    origin_port_code: Optional[str] = None
    origin_port_name: Optional[str] = None
    destination_port_code: Optional[str] = None
    destination_port_name: Optional[str] = None
    incoterm: str = Field(default=DEFAULT_INCOTERM)
    cargo_weight_kg: Optional[float] = None
    cargo_cbm: Optional[float] = None
    is_dangerous: bool = False

    @field_validator("product_line")
    @classmethod
    def validate_product_line(cls, v):
        return v if v in VALID_PRODUCT_LINES else DEFAULT_PRODUCT_LINE

    @field_validator("incoterm")
    @classmethod
    def validate_incoterm(cls, v):
        return v.upper() if v and v.upper() in VALID_INCOTERMS else DEFAULT_INCOTERM

    @field_validator("cargo_weight_kg", "cargo_cbm", mode="before")
    @classmethod
    def round_numeric(cls, v):
        if v is None:
            return None
        try:
            return round(float(v), 2)
        except (ValueError, TypeError):
            return None

    @field_validator("origin_port_code", "destination_port_code")
    @classmethod
    def validate_port_code(cls, v):
        if v is None:
            return None
        v = str(v).upper().strip()
        return v if len(v) == PORT_CODE_LENGTH and v.isalpha() else None

