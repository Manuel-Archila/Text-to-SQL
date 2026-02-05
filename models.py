from pydantic import BaseModel
from typing import Dict, Any, Optional, List

class TextToSQLRequest(BaseModel):
    question: str
    context: Optional[Dict[str, Any]] = None

class TextToSQLResponse(BaseModel):
    sql: str
    columns: List[str]
    rows: List[Dict[str, Any]]
    explanation: str

class BaseResponse(BaseModel):
    is_success: bool
    message: Optional[str] = None
    data: Optional[Any] = None

class SchemaBundle(BaseModel):
    allowed_tables: List[str]
    schema_context: str
    relation_hints: str