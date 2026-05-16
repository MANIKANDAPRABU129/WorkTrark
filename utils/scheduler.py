"""
utils/scheduler.py
Utility to auto-mark employees as Absent if they had no
check-in on a working day.
Call this function from a cron job or a startup task.
"""

from datetime import date, timedelta
from sqlalchemy.orm import Session

from database.db import SessionLocal
from models.models import Attendance, User, AttendanceStatusEnum, RoleEnum
import logging

logger = logging.getLogger(__name__)


def _is_weekend(d: date) -> bool:
    return d.weekday() >= 5  # Saturday=5, Sunday=6


def mark_absent_for_yesterday():
    """
    For every active employee, if no attendance row exists for
    yesterday (and yesterday was a weekday), create one with
    status = Absent.
    """
    db: Session = SessionLocal()
    try:
        yesterday = date.today() - timedelta(days=1)

        if _is_weekend(yesterday):
            logger.info("Yesterday was a weekend — skipping absent marking.")
            return

        employees = db.query(User).filter(
            User.role == RoleEnum.employee,
            User.is_active == True,
        ).all()

        marked = 0
        for emp in employees:
            exists = db.query(Attendance).filter(
                Attendance.user_id == emp.id,
                Attendance.date == yesterday,
            ).first()

            if not exists:
                record = Attendance(
                    user_id=emp.id,
                    date=yesterday,
                    status=AttendanceStatusEnum.absent,
                    total_hours=0.0,
                )
                db.add(record)
                marked += 1

        db.commit()
        logger.info(f"Auto-absent: marked {marked} employee(s) absent for {yesterday}.")
    except Exception as exc:
        db.rollback()
        logger.error(f"Auto-absent job failed: {exc}")
    finally:
        db.close()
