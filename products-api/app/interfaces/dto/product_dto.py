from pydantic import BaseModel


class ProductItem(BaseModel):
    id: str
    name: str
    description: str


class ProductListResponse(BaseModel):
    items: list[ProductItem]

