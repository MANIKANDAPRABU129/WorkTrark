"""
routes/leave.py
POST /leave/apply           — employee applies for leave
GET  /leave/status          — employee views own leaves
PUT  /leave/approve         — admin approves or rejects a leave
GET  /leave/all             — admin views all leave requests
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import date

from database.db import get_db
from models.models import User, Leave, Attendance, AttendanceStatusEnum, LeaveStatusEnum
from schemas.schemas import LeaveApplyRequest, LeaveResponse, LeaveApproveRequest
from utils.dependencies import get_current_user, require_admin

router = APIRouter()


# ──────────────────────────────────────────────
# POST /leave/apply
# ──────────────────────────────────────────────
@router.post("/leave/apply", response_model=LeaveResponse, status_code=status.HTTP_201_CREATED)
def apply_leave(
    payload: LeaveApplyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Submit a leave request.
    - from_date must not be in the past.
    - No overlapping pending/approved leaves.
    """
    today = date.today()

    if payload.from_date < today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Leave start date cannot be in the past.",
        )

    # Check for overlapping approved/pending leaves
    overlap = db.query(Leave).filter(
        Leave.user_id == current_user.id,
        Leave.status.in_([LeaveStatusEnum.pending, LeaveStatusEnum.approved]),
        Leave.from_date <= payload.to_date,
        Leave.to_date   >= payload.from_date,
    ).first()

    if overlap:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have a leave request overlapping these dates.",
        )

    leave = Leave(
        user_id=current_user.id,
        leave_type=payload.leave_type,
        from_date=payload.from_date,
        to_date=payload.to_date,
        reason=payload.reason,
        status=LeaveStatusEnum.pending,
    )
    db.add(leave)
    db.commit()
    db.refresh(leave)
    return leave


# ──────────────────────────────────────────────
# GET /leave/status  (employee: own leaves)
# ──────────────────────────────────────────────
@router.get("/leave/status", response_model=List[LeaveResponse])
def leave_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all leave requests for the currently logged-in employee."""
    return (
        db.query(Leave)
        .filter(Leave.user_id == current_user.id)
        .order_by(Leave.from_date.desc())
        .all()
    )


# ──────────────────────────────────────────────
# PUT /leave/approve  (admin only)
# ──────────────────────────────────────────────
@router.put("/leave/approve", response_model=LeaveResponse)
def approve_leave(
    payload: LeaveApproveRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Admin approves or rejects a leave request.
    When approved, attendance rows for leave dates are created/updated
    with status = Leave.
    """
    leave = db.query(Leave).filter(Leave.id == payload.leave_id).first()
    if not leave:
        raise HTTPException(status_code=404, detail="Leave request not found")

    if leave.status != LeaveStatusEnum.pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Leave is already {leave.status.value}",
        )

    leave.status = payload.status
    db.commit()

    # If approved → update attendance records for those dates
    if payload.status == LeaveStatusEnum.approved:
        current = leave.from_date
        from datetime import timedelta
        while current <= leave.to_date:
            record = db.query(Attendance).filter(
                Attendance.user_id == leave.user_id,
                Attendance.date == current,
            ).first()
            if record:
                record.status = AttendanceStatusEnum.leave
            else:
                db.add(Attendance(
                    user_id=leave.user_id,
                    date=current,
                    status=AttendanceStatusEnum.leave,
                    total_hours=0.0,
                ))
            current += timedelta(days=1)
        db.commit()

    db.refresh(leave)
    return leave


# ──────────────────────────────────────────────
# GET /leave/all  (admin only)
# ──────────────────────────────────────────────
@router.get("/leave/all", response_model=List[LeaveResponse])
def all_leaves(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Admin: view all leave requests across all employees."""
    return db.query(Leave).order_by(Leave.from_date.desc()).all()
