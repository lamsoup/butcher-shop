from fastapi import FastAPI
from fastapi.templating import Jinja2Templates

from routers import deliveries, suppliers

app = FastAPI(title="Butcher Shop Inventory")

templates = Jinja2Templates(directory="templates")

app.include_router(suppliers.router)
app.include_router(deliveries.router)
