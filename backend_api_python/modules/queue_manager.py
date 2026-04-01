"""
queue_manager.py
-----------------
Module quản lý hàng đợi (Queue Engine) cho hệ thống SVMS Pro.

Hỗ trợ:
- Tạo queue theo phòng ban (SCREENING, VACCINATION, BILLING…)
- Thêm bệnh nhân vào queue
- Lấy bệnh nhân đầu tiên (FIFO)
- Chuyển bệnh nhân sang queue khác
- Xóa khỏi queue
- Lịch sử di chuyển queue
- Tự động cập nhật trạng thái Appointment
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime

from models import Appointment, AppointmentStatus
from sqlalchemy.orm import Session

# ============================================================
# 1. DATA CLASS CHO MỘT ITEM TRONG QUEUE
# ============================================================


@dataclass
class QueueItem:
    appointment_id: int
    patient_id: int
    patient_name: str
    vaccine_name: str
    created_at: datetime = field(default_factory=datetime.utcnow)


# ============================================================
# 2. QUEUE MANAGER
# ============================================================


class QueueManager:

    def __init__(self):
        # Mỗi queue là một danh sách FIFO
        self.queues: Dict[str, List[QueueItem]] = {
            "SCREENING": [],
            "VACCINATION": [],
            "BILLING": [],
        }

        # Lưu lịch sử di chuyển queue
        self.history: List[Dict] = []

    # -------------------------------
    # Thêm vào queue
    # -------------------------------
    def add_to_queue(
        self,
        queue_name: str,
        appointment: Appointment,
    ):
        if queue_name not in self.queues:
            raise ValueError("Queue không tồn tại")

        item = QueueItem(
            appointment_id=appointment.id,
            patient_id=appointment.patient_id,
            patient_name=appointment.patient.full_name,
            vaccine_name=appointment.vaccine_name,
        )

        self.queues[queue_name].append(item)

        self._add_history(
            appointment_id=appointment.id,
            from_queue=None,
            to_queue=queue_name,
            action="ADD",
        )

    # -------------------------------
    # Lấy bệnh nhân đầu tiên trong queue
    # -------------------------------
    def pop_next(self, queue_name: str) -> Optional[QueueItem]:
        if queue_name not in self.queues:
            raise ValueError("Queue không tồn tại")

        if not self.queues[queue_name]:
            return None

        item = self.queues[queue_name].pop(0)

        self._add_history(
            appointment_id=item.appointment_id,
            from_queue=queue_name,
            to_queue=None,
            action="POP",
        )

        return item

    # -------------------------------
    # Chuyển bệnh nhân sang queue khác
    # -------------------------------
    def move_to_queue(
        self,
        from_queue: str,
        to_queue: str,
        appointment_id: int,
    ):
        if from_queue not in self.queues or to_queue not in self.queues:
            raise ValueError("Queue không tồn tại")

        # Tìm item
        item = None
        for q in self.queues[from_queue]:
            if q.appointment_id == appointment_id:
                item = q
                break

        if not item:
            raise ValueError("Không tìm thấy bệnh nhân trong queue")

        # Xóa khỏi queue cũ
        self.queues[from_queue].remove(item)

        # Thêm vào queue mới
        self.queues[to_queue].append(item)

        self._add_history(
            appointment_id=appointment_id,
            from_queue=from_queue,
            to_queue=to_queue,
            action="MOVE",
        )

    # -------------------------------
    # Xóa khỏi queue
    # -------------------------------
    def remove_from_queue(self, queue_name: str, appointment_id: int):
        if queue_name not in self.queues:
            raise ValueError("Queue không tồn tại")

        for q in self.queues[queue_name]:
            if q.appointment_id == appointment_id:
                self.queues[queue_name].remove(q)
                self._add_history(
                    appointment_id=appointment_id,
                    from_queue=queue_name,
                    to_queue=None,
                    action="REMOVE",
                )
                return

        raise ValueError("Không tìm thấy bệnh nhân trong queue")

    # -------------------------------
    # Lấy danh sách queue
    # -------------------------------
    def get_queue(self, queue_name: str) -> List[QueueItem]:
        if queue_name not in self.queues:
            raise ValueError("Queue không tồn tại")
        return self.queues[queue_name]

    # -------------------------------
    # Lịch sử di chuyển queue
    # -------------------------------
    def _add_history(self, appointment_id, from_queue, to_queue, action):
        self.history.append(
            {
                "appointment_id": appointment_id,
                "from": from_queue,
                "to": to_queue,
                "action": action,
                "timestamp": datetime.utcnow(),
            }
        )

    def get_history(self):
        return self.history


# ============================================================
# 3. TÍCH HỢP VỚI DATABASE (APPOINTMENT)
# ============================================================


class QueueService:

    def __init__(self, queue_manager: QueueManager):
        self.qm = queue_manager

    # -------------------------------
    # Thêm lịch hẹn vào queue SCREENING
    # -------------------------------
    def enqueue_screening(self, db: Session, appointment_id: int):
        apt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        if not apt:
            raise ValueError("Không tìm thấy lịch hẹn")

        apt.status = AppointmentStatus.CONFIRMED
        db.commit()

        self.qm.add_to_queue("SCREENING", apt)

    # -------------------------------
    # Chuyển sang phòng tiêm
    # -------------------------------
    def move_to_vaccination(self, db: Session, appointment_id: int):
        apt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        if not apt:
            raise ValueError("Không tìm thấy lịch hẹn")

        apt.status = AppointmentStatus.ELIGIBLE
        db.commit()

        self.qm.move_to_queue("SCREENING", "VACCINATION", appointment_id)

    # -------------------------------
    # Hoàn tất tiêm → chuyển sang BILLING
    # -------------------------------
    def move_to_billing(self, db: Session, appointment_id: int):
        apt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        if not apt:
            raise ValueError("Không tìm thấy lịch hẹn")

        apt.status = AppointmentStatus.COMPLETED
        db.commit()

        self.qm.move_to_queue("VACCINATION", "BILLING", appointment_id)

    # -------------------------------
    # Xóa khỏi queue khi hoàn tất thanh toán
    # -------------------------------
    def finish_billing(self, appointment_id: int):
        self.qm.remove_from_queue("BILLING", appointment_id)
