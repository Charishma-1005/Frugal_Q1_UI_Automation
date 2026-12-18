from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI()
PRODUCT = {"id": 1, "name": "Coastal tee", "price": "24.00"}


class Update(BaseModel):
    quantity: int = Field(strict=True, ge=1, le=99)


@app.get("/api/products")
def products() -> list[dict]:
    return [PRODUCT, {"id": 2, "name": "Trail cap", "price": "16.00"}]


@app.put("/api/cart/{product_id}")
def update(product_id: int, body: Update) -> dict:
    for product in products():
        if product["id"] == product_id:
            return {**product, "quantity": body.quantity}
    raise HTTPException(status_code=404, detail="Unknown item")


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))

