from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from database import get_session
from models import ProductType
from services.products import (
    archive_product,
    create_product,
    get_product,
    list_products,
    update_product,
)
from templates import templates

router = APIRouter(prefix="/products", tags=["products"])


@router.get("/")
def list_products_page(request: Request, session: Session = Depends(get_session)):
    products = list_products(session)
    return templates.TemplateResponse(
        request, "products/list.html", {"products": products}
    )


@router.get("/new")
def new_product_page(request: Request):
    return templates.TemplateResponse(
        request, "products/form.html", {"product_types": list(ProductType)}
    )


@router.post("/")
def create_product_endpoint(
    name: str = Form(...),
    product_code: int = Form(...),
    product_type: ProductType = Form(...),
    default_shelf_life_days: int = Form(...),
    session: Session = Depends(get_session),
):
    create_product(
        session,
        name=name,
        product_code=product_code,
        product_type=product_type,
        default_shelf_life_days=default_shelf_life_days,
    )
    return RedirectResponse(url="/products/", status_code=303)


@router.get("/{product_id}/edit")
def edit_product_page(
    product_id: int, request: Request, session: Session = Depends(get_session)
):
    product = get_product(session, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return templates.TemplateResponse(
        request,
        "products/edit.html",
        {"product": product, "product_types": list(ProductType)},
    )


# step 1 of edit: shows an old-vs-new diff, doesn't save anything yet
@router.post("/{product_id}/edit")
def review_product_edit(
    product_id: int,
    request: Request,
    name: str = Form(...),
    product_code: int = Form(...),
    product_type: ProductType = Form(...),
    default_shelf_life_days: int = Form(...),
    session: Session = Depends(get_session),
):
    old = get_product(session, product_id)
    if old is None:
        raise HTTPException(status_code=404, detail="Product not found")
    new = {
        "name": name,
        "product_code": product_code,
        "product_type": product_type,
        "default_shelf_life_days": default_shelf_life_days,
    }
    return templates.TemplateResponse(
        request,
        "products/edit_confirm.html",
        {"product_id": product_id, "old": old, "new": new},
    )


# step 2 of edit: user confirmed the diff, actually save it now
@router.post("/{product_id}/edit/confirm")
def confirm_product_edit(
    product_id: int,
    name: str = Form(...),
    product_code: int = Form(...),
    product_type: ProductType = Form(...),
    default_shelf_life_days: int = Form(...),
    session: Session = Depends(get_session),
):
    update_product(
        session,
        product_id,
        name=name,
        product_code=product_code,
        product_type=product_type,
        default_shelf_life_days=default_shelf_life_days,
    )
    return RedirectResponse(url="/products/", status_code=303)


@router.post("/{product_id}/remove")
def remove_product(product_id: int, session: Session = Depends(get_session)):
    archive_product(session, product_id)
    return RedirectResponse(url="/products/", status_code=303)
