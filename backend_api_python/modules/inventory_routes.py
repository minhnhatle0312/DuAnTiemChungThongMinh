"""
inventory_routes.py
-----------------
API routes cho quản lý kho vắc xin và vật tư y tế (Inventory CRUD).

Endpoints:
- GET /items - List inventory items
- GET /items/{id} - Get item details
- POST /items - Create new item
- PUT /items/{id} - Update item
- DELETE /items/{id} - Delete item
- POST /items/{id}/import - Import stock batch
- POST /items/{id}/export - Export stock
- GET /items/{id}/stock - Get stock levels
- GET /alerts/low-stock - Low stock alerts
- GET /alerts/expiring - Expiring batches
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import date, datetime, timedelta
from typing import List, Optional

from db_config import get_db
from models import InventoryItem, InventoryBatch

router = APIRouter()


# Pydantic Schemas
class InventoryItemBase(BaseModel):
    name: str
    category: str
    unit: str
    description: Optional[str] = None
    min_stock: int = 0
    max_stock: Optional[int] = None


class InventoryItemCreate(InventoryItemBase):
    pass


class InventoryItemUpdate(InventoryItemBase):
    pass


class InventoryItemResponse(InventoryItemBase):
    id: int
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class StockImportRequest(BaseModel):
    batch_number: str
    quantity: int
    expiry_date: date
    manufacturer: Optional[str] = None
    unit_cost: Optional[float] = None
    supplier: Optional[str] = None


class StockExportRequest(BaseModel):
    quantity: int
    batch_number: Optional[str] = None  # Specific batch or auto-select


class InventoryBatchResponse(BaseModel):
    id: int
    batch_number: str
    manufacturer: Optional[str]
    expiry_date: str
    initial_quantity: int
    current_quantity: int
    unit_cost: Optional[float]
    supplier: Optional[str]
    imported_at: str

    class Config:
        from_attributes = True


# CRUD Endpoints for Items
@router.get("/items")
def list_inventory_items(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    category: Optional[str] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    """List inventory items with filtering"""
    try:
        query = db.query(InventoryItem)

        if active_only:
            query = query.filter(InventoryItem.is_active == True)
        if search:
            query = query.filter(InventoryItem.name.contains(search))
        if category:
            query = query.filter(InventoryItem.category == category)

        total = query.count()
        items = query.offset((page - 1) * limit).limit(limit).all()

        # Manually convert to dict to handle datetime serialization
        result = []
        for item in items:
            result.append({
                "id": item.id,
                "name": item.name,
                "category": item.category,
                "unit": item.unit,
                "description": item.description,
                "min_stock": item.min_stock,
                "max_stock": item.max_stock,
                "is_active": item.is_active,
                "created_at": item.created_at.isoformat() if item.created_at else None,
                "updated_at": item.updated_at.isoformat() if item.updated_at else None,
            })

        return {"total": total, "page": page, "limit": limit, "items": result}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise


@router.get("/items/{item_id}", response_model=InventoryItemResponse)
def get_inventory_item(item_id: int, db: Session = Depends(get_db)):
    """Get inventory item by ID"""
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    return item


@router.post("/items")
def create_inventory_item(item: InventoryItemCreate, db: Session = Depends(get_db)):
    """Create new inventory item"""
    # Check for duplicate name
    existing = db.query(InventoryItem).filter(InventoryItem.name == item.name).first()
    if existing:
        raise HTTPException(
            status_code=400, detail="Item with this name already exists"
        )

    db_item = InventoryItem(**item.dict())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return {
        "id": db_item.id,
        "name": db_item.name,
        "category": db_item.category,
        "unit": db_item.unit,
        "description": db_item.description,
        "min_stock": db_item.min_stock,
        "max_stock": db_item.max_stock,
        "is_active": db_item.is_active,
        "created_at": db_item.created_at.isoformat() if db_item.created_at else None,
        "updated_at": db_item.updated_at.isoformat() if db_item.updated_at else None,
    }


@router.put("/items/{item_id}", response_model=InventoryItemResponse)
def update_inventory_item(
    item_id: int, item: InventoryItemUpdate, db: Session = Depends(get_db)
):
    """Update inventory item"""
    db_item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    # Check for duplicate name
    if item.name != db_item.name:
        existing = (
            db.query(InventoryItem)
            .filter(InventoryItem.name == item.name, InventoryItem.id != item_id)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400, detail="Item with this name already exists"
            )

    for field, value in item.dict(exclude_unset=True).items():
        setattr(db_item, field, value)

    db.commit()
    db.refresh(db_item)
    return db_item


@router.delete("/items/{item_id}")
def delete_inventory_item(item_id: int, db: Session = Depends(get_db)):
    """Delete inventory item (soft delete)"""
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    # Check if item has active batches
    active_batches = (
        db.query(InventoryBatch)
        .filter(InventoryBatch.item_id == item_id, InventoryBatch.current_quantity > 0)
        .count()
    )

    if active_batches > 0:
        raise HTTPException(
            status_code=400, detail="Cannot delete item with active stock batches"
        )

    item.is_active = False
    db.commit()
    return {"message": "Item deactivated successfully"}


# Stock Management Endpoints
@router.post("/items/{item_id}/import")
def import_stock(
    item_id: int, import_data: StockImportRequest, db: Session = Depends(get_db)
):
    """Import stock batch for an item"""
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    # Check for duplicate batch number
    existing_batch = (
        db.query(InventoryBatch)
        .filter(
            InventoryBatch.item_id == item_id,
            InventoryBatch.batch_number == import_data.batch_number,
        )
        .first()
    )

    if existing_batch:
        raise HTTPException(
            status_code=400, detail="Batch number already exists for this item"
        )

    # Validate expiry date
    if import_data.expiry_date <= date.today():
        raise HTTPException(status_code=400, detail="Expiry date must be in the future")

    batch = InventoryBatch(
        item_id=item_id,
        batch_number=import_data.batch_number,
        manufacturer=import_data.manufacturer,
        expiry_date=import_data.expiry_date,
        initial_quantity=import_data.quantity,
        current_quantity=import_data.quantity,
        unit_cost=import_data.unit_cost,
        supplier=import_data.supplier,
    )

    db.add(batch)
    db.commit()
    db.refresh(batch)
    return {"message": "Stock imported successfully", "batch_id": batch.id}


@router.post("/items/{item_id}/export")
def export_stock(
    item_id: int, export_data: StockExportRequest, db: Session = Depends(get_db)
):
    """Export stock from inventory"""
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    total_stock = (
        db.query(InventoryBatch)
        .filter(InventoryBatch.item_id == item_id)
        .with_entities(db.func.sum(InventoryBatch.current_quantity))
        .scalar()
        or 0
    )

    if total_stock < export_data.quantity:
        raise HTTPException(status_code=400, detail="Insufficient stock")

    # Get batches ordered by expiry date (FIFO)
    batches = (
        db.query(InventoryBatch)
        .filter(InventoryBatch.item_id == item_id, InventoryBatch.current_quantity > 0)
        .order_by(InventoryBatch.expiry_date)
        .all()
    )

    remaining_to_export = export_data.quantity

    for batch in batches:
        if remaining_to_export <= 0:
            break

        if batch.current_quantity >= remaining_to_export:
            batch.current_quantity -= remaining_to_export
            remaining_to_export = 0
        else:
            remaining_to_export -= batch.current_quantity
            batch.current_quantity = 0

    db.commit()
    return {"message": "Stock exported successfully"}


@router.get("/items/{item_id}/stock")
def get_item_stock(item_id: int, db: Session = Depends(get_db)):
    """Get stock levels for an item"""
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    batches = db.query(InventoryBatch).filter(InventoryBatch.item_id == item_id).all()

    total_stock = sum(batch.current_quantity for batch in batches)

    return {
        "item_id": item_id,
        "item_name": item.name,
        "total_stock": total_stock,
        "min_stock": item.min_stock,
        "max_stock": item.max_stock,
        "is_low_stock": total_stock <= item.min_stock,
        "batches": batches,
    }


@router.get("/items/{item_id}/batches", response_model=List[InventoryBatchResponse])
def get_item_batches(item_id: int, db: Session = Depends(get_db)):
    """Get all batches for an item"""
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    batches = (
        db.query(InventoryBatch)
        .filter(InventoryBatch.item_id == item_id)
        .order_by(InventoryBatch.expiry_date)
        .all()
    )

    return batches


# Alert Endpoints
@router.get("/alerts/low-stock")
def get_low_stock_alerts(db: Session = Depends(get_db)):
    """Get items with low stock levels"""
    items = db.query(InventoryItem).filter(InventoryItem.is_active == True).all()

    low_stock_items = []
    for item in items:
        total_stock = (
            db.query(InventoryBatch)
            .filter(InventoryBatch.item_id == item.id)
            .with_entities(db.func.sum(InventoryBatch.current_quantity))
            .scalar()
            or 0
        )

        if total_stock <= item.min_stock:
            low_stock_items.append(
                {
                    "item_id": item.id,
                    "name": item.name,
                    "category": item.category,
                    "current_stock": total_stock,
                    "min_stock": item.min_stock,
                    "unit": item.unit,
                }
            )

    return {"low_stock_items": low_stock_items, "count": len(low_stock_items)}


@router.get("/alerts/expiring")
def get_expiring_batches(days: int = 30, db: Session = Depends(get_db)):
    """Get batches expiring within specified days"""
    expiry_date = date.today() + timedelta(days=days)

    expiring_batches = (
        db.query(InventoryBatch)
        .join(InventoryItem)
        .filter(
            InventoryBatch.expiry_date <= expiry_date,
            InventoryBatch.current_quantity > 0,
            InventoryItem.is_active == True,
        )
        .order_by(InventoryBatch.expiry_date)
        .all()
    )

    result = []
    for batch in expiring_batches:
        days_until_expiry = (batch.expiry_date - date.today()).days
        result.append(
            {
                "batch_id": batch.id,
                "item_id": batch.item_id,
                "item_name": batch.item.name,
                "batch_number": batch.batch_number,
                "expiry_date": batch.expiry_date.isoformat(),
                "days_until_expiry": days_until_expiry,
                "current_quantity": batch.current_quantity,
                "unit": batch.item.unit,
            }
        )

    return {"expiring_batches": result, "count": len(result)}


@router.get("/categories")
def get_categories(db: Session = Depends(get_db)):
    """Get all inventory categories"""
    categories = (
        db.query(InventoryItem.category)
        .filter(InventoryItem.is_active == True)
        .distinct()
        .all()
    )

    return {"categories": [cat[0] for cat in categories]}


@router.get("/stats")
def get_inventory_stats(db: Session = Depends(get_db)):
    """Get overall inventory statistics"""
    total_items = (
        db.query(InventoryItem).filter(InventoryItem.is_active == True).count()
    )

    total_batches = db.query(InventoryBatch).count()

    # Low stock items
    low_stock_count = 0
    items = db.query(InventoryItem).filter(InventoryItem.is_active == True).all()
    for item in items:
        total_stock = (
            db.query(InventoryBatch)
            .filter(InventoryBatch.item_id == item.id)
            .with_entities(db.func.sum(InventoryBatch.current_quantity))
            .scalar()
            or 0
        )
        if total_stock <= item.min_stock:
            low_stock_count += 1

    # Expiring batches (next 30 days)
    expiry_date = date.today() + timedelta(days=30)
    expiring_count = (
        db.query(InventoryBatch)
        .filter(
            InventoryBatch.expiry_date <= expiry_date,
            InventoryBatch.current_quantity > 0,
        )
        .count()
    )

    return {
        "total_items": total_items,
        "total_batches": total_batches,
        "low_stock_items": low_stock_count,
        "expiring_batches": expiring_count,
    }
