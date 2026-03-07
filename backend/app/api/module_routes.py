"""
module_routes.py — Module Library API

Full CRUD for custom modules + listing built-in modules.
Custom modules persist to DB and register in the execution registry immediately.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db
from app.services.module_service import ModuleService
from app.schemas.module_schema import CustomModuleCreate, CustomModuleUpdate, CustomModuleResponse

router = APIRouter()


@router.get("/builtin")
async def list_builtin_modules():
    svc = ModuleService(None)
    return svc.get_builtin_modules()


@router.get("/custom", response_model=list[CustomModuleResponse])
async def list_custom_modules(db: AsyncSession = Depends(get_db)):
    svc = ModuleService(db)
    return await svc.list_custom_modules()


@router.post("/custom", response_model=CustomModuleResponse, status_code=201)
async def create_custom_module(payload: CustomModuleCreate, db: AsyncSession = Depends(get_db)):
    svc = ModuleService(db)
    return await svc.create_custom_module(payload)


@router.get("/custom/{module_id}", response_model=CustomModuleResponse)
async def get_custom_module(module_id: int, db: AsyncSession = Depends(get_db)):
    svc = ModuleService(db)
    module = await svc.get_custom_module(module_id)
    if not module:
        raise HTTPException(status_code=404, detail="Custom module not found")
    return module


@router.put("/custom/{module_id}", response_model=CustomModuleResponse)
async def update_custom_module(
    module_id: int, payload: CustomModuleCreate, db: AsyncSession = Depends(get_db)
):
    svc = ModuleService(db)
    module = await svc.update_custom_module(module_id, payload)
    if not module:
        raise HTTPException(status_code=404, detail="Custom module not found")
    return module


@router.delete("/custom/{module_id}", status_code=204)
async def delete_custom_module(module_id: int, db: AsyncSession = Depends(get_db)):
    svc = ModuleService(db)
    deleted = await svc.delete_custom_module(module_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Custom module not found")
