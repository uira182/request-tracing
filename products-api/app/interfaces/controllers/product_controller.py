from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.domain.services.product_service import ProductNotFoundError, ProductService
from app.infrastructure.cache.product_cache import ProductCache
from app.infrastructure.db.mongo_product_repository import MongoProductRepository
from app.infrastructure.security.auth_context import AuthContext
from app.infrastructure.security.token_validator import get_auth_context
from app.interfaces.dto.product_dto import ProductItem, ProductListResponse


router = APIRouter()


def get_product_service() -> ProductService:
    repo = MongoProductRepository()
    cache = ProductCache()
    return ProductService(repo, cache)


@router.get("/products", response_model=ProductListResponse)
def list_products(auth: AuthContext = Depends(get_auth_context)) -> ProductListResponse:
    service = get_product_service()
    products = service.list_products(tenant_id=auth.tenant_id, roles=auth.roles)
    items = [
        ProductItem(id=p.id, name=p.name, description=p.description)
        for p in products
    ]
    return ProductListResponse(items=items)


@router.get("/products/{product_id}/download")
def download_product(
    product_id: str,
    auth: AuthContext = Depends(get_auth_context),
) -> Response:
    service = get_product_service()
    try:
        product = service.get_product_for_download(
            product_id=product_id, tenant_id=auth.tenant_id, roles=auth.roles
        )
    except ProductNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    content = f"tenant_id={product.tenant_id}\nproduct_id={product.id}\nname={product.name}\n"
    filename = f"{product.name}.txt"
    return Response(
        content=content,
        media_type="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

