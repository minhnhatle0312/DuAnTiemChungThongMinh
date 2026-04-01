"""
inventory.py
-----------------
Module quản lý kho cho hệ thống SVMS Pro.

Bao gồm:
- Danh mục vật tư / vắc-xin (Item)
- Lô hàng (Batch)
- Tồn kho (Stock)
- Giao dịch kho (InventoryTransaction)
- Nhập kho / Xuất kho / Điều chỉnh kho
- Cảnh báo tồn kho thấp
- Tự động trừ kho khi tiêm chủng

Có thể tích hợp với:
- vaccination_service.py (trừ kho khi tiêm)
- billing_service.py (xuất kho khi bán lẻ)
- iot_coldchain.py (giám sát nhiệt độ tủ lạnh)
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime, date

# ============================================================
# 1. DATA CLASS CHO DANH MỤC KHO
# ============================================================


@dataclass
class Item:
    id: int
    name: str
    category: str  # "Vaccine", "Vật tư", "Sinh phẩm"
    unit: str  # "lọ", "hộp", "liều"
    min_stock: int = 0  # Ngưỡng cảnh báo tồn kho thấp


@dataclass
class Batch:
    batch_id: str
    item_id: int
    quantity: int
    expiry_date: date
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class InventoryTransaction:
    id: int
    item_id: int
    batch_id: Optional[str]
    quantity: int
    type: str  # "IMPORT", "EXPORT", "ADJUST"
    note: Optional[str]
    created_at: datetime = field(default_factory=datetime.utcnow)


# ============================================================
# 2. CLASS QUẢN LÝ KHO
# ============================================================


class InventoryManager:

    def __init__(self):
        self.items: Dict[int, Item] = {}
        self.batches: List[Batch] = []
        self.transactions: List[InventoryTransaction] = []
        self._transaction_id = 1

    # -------------------------------
    # Thêm vật tư / vắc-xin mới
    # -------------------------------
    def add_item(self, item: Item):
        if item.id in self.items:
            raise ValueError("Item đã tồn tại")
        self.items[item.id] = item

    # -------------------------------
    # Nhập kho
    # -------------------------------
    def import_stock(
        self,
        item_id: int,
        batch_id: str,
        quantity: int,
        expiry_date: date,
        note: Optional[str] = None,
    ):
        if item_id not in self.items:
            raise ValueError("Item không tồn tại")

        batch = Batch(
            batch_id=batch_id,
            item_id=item_id,
            quantity=quantity,
            expiry_date=expiry_date,
        )
        self.batches.append(batch)

        self._add_transaction(
            item_id=item_id,
            batch_id=batch_id,
            quantity=quantity,
            type="IMPORT",
            note=note,
        )

    # -------------------------------
    # Xuất kho (FIFO)
    # -------------------------------
    def export_stock(
        self,
        item_id: int,
        quantity: int,
        note: Optional[str] = None,
    ):
        if item_id not in self.items:
            raise ValueError("Item không tồn tại")

        remaining = quantity

        # FIFO: xuất theo lô có hạn sớm nhất
        self.batches.sort(key=lambda b: b.expiry_date)

        for batch in self.batches:
            if batch.item_id != item_id:
                continue

            if batch.quantity == 0:
                continue

            take = min(batch.quantity, remaining)
            batch.quantity -= take
            remaining -= take

            self._add_transaction(
                item_id=item_id,
                batch_id=batch.batch_id,
                quantity=-take,
                type="EXPORT",
                note=note,
            )

            if remaining == 0:
                break

        if remaining > 0:
            raise ValueError("Không đủ tồn kho để xuất")

    # -------------------------------
    # Điều chỉnh kho (tăng/giảm)
    # -------------------------------
    def adjust_stock(
        self,
        item_id: int,
        batch_id: str,
        quantity_change: int,
        note: Optional[str] = None,
    ):
        for batch in self.batches:
            if batch.batch_id == batch_id and batch.item_id == item_id:
                batch.quantity += quantity_change

                self._add_transaction(
                    item_id=item_id,
                    batch_id=batch_id,
                    quantity=quantity_change,
                    type="ADJUST",
                    note=note,
                )
                return

        raise ValueError("Không tìm thấy batch để điều chỉnh")

    # -------------------------------
    # Tính tồn kho tổng
    # -------------------------------
    def get_total_stock(self, item_id: int) -> int:
        return sum(b.quantity for b in self.batches if b.item_id == item_id)

    # -------------------------------
    # Lấy tồn kho theo từng lô
    # -------------------------------
    def get_stock_by_batch(self, item_id: int) -> List[Batch]:
        return [b for b in self.batches if b.item_id == item_id]

    # -------------------------------
    # Cảnh báo tồn kho thấp
    # -------------------------------
    def get_low_stock_items(self) -> List[Item]:
        low = []
        for item_id, item in self.items.items():
            if self.get_total_stock(item_id) <= item.min_stock:
                low.append(item)
        return low

    # -------------------------------
    # Cảnh báo lô sắp hết hạn
    # -------------------------------
    def get_expiring_batches(self, days: int = 30) -> List[Batch]:
        today = date.today()
        return [
            b
            for b in self.batches
            if (b.expiry_date - today).days <= days and b.quantity > 0
        ]

    # -------------------------------
    # Ghi giao dịch kho
    # -------------------------------
    def _add_transaction(
        self,
        item_id: int,
        batch_id: Optional[str],
        quantity: int,
        type: str,
        note: Optional[str],
    ):
        tx = InventoryTransaction(
            id=self._transaction_id,
            item_id=item_id,
            batch_id=batch_id,
            quantity=quantity,
            type=type,
            note=note,
        )
        self.transactions.append(tx)
        self._transaction_id += 1

    # -------------------------------
    # Lịch sử giao dịch
    # -------------------------------
    def get_transactions(
        self, item_id: Optional[int] = None
    ) -> List[InventoryTransaction]:
        if item_id:
            return [t for t in self.transactions if t.item_id == item_id]
        return self.transactions
