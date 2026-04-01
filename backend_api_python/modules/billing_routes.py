"""
billing_routes.py
-----------------
API routes cho quản lý hóa đơn và thanh toán (Billing CRUD).

Endpoints:
- GET /invoices - List invoices
- GET /invoices/{id} - Get invoice details
- POST /invoices - Create new invoice
- PUT /invoices/{id} - Update invoice
- DELETE /invoices/{id} - Delete invoice
- POST /invoices/{id}/pay - Process payment
- POST /invoices/{id}/cancel - Cancel invoice
- GET /invoices/{id}/pdf - Generate PDF
- GET /invoices/stats - Get billing statistics
- POST /invoices/{id}/items - Add invoice item
- PUT /invoices/{id}/items/{item_id} - Update invoice item
- DELETE /invoices/{id}/items/{item_id} - Delete invoice item
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime, date
from typing import List, Optional

from db_config import get_db
from models import Invoice, InvoiceItem, Patient, Appointment

router = APIRouter()


# Pydantic Schemas
class InvoiceItemBase(BaseModel):
    item_name: str
    item_type: str  # "vaccine", "consultation", "service"
    quantity: int = 1
    unit_price: float
    description: Optional[str] = None


class InvoiceItemCreate(InvoiceItemBase):
    pass


class InvoiceItemUpdate(BaseModel):
    item_name: Optional[str] = None
    item_type: Optional[str] = None
    quantity: Optional[int] = None
    unit_price: Optional[float] = None
    description: Optional[str] = None


class InvoiceItemResponse(InvoiceItemBase):
    id: int
    total_price: float

    class Config:
        from_attributes = True


class InvoiceBase(BaseModel):
    appointment_id: Optional[int] = None
    patient_id: int
    discount_amount: float = 0.0
    payment_method: Optional[str] = None
    due_date: Optional[datetime] = None
    notes: Optional[str] = None


class InvoiceCreate(InvoiceBase):
    items: List[InvoiceItemCreate]


class InvoiceUpdate(BaseModel):
    discount_amount: Optional[float] = None
    status: Optional[str] = None
    payment_method: Optional[str] = None
    due_date: Optional[datetime] = None
    notes: Optional[str] = None


class InvoiceResponse(InvoiceBase):
    id: int
    invoice_number: str
    total_amount: float
    paid_amount: float
    status: str
    issued_at: str
    paid_at: Optional[str]
    created_at: str
    updated_at: str
    patient_name: Optional[str] = None
    items: List[InvoiceItemResponse] = []

    class Config:
        from_attributes = True


class PaymentRequest(BaseModel):
    amount: float
    payment_method: str
    notes: Optional[str] = None


# Helper Functions
def generate_invoice_number(db: Session) -> str:
    """Generate unique invoice number"""
    today = date.today()
    year = today.year

    # Get the last invoice number for this year
    last_invoice = (
        db.query(Invoice)
        .filter(Invoice.invoice_number.like(f"INV-{year}-%"))
        .order_by(Invoice.id.desc())
        .first()
    )

    if last_invoice:
        try:
            num = int(last_invoice.invoice_number.split("-")[-1]) + 1
        except (ValueError, IndexError):
            num = 1
    else:
        num = 1

    return f"INV-{year}-{num:04d}"


def calculate_total_amount(
    items: List[InvoiceItemCreate], discount: float = 0.0
) -> float:
    """Calculate total amount from items"""
    subtotal = sum(item.quantity * item.unit_price for item in items)
    return max(0, subtotal - discount)


# CRUD Endpoints for Invoices
@router.get("/invoices", response_model=List[InvoiceResponse])
def list_invoices(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    patient_id: Optional[int] = None,
    status: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    """List invoices with filtering"""
    query = db.query(Invoice).join(Patient)

    if patient_id:
        query = query.filter(Invoice.patient_id == patient_id)
    if status:
        query = query.filter(Invoice.status == status)
    if start_date:
        query = query.filter(Invoice.issued_at >= start_date)
    if end_date:
        query = query.filter(Invoice.issued_at <= end_date)

    query = query.order_by(Invoice.issued_at.desc())

    total = query.count()
    invoices = query.offset((page - 1) * limit).limit(limit).all()

    # Add patient names and items
    result = []
    for invoice in invoices:
        invoice_dict = invoice.__dict__.copy()
        invoice_dict["patient_name"] = (
            invoice.patient.full_name if invoice.patient else None
        )
        invoice_dict["items"] = invoice.items
        result.append(InvoiceResponse(**invoice_dict))

    return result


@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """Get invoice by ID"""
    invoice = db.query(Invoice).join(Patient).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    invoice_dict = invoice.__dict__.copy()
    invoice_dict["patient_name"] = (
        invoice.patient.full_name if invoice.patient else None
    )
    invoice_dict["items"] = invoice.items
    return InvoiceResponse(**invoice_dict)


@router.post("/invoices", response_model=InvoiceResponse)
def create_invoice(invoice: InvoiceCreate, db: Session = Depends(get_db)):
    """Create new invoice"""
    # Validate patient exists
    patient = db.query(Patient).filter(Patient.id == invoice.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Validate appointment if provided
    if invoice.appointment_id:
        appointment = (
            db.query(Appointment)
            .filter(Appointment.id == invoice.appointment_id)
            .first()
        )
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")

    # Generate invoice number
    invoice_number = generate_invoice_number(db)

    # Calculate total amount
    total_amount = calculate_total_amount(invoice.items, invoice.discount_amount)

    # Create invoice
    db_invoice = Invoice(
        invoice_number=invoice_number,
        appointment_id=invoice.appointment_id,
        patient_id=invoice.patient_id,
        total_amount=total_amount,
        discount_amount=invoice.discount_amount,
        payment_method=invoice.payment_method,
        due_date=invoice.due_date,
        notes=invoice.notes,
    )

    db.add(db_invoice)
    db.flush()  # Get invoice ID

    # Create invoice items
    for item in invoice.items:
        total_price = item.quantity * item.unit_price
        db_item = InvoiceItem(
            invoice_id=db_invoice.id,
            item_name=item.item_name,
            item_type=item.item_type,
            quantity=item.quantity,
            unit_price=item.unit_price,
            total_price=total_price,
            description=item.description,
        )
        db.add(db_item)

    db.commit()
    db.refresh(db_invoice)

    # Add patient name and items to response
    invoice_dict = db_invoice.__dict__.copy()
    invoice_dict["patient_name"] = patient.full_name
    invoice_dict["items"] = db_invoice.items
    return InvoiceResponse(**invoice_dict)


@router.put("/invoices/{invoice_id}", response_model=InvoiceResponse)
def update_invoice(
    invoice_id: int, invoice_update: InvoiceUpdate, db: Session = Depends(get_db)
):
    """Update invoice"""
    db_invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not db_invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    # Don't allow updates to paid/cancelled invoices
    if db_invoice.status in ["paid", "cancelled"]:
        raise HTTPException(
            status_code=400, detail="Cannot update paid or cancelled invoice"
        )

    for field, value in invoice_update.dict(exclude_unset=True).items():
        setattr(db_invoice, field, value)

    # Recalculate total if discount changed
    if invoice_update.discount_amount is not None:
        items_total = sum(item.total_price for item in db_invoice.items)
        db_invoice.total_amount = max(0, items_total - invoice_update.discount_amount)

    db.commit()
    db.refresh(db_invoice)

    # Add patient name and items to response
    patient = db.query(Patient).filter(Patient.id == db_invoice.patient_id).first()
    invoice_dict = db_invoice.__dict__.copy()
    invoice_dict["patient_name"] = patient.full_name if patient else None
    invoice_dict["items"] = db_invoice.items
    return InvoiceResponse(**invoice_dict)


@router.delete("/invoices/{invoice_id}")
def delete_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """Delete invoice"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    # Don't allow deletion of paid invoices
    if invoice.status == "paid":
        raise HTTPException(status_code=400, detail="Cannot delete paid invoice")

    db.delete(invoice)
    db.commit()
    return {"message": "Invoice deleted successfully"}


# Payment Endpoints
@router.post("/invoices/{invoice_id}/pay")
def process_payment(
    invoice_id: int, payment: PaymentRequest, db: Session = Depends(get_db)
):
    """Process payment for invoice"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if invoice.status == "paid":
        raise HTTPException(status_code=400, detail="Invoice is already paid")

    if invoice.status == "cancelled":
        raise HTTPException(status_code=400, detail="Cannot pay cancelled invoice")

    # Update payment
    invoice.paid_amount += payment.amount
    invoice.payment_method = payment.payment_method

    # Check if fully paid
    if invoice.paid_amount >= invoice.total_amount:
        invoice.status = "paid"
        invoice.paid_at = datetime.utcnow()

    db.commit()
    return {"message": "Payment processed successfully", "status": invoice.status}


@router.post("/invoices/{invoice_id}/cancel")
def cancel_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """Cancel invoice"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if invoice.status == "paid":
        raise HTTPException(status_code=400, detail="Cannot cancel paid invoice")

    invoice.status = "cancelled"
    db.commit()
    return {"message": "Invoice cancelled successfully"}


# Invoice Items Management
@router.post("/invoices/{invoice_id}/items", response_model=InvoiceItemResponse)
def add_invoice_item(
    invoice_id: int, item: InvoiceItemCreate, db: Session = Depends(get_db)
):
    """Add item to invoice"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if invoice.status in ["paid", "cancelled"]:
        raise HTTPException(
            status_code=400, detail="Cannot modify paid or cancelled invoice"
        )

    total_price = item.quantity * item.unit_price
    db_item = InvoiceItem(
        invoice_id=invoice_id,
        item_name=item.item_name,
        item_type=item.item_type,
        quantity=item.quantity,
        unit_price=item.unit_price,
        total_price=total_price,
        description=item.description,
    )

    db.add(db_item)

    # Update invoice total
    invoice.total_amount += total_price

    db.commit()
    db.refresh(db_item)
    return InvoiceItemResponse(**db_item.__dict__)


@router.put(
    "/invoices/{invoice_id}/items/{item_id}", response_model=InvoiceItemResponse
)
def update_invoice_item(
    invoice_id: int,
    item_id: int,
    item_update: InvoiceItemUpdate,
    db: Session = Depends(get_db),
):
    """Update invoice item"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if invoice.status in ["paid", "cancelled"]:
        raise HTTPException(
            status_code=400, detail="Cannot modify paid or cancelled invoice"
        )

    item = (
        db.query(InvoiceItem)
        .filter(InvoiceItem.id == item_id, InvoiceItem.invoice_id == invoice_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Invoice item not found")

    old_total = item.total_price

    for field, value in item_update.dict(exclude_unset=True).items():
        setattr(item, field, value)

    # Recalculate total price
    if item_update.quantity is not None or item_update.unit_price is not None:
        item.total_price = item.quantity * item.unit_price

    # Update invoice total
    invoice.total_amount += item.total_price - old_total

    db.commit()
    db.refresh(item)
    return InvoiceItemResponse(**item.__dict__)


@router.delete("/invoices/{invoice_id}/items/{item_id}")
def delete_invoice_item(invoice_id: int, item_id: int, db: Session = Depends(get_db)):
    """Delete invoice item"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if invoice.status in ["paid", "cancelled"]:
        raise HTTPException(
            status_code=400, detail="Cannot modify paid or cancelled invoice"
        )

    item = (
        db.query(InvoiceItem)
        .filter(InvoiceItem.id == item_id, InvoiceItem.invoice_id == invoice_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Invoice item not found")

    # Update invoice total
    invoice.total_amount -= item.total_price

    db.delete(item)
    db.commit()
    return {"message": "Invoice item deleted successfully"}


# Statistics and Reports
@router.get("/invoices/stats")
def get_billing_stats(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    """Get billing statistics"""
    if not start_date:
        start_date = date.today().replace(day=1)  # First day of current month
    if not end_date:
        end_date = date.today()

    # Basic counts
    total_invoices = (
        db.query(Invoice)
        .filter(Invoice.issued_at >= start_date, Invoice.issued_at <= end_date)
        .count()
    )

    paid_invoices = (
        db.query(Invoice)
        .filter(
            Invoice.issued_at >= start_date,
            Invoice.issued_at <= end_date,
            Invoice.status == "paid",
        )
        .count()
    )

    pending_invoices = (
        db.query(Invoice)
        .filter(
            Invoice.issued_at >= start_date,
            Invoice.issued_at <= end_date,
            Invoice.status == "pending",
        )
        .count()
    )

    # Financial totals
    total_amount = (
        db.query(db.func.sum(Invoice.total_amount))
        .filter(Invoice.issued_at >= start_date, Invoice.issued_at <= end_date)
        .scalar()
        or 0
    )

    paid_amount = (
        db.query(db.func.sum(Invoice.paid_amount))
        .filter(
            Invoice.issued_at >= start_date,
            Invoice.issued_at <= end_date,
            Invoice.status == "paid",
        )
        .scalar()
        or 0
    )

    # Item type breakdown
    item_stats = (
        db.query(
            InvoiceItem.item_type,
            db.func.sum(InvoiceItem.total_price),
            db.func.count(InvoiceItem.id),
        )
        .join(Invoice)
        .filter(Invoice.issued_at >= start_date, Invoice.issued_at <= end_date)
        .group_by(InvoiceItem.item_type)
        .all()
    )

    item_breakdown = {}
    for item_type, amount, count in item_stats:
        item_breakdown[item_type] = {"total_amount": amount, "item_count": count}

    return {
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        },
        "invoices": {
            "total": total_invoices,
            "paid": paid_invoices,
            "pending": pending_invoices,
        },
        "financial": {
            "total_amount": total_amount,
            "paid_amount": paid_amount,
            "outstanding_amount": total_amount - paid_amount,
        },
        "item_breakdown": item_breakdown,
    }


@router.get("/invoices/{invoice_id}/pdf")
def generate_invoice_pdf(invoice_id: int, db: Session = Depends(get_db)):
    """Generate PDF for invoice (placeholder - would integrate with PDF library)"""
    invoice = db.query(Invoice).join(Patient).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    # This would integrate with a PDF generation library like ReportLab or WeasyPrint
    # For now, return a placeholder response
    return {
        "message": "PDF generation not yet implemented",
        "invoice_id": invoice_id,
        "invoice_number": invoice.invoice_number,
    }
