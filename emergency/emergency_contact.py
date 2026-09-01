# emergency/emergency_contact.py
import os
from pydantic import BaseModel, Field
from typing import Optional


def redact_phone_number(phone: Optional[str]) -> str:
    """Mask phone number for safe logging (e.g. +919876543210 -> ******3210)."""
    if not phone:
        return "Unknown"
    clean = phone.strip()
    if len(clean) <= 4:
        return "****"
    return f"******{clean[-4:]}"


class EmergencyContact(BaseModel):
    name: str = Field(default="Primary Contact", description="Contact name")
    phone: str = Field(default="+1-555-0199", description="Emergency phone number")
    relationship: str = Field(default="Guardian", description="Relationship to user")
    is_primary: bool = Field(default=True, description="Primary notification recipient")

    @property
    def redacted_phone(self) -> str:
        return redact_phone_number(self.phone)

    @classmethod
    def get_default_contacts(cls) -> list["EmergencyContact"]:
        """Load configured emergency contact from environment or return safe mock contact."""
        name = os.getenv("EMERGENCY_CONTACT_NAME", "Emergency Contact")
        phone = os.getenv("EMERGENCY_CONTACT_PHONE", "+1-555-0199")
        relationship = os.getenv("EMERGENCY_CONTACT_RELATION", "Family")
        return [cls(name=name, phone=phone, relationship=relationship, is_primary=True)]

