from fastapi import FastAPI, Request

from routers import deliveries, lots, products, suppliers
from templates import templates

app = FastAPI(title="Butcher Shop Inventory")

app.include_router(suppliers.router)
app.include_router(products.router)
app.include_router(deliveries.router)
app.include_router(lots.router)


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {})
