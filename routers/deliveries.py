from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from database import get_session
from services.deliveries import (
    archive_delivery,
    create_delivery,
    get_delivery,
    list_deliveries,
    update_delivery,
)
from services.suppliers import get_supplier, list_suppliers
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
    description: list[str] = Form(...),
    weight_received: list[Decimal] = Form(...),
    session: Session = Depends(get_session),
):
    if len(description) != len(weight_received):
        raise HTTPException(
            status_code=400,
            detail="Mismatched number of item descriptions and weights submitted",
        )
    for item_description, item_weight in zip(description, weight_received):
        create_delivery(
            session,
            supplier_id=supplier_id,
            delivery_date=delivery_date,
            description=item_description,
            weight_received=item_weight,
        )
    return RedirectResponse(url="/deliveries/", status_code=303)


@router.get("/{delivery_id}/edit")
def edit_delivery_page(
    delivery_id: int, request: Request, session: Session = Depends(get_session)
):
    delivery = get_delivery(session, delivery_id)
    if delivery is None:
        raise HTTPException(status_code=404, detail="Delivery not found")
    suppliers = list_suppliers(session)
    if not any(supplier.id == delivery.supplier_id for supplier in suppliers):
        current_supplier = get_supplier(session, delivery.supplier_id)
        if current_supplier is not None:
            suppliers = [current_supplier, *suppliers]
    return templates.TemplateResponse(
        request,
        "deliveries/edit.html",
        {"delivery": delivery, "suppliers": suppliers},
    )


@router.post("/{delivery_id}/edit")
def review_delivery_edit(
    delivery_id: int,
    request: Request,
    supplier_id: int = Form(...),
    delivery_date: date = Form(..., alias="date"),
    description: str = Form(...),
    weight_received: Decimal = Form(...),
    session: Session = Depends(get_session),
):
    old = get_delivery(session, delivery_id)
    if old is None:
        raise HTTPException(status_code=404, detail="Delivery not found")
    new = {
        "supplier_id": supplier_id,
        "date": delivery_date,
        "description": description,
        "weight_received": weight_received,
    }
    return templates.TemplateResponse(
        request,
        "deliveries/edit_confirm.html",
        {"delivery_id": delivery_id, "old": old, "new": new},
    )


@router.post("/{delivery_id}/edit/confirm")
def confirm_delivery_edit(
    delivery_id: int,
    supplier_id: int = Form(...),
    delivery_date: date = Form(..., alias="date"),
    description: str = Form(...),
    weight_received: Decimal = Form(...),
    session: Session = Depends(get_session),
):
    update_delivery(
        session,
        delivery_id,
        supplier_id=supplier_id,
        delivery_date=delivery_date,
        description=description,
        weight_received=weight_received,
    )
    return RedirectResponse(url="/deliveries/", status_code=303)


@router.post("/{delivery_id}/remove")
def remove_delivery(delivery_id: int, session: Session = Depends(get_session)):
    archive_delivery(session, delivery_id)
    return RedirectResponse(url="/deliveries/", status_code=303)
