from datetime import date

from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from database import get_session
from services.lots import list_lots_with_context
from templates import templates

router = APIRouter(prefix="/stock", tags=["stock"])


# read-only stock view, one row per active lot (delivery- and breakdown-derived)
@router.get("/")
def list_stock_page(request: Request, session: Session = Depends(get_session)):
    rows = list_lots_with_context(session)
    return templates.TemplateResponse(
        request, "lots/list.html", {"rows": rows, "today": date.today()}
    )
