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

class Entities(BaseModel):
    names: List[str] = Field(default_factory=list)
    dates: List[str] = Field(default_factory=list)
    organizations: List[str] = Field(default_factory=list)
    amounts: List[str] = Field(default_factory=list)

class DocumentResponse(BaseModel):
    status: Literal["success", "error"]
    fileName: str
    summary: str = ""
    entities: Entities = Field(default_factory=Entities)
    # The spec requires Positive / Neutral / Negative. 
    # We add empty string to handle initialization/errors gracefully.
    sentiment: Literal["Positive", "Neutral", "Negative", ""] = ""
    
    # exclude_none ensures this key completely disappears from the JSON 
    # response if it's None, perfectly matching their required success output.
    error_message: Optional[str] = Field(default=None, exclude_none=True)