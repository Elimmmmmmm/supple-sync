"""API 라우터 등록."""

from fastapi import APIRouter

from app.api.routes import (
    auth,
    ingredients,
    me,
    products,
    schedule,
    supplements,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(me.router, prefix="/me", tags=["me"])
api_router.include_router(ingredients.router, prefix="/ingredients", tags=["ingredients"])
api_router.include_router(products.router, prefix="/products", tags=["products"])
api_router.include_router(
    supplements.router, prefix="/me/supplements", tags=["supplements"]
)
api_router.include_router(schedule.router, prefix="/me", tags=["schedule"])
