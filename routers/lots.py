from datetime import date

from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from database import get_session
from services.lots import list_lots_with_context, list_stock_summary
from templates import templates

router = APIRouter(prefix="/stock", tags=["stock"])


# read-only stock view, one row per active lot (delivery- and breakdown-derived)
@router.get("/")
def list_stock_page(request: Request, session: Session = Depends(get_session)):
    rows = list_lots_with_context(session)
    return templates.TemplateResponse(
        request, "lots/list.html", {"rows": rows, "today": date.today()}
    )


# product-level totals, alongside the per-batch view above rather than replacing it
@router.get("/summary")
def stock_summary_page(request: Request, session: Session = Depends(get_session)):
    today = date.today()
    summary_rows = list_stock_summary(session, today=today)
    # reuse list_lots_with_context's origin tracing instead of duplicating it
    expired_rows = [
        row
        for row in list_lots_with_context(session)
        if row["lot"].expiration_date < today and row["lot"].quantity_on_hand > 0
    ]
    return templates.TemplateResponse(
        request,
        "lots/summary.html",
        {"summary_rows": summary_rows, "expired_rows": expired_rows},
    )
