# backend/app/schemas/user.py
from pydantic import BaseModel, Field
from typing import Optional


class UserProfileUpsert(BaseModel):
    user_id: str = Field(..., description="Unique client-generated or server-assigned User ID")
    full_name: str = Field(..., min_length=1, max_length=100, description="Full Name of the user")
    phone_number: Optional[str] = Field(None, description="Primary Phone number of the user")
    email: Optional[str] = Field(None, description="Email address")
    emergency_notes: Optional[str] = Field(None, description="Emergency or medical notes (e.g. Visually impaired)")
    preferred_language: Optional[str] = Field("en-IN", description="Preferred application language code")


class UserProfileResponse(BaseModel):
    user_id: str
    full_name: str
    phone_number: Optional[str] = None
    email: Optional[str] = None
    emergency_notes: Optional[str] = None
    preferred_language: str = "en-IN"
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
