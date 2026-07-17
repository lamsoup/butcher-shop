from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from database import get_session
from services.suppliers import create_supplier, list_suppliers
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
