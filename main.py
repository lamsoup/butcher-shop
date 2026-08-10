from fastapi import FastAPI, Request

from routers import breakdown_events, deliveries, lots, products, suppliers
from templates import templates

app = FastAPI(title="Butcher Shop Inventory")

app.include_router(suppliers.router)
app.include_router(products.router)
app.include_router(deliveries.router)
app.include_router(lots.router)
app.include_router(breakdown_events.router)


# landing page, just links out to the other sections
@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {})
