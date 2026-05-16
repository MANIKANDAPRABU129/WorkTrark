"""
routes/attendance.py
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import date, datetime, timezone
import calendar

from database.db import get_db
from models.models import User, Attendance, Leave, AttendanceStatusEnum, LeaveStatusEnum
from schemas.schemas import (
    CheckInResponse, CheckOutResponse,
    AttendanceRecord, MonthlySummaryResponse,
)
from utils.dependencies import get_current_user

router = APIRouter()

# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────
def _is_weekend(d: date) -> bool:
    return d.weekday() >= 5


def _now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _get_or_create_today(db: Session, user_id: int, today: date) -> Attendance:
    record = db.query(Attendance).filter(
        Attendance.user_id == user_id,
        Attendance.date == today,
    ).first()

    if not record:
        record = Attendance(user_id=user_id, date=today, total_hours=0.0)
        db.add(record)
        db.flush()

    return record


# ──────────────────────────────────────────────
# POST /check-in
# ──────────────────────────────────────────────
@router.post("/check-in", response_model=CheckInResponse)
def check_in(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()

    if _is_weekend(today):
        record = _get_or_create_today(db, current_user.id, today)
        record.status = AttendanceStatusEnum.holiday
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Weekend - marked as Holiday",
        )

    record = _get_or_create_today(db, current_user.id, today)

    if record.check_in is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already checked in",
        )

    now = _now_utc()
    record.check_in = now
    record.status = AttendanceStatusEnum.present

    db.commit()
    db.refresh(record)

    return CheckInResponse(
        message="Check-in successful ✅",
        check_in=now,
        date=today
    )


# ──────────────────────────────────────────────
# POST /check-out
# ──────────────────────────────────────────────
@router.post("/check-out", response_model=CheckOutResponse)
def check_out(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()

    record = db.query(Attendance).filter(
        Attendance.user_id == current_user.id,
        Attendance.date == today,
    ).first()

    if not record or record.check_in is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Check-in not found",
        )

    if record.check_out is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already checked out",
        )

    now = _now_utc()
    record.check_out = now

    # Calculate hours
    delta = now - record.check_in
    total_hours = round(delta.total_seconds() / 3600, 2)
    record.total_hours = total_hours

    # Status logic
    
    if total_hours >= 8:
       record.status = AttendanceStatusEnum.present
    elif total_hours >= 4:
       record.status = AttendanceStatusEnum.half_day
    else:
        record.status = AttendanceStatusEnum.absent    

    db.commit()
    db.refresh(record)

    return CheckOutResponse(
        message="Check-out successful 🏁",
        check_out=now,
        total_hours=total_hours,
        status=record.status,
    )


# ──────────────────────────────────────────────
# GET /attendance/today
# ──────────────────────────────────────────────
@router.get("/attendance/today", response_model=AttendanceRecord)
def get_today_attendance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()

    record = db.query(Attendance).filter(
        Attendance.user_id == current_user.id,
        Attendance.date == today,
    ).first()

    if not record:
        if _is_weekend(today):
            record = Attendance(
                user_id=current_user.id,
                date=today,
                status=AttendanceStatusEnum.holiday,
                total_hours=0.0,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
        else:
            return AttendanceRecord(
                id=0,
                date=today,
                check_in=None,
                check_out=None,
                total_hours=0.0,
                status=AttendanceStatusEnum.absent,
            )

    return record


# ──────────────────────────────────────────────
# GET /attendance/monthly-summary
# ──────────────────────────────────────────────
@router.get("/attendance/monthly-summary", response_model=MonthlySummaryResponse)
def monthly_summary(
    month: int = None,
    year: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    month = month or today.month
    year = year or today.year

    if not (1 <= month <= 12):
        raise HTTPException(status_code=400, detail="Invalid month")

    # ✅ FIXED DATE LOGIC
    start_date = date(year, month, 1)
    end_day = calendar.monthrange(year, month)[1]
    end_date = date(year, month, end_day)

    records = db.query(Attendance).filter(
        Attendance.user_id == current_user.id,
        Attendance.date >= start_date,
        Attendance.date <= end_date,
    ).all()

    # Leave query FIXED
    leaves = db.query(Leave).filter(
        Leave.user_id == current_user.id,
        Leave.status == LeaveStatusEnum.approved,
        Leave.from_date <= end_date,
        Leave.to_date >= start_date,
    ).all()

    # Calculate leave days
    leave_days = 0
    for lv in leaves:
        start = max(lv.from_date, start_date)
        end = min(lv.to_date, end_date)
        if end >= start:
            leave_days += (end - start).days + 1

    present = sum(1 for r in records if r.status == AttendanceStatusEnum.present)
    half_day = sum(1 for r in records if r.status == AttendanceStatusEnum.half_day)
    absent = sum(1 for r in records if r.status == AttendanceStatusEnum.absent)
    holiday = sum(1 for r in records if r.status == AttendanceStatusEnum.holiday)
    on_leave = sum(1 for r in records if r.status == AttendanceStatusEnum.leave)

    return MonthlySummaryResponse(
        month=month,
        year=year,
        total_present_days=present,
        total_half_days=half_day,
        total_absent_days=absent,
        total_leave_days=on_leave + leave_days,
        total_holidays=holiday,
    )