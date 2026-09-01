# emergency/emergency_service.py
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any, List

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from emergency.emergency_event import EmergencyEvent, EmergencyStatus, EmergencyLocation
from emergency.emergency_contact import EmergencyContact, redact_phone_number
from location.location_service import LocationService


class EmergencyService:
    def __init__(self, gps_provider=None, geocoder=None):
        self.gps_provider = gps_provider
        self.geocoder = geocoder
        self._current_event: Optional[EmergencyEvent] = None
        self.contacts: List[EmergencyContact] = EmergencyContact.get_default_contacts()
        self.is_mock_mode: bool = True  # Always True by default for safety

    def _get_current_location(self) -> EmergencyLocation:
        """Attempt to fetch live, network, or mock coordinates and resolved address."""
        if self.gps_provider is not None:
            raw_type = getattr(self.gps_provider, "provider_type", "MOCK_GPS")
            if hasattr(raw_type, "value") and isinstance(raw_type.value, str):
                provider_str = raw_type.value
            elif isinstance(raw_type, str):
                provider_str = raw_type
            else:
                provider_str = "MOCK_GPS"
            is_demo = (provider_str == "MOCK_GPS")

            try:
                lat, lng = self.gps_provider.get_coordinates()
                if lat is not None and lng is not None:
                    address = "Unknown Location"
                    try:
                        if self.geocoder is not None:
                            address = self.geocoder.get_address(lat, lng)
                        else:
                            from location.geocoder_service import GeocoderService
                            geo = GeocoderService()
                            address = geo.get_address(lat, lng)
                    except Exception:
                        address = f"Latitude: {lat}, Longitude: {lng}"

                    return EmergencyLocation(
                        latitude=float(lat),
                        longitude=float(lng),
                        address=address,
                        is_available=True,
                        provider=provider_str,
                        is_demo=is_demo,
                        status="success"
                    )
            except Exception as exc:
                print(f"[EmergencyService] GPS provider error: {exc}")

            return EmergencyLocation(is_available=False, provider=provider_str, is_demo=is_demo, status="unavailable")

        # Use unified location service fallback chain (REAL_GPS -> IP_GEOLOCATION -> MOCK_GPS)
        try:
            loc_service = LocationService(geocoder=self.geocoder)
            loc = loc_service.resolve_current_location()
            if loc.latitude is not None and loc.longitude is not None:
                return EmergencyLocation(
                    latitude=loc.latitude,
                    longitude=loc.longitude,
                    address=loc.address,
                    is_available=True,
                    provider=loc.provider,
                    is_demo=loc.is_demo,
                    accuracy=loc.accuracy,
                    status=loc.status
                )
        except Exception as exc:
            print(f"[EmergencyService] LocationService error: {exc}")

        return EmergencyLocation(is_available=False, status="unavailable")

    def activate(
        self,
        source: str = "voice",
        reason: Optional[str] = None,
        require_confirmation: bool = True,
        navigation_context: Optional[Dict[str, Any]] = None
    ) -> EmergencyEvent:
        """Initiate emergency workflow. By default requires explicit confirmation."""
        event_id = str(uuid.uuid4())[:8]
        location = self._get_current_location()

        status = EmergencyStatus.CONFIRMATION_REQUIRED if require_confirmation else EmergencyStatus.ACTIVATED

        event = EmergencyEvent(
            event_id=event_id,
            status=status,
            timestamp=datetime.now(timezone.utc).isoformat(),
            source=source,
            reason=reason or "User emergency requested",
            location=location,
            navigation_context=navigation_context
        )

        if not require_confirmation:
            self._dispatch_mock_alert(event)

        self._current_event = event
        return event

    def confirm(
        self,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        address: Optional[str] = None,
        contact_name: Optional[str] = None,
        contact_number: Optional[str] = None,
        user_name: Optional[str] = None,
        user_id: Optional[str] = None,
        event_id: Optional[str] = None
    ) -> EmergencyEvent:
        """Confirm a pending emergency activation and dispatch alerts to the chosen contact."""
        if self._current_event is None:
            # If no pending event, create one
            self._current_event = self.activate(source="voice", require_confirmation=True)

        self._current_event.status = EmergencyStatus.ACTIVATED
        self._current_event.timestamp = datetime.now(timezone.utc).isoformat()
        if user_name:
            self._current_event.user_name = user_name
        if user_id:
            self._current_event.user_id = user_id

        # Update location with client telemetry if provided
        if latitude is not None and longitude is not None:
            addr = address or (self._current_event.location.address if self._current_event.location else None)
            self._current_event.location = EmergencyLocation(
                latitude=float(latitude),
                longitude=float(longitude),
                address=addr,
                is_available=True,
                provider="CLIENT_GPS",
                is_demo=False,
                status="success"
            )
        elif address is not None and self._current_event.location:
            self._current_event.location.address = address

        # Associate selected contact with event (with safe redacted phone number)
        target_contacts = []
        if contact_number:
            c_name = contact_name or "Emergency Contact"
            self._current_event.contact_name = c_name
            self._current_event.contact_number = redact_phone_number(contact_number)
            target_contacts.append(EmergencyContact(name=c_name, phone=contact_number, is_primary=True))
        else:
            target_contacts = self.contacts

        self._dispatch_mock_alert(self._current_event, target_contacts=target_contacts)
        return self._current_event

    def cancel(self, reason: str = "user_cancelled") -> EmergencyEvent:
        """Cancel a pending or active emergency event."""
        if self._current_event is None:
            self._current_event = EmergencyEvent(
                event_id=str(uuid.uuid4())[:8],
                status=EmergencyStatus.CANCELLED,
                cancellation_reason=reason
            )
            return self._current_event

        self._current_event.status = EmergencyStatus.CANCELLED
        self._current_event.cancellation_reason = reason
        return self._current_event

    def _dispatch_mock_alert(self, event: EmergencyEvent, target_contacts: Optional[List[EmergencyContact]] = None):
        """Simulate safe mock SOS dispatch without making real phone calls/SMS."""
        if event.location and event.location.is_available:
            if event.location.is_demo or event.location.provider == "MOCK_GPS":
                loc_str = f"[DEMO / TEST LOCATION - MOCK GPS] {event.location.address} ({event.location.latitude}, {event.location.longitude})"
            elif event.location.provider == "IP_GEOLOCATION":
                loc_str = f"[APPROXIMATE NETWORK LOCATION] {event.location.address} ({event.location.latitude}, {event.location.longitude})"
            else:
                loc_str = f"{event.location.address} ({event.location.latitude}, {event.location.longitude})"
        else:
            loc_str = "Location Unavailable"

        contacts_to_notify = target_contacts if target_contacts is not None else self.contacts
        for contact in contacts_to_notify:
            masked_number = redact_phone_number(contact.phone)
            dispatch_entry = {
                "channel": "emergency_contact",
                "contact_name": contact.name,
                "contact_number": masked_number,
                "dispatch_time": datetime.now(timezone.utc).isoformat(),
                "mode": "MOCK_ALERT",
                "status": "queued",
                "message_payload": {
                    "alert": "EMERGENCY SOS: User has activated SafeVision AI emergency alert.",
                    "location": loc_str,
                    "event_id": event.event_id,
                    "reason": event.reason,
                    "recipient": contact.name
                },
                "delivered": True
            }
            event.dispatch_log.append(dispatch_entry)
            print(f"[EmergencyService - MOCK SOS] Alert dispatched to {contact.name} ({masked_number}): {loc_str}")

    def get_status(self) -> EmergencyEvent:
        """Return the current emergency status or an idle event."""
        if self._current_event is None:
            return EmergencyEvent(
                event_id="none",
                status=EmergencyStatus.IDLE,
                reason="No active emergency"
            )
        return self._current_event

    def reset(self):
        """Clear active emergency state."""
        self._current_event = None
