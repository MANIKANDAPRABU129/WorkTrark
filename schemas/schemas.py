"""
schemas/schemas.py
Pydantic v2 request / response schemas.
"""

from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from datetime import date, datetime
from models.models import RoleEnum, AttendanceStatusEnum, LeaveTypeEnum, LeaveStatusEnum


# ══════════════════════════════════════════════
# AUTH SCHEMAS
# ══════════════════════════════════════════════

class RegisterRequest(BaseModel):
    name:     str
    email:    EmailStr
    password: str
    role:     RoleEnum = RoleEnum.employee

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return v


class LoginRequest(BaseModel):
    email:    EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    role:         str
    name:         str


class UserResponse(BaseModel):
    id:        int
    name:      str
    email:     EmailStr
    role:      RoleEnum
    is_active: bool

    class Config:
        from_attributes = True


# ══════════════════════════════════════════════
# ATTENDANCE SCHEMAS
# ══════════════════════════════════════════════

class CheckInResponse(BaseModel):
    message:  str
    check_in: datetime
    date:     date

    class Config:
        from_attributes = True


class CheckOutResponse(BaseModel):
    message:     str
    check_out:   datetime
    total_hours: float
    status:      AttendanceStatusEnum

    class Config:
        from_attributes = True


class AttendanceRecord(BaseModel):
    id:          int
    date:        date
    check_in:    Optional[datetime]
    check_out:   Optional[datetime]
    total_hours: float
    status:      AttendanceStatusEnum

    class Config:
        from_attributes = True


class MonthlySummaryResponse(BaseModel):
    month:               int
    year:                int
    total_present_days:  int
    total_half_days:     int
    total_absent_days:   int
    total_leave_days:    int
    total_holidays:      int


# ══════════════════════════════════════════════
# LEAVE SCHEMAS
# ══════════════════════════════════════════════

class LeaveApplyRequest(BaseModel):
    leave_type: LeaveTypeEnum
    from_date:  date
    to_date:    date
    reason:     Optional[str] = None

    @field_validator("to_date")
    @classmethod
    def to_after_from(cls, v, info):
        if "from_date" in info.data and v < info.data["from_date"]:
            raise ValueError("to_date must be on or after from_date")
        return v


class LeaveResponse(BaseModel):
    id:         int
    leave_type: LeaveTypeEnum
    from_date:  date
    to_date:    date
    status:     LeaveStatusEnum
    reason:     Optional[str]

    class Config:
        from_attributes = True


class LeaveApproveRequest(BaseModel):
    leave_id: int
    status:   LeaveStatusEnum  # Approved or Rejected
