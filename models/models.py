"""
models/models.py
SQLAlchemy ORM table definitions:
  - User
  - Attendance
  - Leave
"""

from sqlalchemy import (
    Column, Integer, String, Boolean, Float,
    DateTime, Date, ForeignKey, Enum as SAEnum,
)
from sqlalchemy.orm import relationship
from database.db import Base
import enum


# ──────────────────────────────────────────────
# Enums
# ──────────────────────────────────────────────
class RoleEnum(str, enum.Enum):
    admin = "admin"
    employee = "employee"


class AttendanceStatusEnum(str, enum.Enum):
    present = "Present"
    absent = "Absent"
    half_day = "Half Day"
    leave = "Leave"
    holiday = "Holiday"


class LeaveTypeEnum(str, enum.Enum):
    sick = "Sick"
    casual = "Casual"


class LeaveStatusEnum(str, enum.Enum):
    pending = "Pending"
    approved = "Approved"
    rejected = "Rejected"


# ──────────────────────────────────────────────
# Users Table
# ──────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id        = Column(Integer, primary_key=True, index=True)
    name      = Column(String(100), nullable=False)
    email     = Column(String(150), unique=True, index=True, nullable=False)
    password  = Column(String(255), nullable=False)          # bcrypt hash
    role      = Column(SAEnum(RoleEnum), default=RoleEnum.employee, nullable=False)
    is_active = Column(Boolean, default=True)

    # Relationships
    attendance_records = relationship("Attendance", back_populates="user", cascade="all, delete")
    leave_requests     = relationship("Leave",      back_populates="user", cascade="all, delete")


# ──────────────────────────────────────────────
# Attendance Table
# ──────────────────────────────────────────────
class Attendance(Base):
    __tablename__ = "attendance"

    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    date        = Column(Date,     nullable=False)           # YYYY-MM-DD
    check_in    = Column(DateTime, nullable=True)
    check_out   = Column(DateTime, nullable=True)
    total_hours = Column(Float,    default=0.0)
    status      = Column(
        SAEnum(AttendanceStatusEnum),
        default=AttendanceStatusEnum.absent,
        nullable=False,
    )

    user = relationship("User", back_populates="attendance_records")


# ──────────────────────────────────────────────
# Leave Table
# ──────────────────────────────────────────────
class Leave(Base):
    __tablename__ = "leaves"

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    leave_type = Column(SAEnum(LeaveTypeEnum),   nullable=False)
    from_date  = Column(Date, nullable=False)
    to_date    = Column(Date, nullable=False)
    status     = Column(
        SAEnum(LeaveStatusEnum),
        default=LeaveStatusEnum.pending,
        nullable=False,
    )
    reason     = Column(String(500), nullable=True)

    user = relationship("User", back_populates="leave_requests")
