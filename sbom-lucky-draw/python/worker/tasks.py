"""
Simple worker tasks (e.g., cleanup, notifications).
Demonstrates multi-module structure for SBOM aggregation testing.
"""

import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from core.database import SessionLocal
from core.models import Draw, DrawEntry

logger = logging.getLogger(__name__)


def cleanup_old_open_draws(days: int = 30) -> int:
    """Close draws that have been open too long with no activity."""
    db: Session = SessionLocal()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        old = db.query(Draw).filter(
            Draw.status == "open",
            Draw.created_at < cutoff,
        ).all()
        count = 0
        for d in old:
            d.status = "closed"
            count += 1
        db.commit()
        logger.info("Closed %d old draws", count)
        return count
    finally:
        db.close()


def count_entries_for_draw(draw_id: int) -> int:
    db = SessionLocal()
    try:
        return db.query(DrawEntry).filter(DrawEntry.draw_id == draw_id).count()
    finally:
        db.close()
