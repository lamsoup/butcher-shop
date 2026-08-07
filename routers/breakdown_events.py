from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from database import get_session
from services.breakdown_events import create_breakdown_event, list_breakdown_events_with_context
from services.fefo import InsufficientStockError, resolve_fefo_sources
from services.products import get_product, list_products
from templates import templates

router = APIRouter(prefix="/breakdowns", tags=["breakdowns"])


@router.get("/")
def list_breakdowns_page(request: Request, session: Session = Depends(get_session)):
    rows = list_breakdown_events_with_context(session)
    return templates.TemplateResponse(request, "breakdown_events/list.html", {"rows": rows})


@router.get("/new")
def new_breakdown_page(request: Request, session: Session = Depends(get_session)):
    products = list_products(session)
    return templates.TemplateResponse(
        request, "breakdown_events/form.html", {"products": products}
    )


# resolves FEFO read-only (nothing is written yet) and shows which lots it
# picked, so the user can confirm before the draw-down actually happens
@router.post("/review")
def review_breakdown(
    request: Request,
    breakdown_date: date = Form(..., alias="date"),
    product_id: int = Form(...),
    requested_quantity: Decimal = Form(...),
    output_product_id: list[int] = Form(...),
    output_weight: list[Decimal] = Form(...),
    output_expiration_date: list[date] = Form(...),
    session: Session = Depends(get_session),
):
    if not (
        len(output_product_id) == len(output_weight) == len(output_expiration_date)
    ):
        raise HTTPException(
            status_code=400,
            detail="Mismatched number of output items submitted",
        )

    try:
        sources = resolve_fefo_sources(
            session, product_id, requested_quantity, as_of=breakdown_date
        )
    except InsufficientStockError as error:
        raise HTTPException(status_code=400, detail=str(error))

    input_product = get_product(session, product_id)
    output_rows = [
        {
            "product": get_product(session, item_product_id),
            "product_id": item_product_id,
            "weight": item_weight,
            "expiration_date": item_expiration,
        }
        for item_product_id, item_weight, item_expiration in zip(
            output_product_id, output_weight, output_expiration_date
        )
    ]

    return templates.TemplateResponse(
        request,
        "breakdown_events/review.html",
        {
            "breakdown_date": breakdown_date,
            "input_product": input_product,
            "requested_quantity": requested_quantity,
            "sources": sources,
            "output_rows": output_rows,
        },
    )


# re-resolves FEFO (rather than trusting the review step's snapshot) and
# actually commits the breakdown
@router.post("/confirm")
def confirm_breakdown(
    breakdown_date: date = Form(..., alias="date"),
    product_id: int = Form(...),
    requested_quantity: Decimal = Form(...),
    output_product_id: list[int] = Form(...),
    output_weight: list[Decimal] = Form(...),
    output_expiration_date: list[date] = Form(...),
    session: Session = Depends(get_session),
):
    output_items = [
        {
            "product_id": item_product_id,
            "weight": item_weight,
            "expiration_date": item_expiration,
        }
        for item_product_id, item_weight, item_expiration in zip(
            output_product_id, output_weight, output_expiration_date
        )
    ]

    try:
        create_breakdown_event(
            session,
            breakdown_date=breakdown_date,
            product_id=product_id,
            requested_quantity=requested_quantity,
            output_items=output_items,
        )
    except InsufficientStockError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return RedirectResponse(url="/breakdowns/", status_code=303)
