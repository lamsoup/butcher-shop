from datetime import date
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from database import get_session
from services.deliveries import (
    archive_delivery,
    create_delivery,
    get_delivery,
    list_deliveries_with_context,
    update_delivery,
)
from services.products import get_product, list_products
from services.suppliers import get_supplier, list_suppliers
from templates import templates

router = APIRouter(prefix="/deliveries", tags=["deliveries"])


@router.get("/")
def list_deliveries_page(request: Request, session: Session = Depends(get_session)):
    rows = list_deliveries_with_context(session)
    return templates.TemplateResponse(request, "deliveries/list.html", {"rows": rows})


@router.get("/new")
def new_delivery_page(request: Request, session: Session = Depends(get_session)):
    suppliers = list_suppliers(session)
    products = list_products(session)
    return templates.TemplateResponse(
        request, "deliveries/form.html", {"suppliers": suppliers, "products": products}
    )


# the form submits one item row per product/description/weight/expiration, all
# under the same field name, so each shows up here as a same-length list
@router.post("/")
def create_delivery_endpoint(
    supplier_id: int = Form(...),
    delivery_date: date = Form(..., alias="date"),
    product_id: list[int] = Form(...),
    description: list[str] = Form(...),
    weight_received: list[Decimal] = Form(...),
    expiration_date: list[date] = Form(...),
    session: Session = Depends(get_session),
):
    if not (
        len(product_id)
        == len(description)
        == len(weight_received)
        == len(expiration_date)
    ):
        raise HTTPException(
            status_code=400,
            detail="Mismatched number of items submitted",
        )
    # zip pairs each row's values back up by position; one delivery+lot per row
    for item_product_id, item_description, item_weight, item_expiration in zip(
        product_id, description, weight_received, expiration_date
    ):
        create_delivery(
            session,
            supplier_id=supplier_id,
            product_id=item_product_id,
            delivery_date=delivery_date,
            description=item_description or None,  # blank input -> optional None
            weight_received=item_weight,
            expiration_date=item_expiration,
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
    # if this delivery's supplier/product got archived since, add it back in so
    # the dropdown still shows the current selection instead of silently changing it
    if not any(supplier.id == delivery.supplier_id for supplier in suppliers):
        current_supplier = get_supplier(session, delivery.supplier_id)
        if current_supplier is not None:
            suppliers = [current_supplier, *suppliers]
    products = list_products(session)
    if not any(product.id == delivery.product_id for product in products):
        current_product = get_product(session, delivery.product_id)
        if current_product is not None:
            products = [current_product, *products]
    return templates.TemplateResponse(
        request,
        "deliveries/edit.html",
        {"delivery": delivery, "suppliers": suppliers, "products": products},
    )


# step 1 of edit: shows an old-vs-new diff, doesn't save anything yet
@router.post("/{delivery_id}/edit")
def review_delivery_edit(
    delivery_id: int,
    request: Request,
    supplier_id: int = Form(...),
    product_id: int = Form(...),
    delivery_date: date = Form(..., alias="date"),
    description: str = Form(""),
    weight_received: Decimal = Form(...),
    session: Session = Depends(get_session),
):
    old = get_delivery(session, delivery_id)
    if old is None:
        raise HTTPException(status_code=404, detail="Delivery not found")
    new = {
        "supplier_id": supplier_id,
        "product_id": product_id,
        "date": delivery_date,
        "description": description or None,
        "weight_received": weight_received,
    }
    return templates.TemplateResponse(
        request,
        "deliveries/edit_confirm.html",
        {"delivery_id": delivery_id, "old": old, "new": new},
    )


# step 2 of edit: user confirmed the diff, actually save it now
@router.post("/{delivery_id}/edit/confirm")
def confirm_delivery_edit(
    delivery_id: int,
    supplier_id: int = Form(...),
    product_id: int = Form(...),
    delivery_date: date = Form(..., alias="date"),
    description: str = Form(""),
    weight_received: Decimal = Form(...),
    session: Session = Depends(get_session),
):
    update_delivery(
        session,
        delivery_id,
        supplier_id=supplier_id,
        product_id=product_id,
        delivery_date=delivery_date,
        description=description or None,
        weight_received=weight_received,
    )
    return RedirectResponse(url="/deliveries/", status_code=303)


@router.post("/{delivery_id}/remove")
def remove_delivery(delivery_id: int, session: Session = Depends(get_session)):
    archive_delivery(session, delivery_id)
    return RedirectResponse(url="/deliveries/", status_code=303)
