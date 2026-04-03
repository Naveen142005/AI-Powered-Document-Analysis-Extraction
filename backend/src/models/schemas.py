from pydantic import BaseModel, Field, field_validator
from typing import List, Literal, Optional

class DocumentRequest(BaseModel):
    fileName: str = Field(..., description="Name of the uploaded file")
    fileType: Literal["pdf", "docx", "image"] = Field(..., description="Allowed file types")
    fileBase64: str = Field(..., min_length=10, description="Base64 encoded string")

    @field_validator('fileBase64')
    def validate_base64_not_empty(cls, v):
        if not v or v.isspace():
            raise ValueError("fileBase64 cannot be empty or whitespace")
        return v

class DocumentResponse(BaseModel):
    status: Literal["success", "error"]
    fileName: str
    summary: str = ""
    entities: dict
    
    sentiment: Literal["Positive", "Neutral", "Negative", ""] = ""
    
    error_message: Optional[str] = Field(default=None, exclude_none=True)