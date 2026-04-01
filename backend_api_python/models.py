"""Alias module để giữ nguyên import hiện tại (from models import ...)."""

from database.models import *

__all__ = [
    # class names từ database/models.py
    "UserRole",
    "AppointmentStatus",
    "OTPPurpose",
    "User",
    "Patient",
    "Appointment",
    "VaccinationHistory",
    "OTPCode",
    "AuditLog",
]
