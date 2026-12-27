"""Privacy and security layer (Layer 5)."""

from app.services.privacy.age_calculator import AgeCalculationResult, calculate_age_at_date
from app.services.privacy.date_shift import PatientDateShifter
from app.services.privacy.hmac_identity import (
    PRIVACY_TRANSFORMATION_VERSION,
    HmacPseudonymizer,
    resolve_hmac_secret,
)
from app.services.privacy.leak_detector import LeakScanResult, scan_for_privacy_leaks
from app.services.privacy.privacy_report import PrivacyReportData, load_privacy_report
from app.services.privacy.privacy_transformer import (
    PrivacyMonitorState,
    PrivacyShieldService,
    load_privacy_status,
)

__all__ = [
    "AgeCalculationResult",
    "HmacPseudonymizer",
    "LeakScanResult",
    "PRIVACY_TRANSFORMATION_VERSION",
    "PatientDateShifter",
    "PrivacyMonitorState",
    "PrivacyReportData",
    "PrivacyShieldService",
    "calculate_age_at_date",
    "load_privacy_report",
    "load_privacy_status",
    "resolve_hmac_secret",
    "scan_for_privacy_leaks",
]
