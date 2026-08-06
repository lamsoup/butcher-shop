from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from database import get_session
from services.suppliers import (
    archive_supplier,
    create_supplier,
    get_supplier,
    list_suppliers,
    update_supplier,
)
from templates import templates

router = APIRouter(prefix="/suppliers", tags=["suppliers"])


@router.get("/")
def list_suppliers_page(request: Request, session: Session = Depends(get_session)):
    suppliers = list_suppliers(session)
    return templates.TemplateResponse(
        request, "suppliers/list.html", {"suppliers": suppliers}
    )


@router.get("/new")
def new_supplier_page(request: Request):
    return templates.TemplateResponse(request, "suppliers/form.html", {})


@router.post("/")
def create_supplier_endpoint(
    name: str = Form(...),
    contact_email: str = Form(...),
    contact_number: str = Form(...),
    session: Session = Depends(get_session),
):
    create_supplier(
        session, name=name, contact_email=contact_email, contact_number=contact_number
    )
    return RedirectResponse(url="/suppliers/", status_code=303)


@router.get("/{supplier_id}/edit")
def edit_supplier_page(
    supplier_id: int, request: Request, session: Session = Depends(get_session)
):
    supplier = get_supplier(session, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return templates.TemplateResponse(
        request, "suppliers/edit.html", {"supplier": supplier}
    )


# step 1 of edit: shows an old-vs-new diff, doesn't save anything yet
@router.post("/{supplier_id}/edit")
def review_supplier_edit(
    supplier_id: int,
    request: Request,
    name: str = Form(...),
    contact_email: str = Form(...),
    contact_number: str = Form(...),
    session: Session = Depends(get_session),
):
    old = get_supplier(session, supplier_id)
    if old is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    new = {
        "name": name,
        "contact_email": contact_email,
        "contact_number": contact_number,
    }
    return templates.TemplateResponse(
        request,
        "suppliers/edit_confirm.html",
        {"supplier_id": supplier_id, "old": old, "new": new},
    )


# step 2 of edit: user confirmed the diff, actually save it now
@router.post("/{supplier_id}/edit/confirm")
def confirm_supplier_edit(
    supplier_id: int,
    name: str = Form(...),
    contact_email: str = Form(...),
    contact_number: str = Form(...),
    session: Session = Depends(get_session),
):
    update_supplier(
        session,
        supplier_id,
        name=name,
        contact_email=contact_email,
        contact_number=contact_number,
    )
    return RedirectResponse(url="/suppliers/", status_code=303)


@router.post("/{supplier_id}/remove")
def remove_supplier(supplier_id: int, session: Session = Depends(get_session)):
    archive_supplier(session, supplier_id)
    return RedirectResponse(url="/suppliers/", status_code=303)
