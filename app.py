from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

# ----------------- Models -----------------
class Item(BaseModel):
    name: str
    price: float

# ----------------- Endpoints -----------------

# Home endpoint
@app.get("/")
def home():
    return {"message": "Welcome to the Sample API!"}

# Get an item by name
@app.get("/items/{item_name}")
def get_item(item_name: str):
    return {"item_name": item_name, "description": "This is a sample item."}

# Add an item (POST request)
@app.post("/items/")
def create_item(item: Item):
    return {"message": f"Item '{item.name}' with price {item.price} created successfully!"}
