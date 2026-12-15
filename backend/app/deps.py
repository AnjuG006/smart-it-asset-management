from typing import Annotated

from fastapi import Depends, Path
from sqlalchemy.orm import Session

from .database import get_db
from .errors import not_found

DB = Annotated[Session, Depends(get_db)]
# Bounded to PostgreSQL's INTEGER range, so huge ids are a 422 and not a 500.
ResourceId = Annotated[int, Path(ge=1, le=2_147_483_647)]


def get_or_404(db: Session, model, resource_id: int, name: str, *, lock: bool = False):
    """Fetch a row; `lock=True` holds it (SELECT ... FOR UPDATE) until commit."""
    row = db.get(model, resource_id, with_for_update=lock or None)
    if row is None:
        raise not_found(name, resource_id)
    return row


def contains(term: str) -> str:
    """ILIKE pattern that treats %, _ and \\ typed by the user literally."""
    escaped = term.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
    return f"%{escaped}%"
