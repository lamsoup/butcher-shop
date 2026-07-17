from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from database import get_session
from services.deliveries import create_delivery, list_deliveries
from services.suppliers import list_suppliers
from templates import templates

router = APIRouter(prefix="/deliveries", tags=["deliveries"])


@router.get("/")
def list_deliveries_page(request: Request, session: Session = Depends(get_session)):
    deliveries = list_deliveries(session)
    return templates.TemplateResponse(
        request, "deliveries/list.html", {"deliveries": deliveries}
    )


@router.get("/new")
def new_delivery_page(request: Request, session: Session = Depends(get_session)):
    suppliers = list_suppliers(session)
    return templates.TemplateResponse(
        request, "deliveries/form.html", {"suppliers": suppliers}
    )


@router.post("/")
def create_delivery_endpoint(
    supplier_id: int = Form(...),
    delivery_date: date = Form(..., alias="date"),
    description: str = Form(...),
    weight_received: Decimal = Form(...),
    session: Session = Depends(get_session),
):
    create_delivery(
        session,
        supplier_id=supplier_id,
        delivery_date=delivery_date,
        description=description,
        weight_received=weight_received,
    )
    return RedirectResponse(url="/deliveries/", status_code=303)
