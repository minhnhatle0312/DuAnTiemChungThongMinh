"""
smart_analyzer.py
-----------------
Bộ phân tích thông minh (AI Engine) cho hệ thống SVMS Pro.

Chức năng:
- Phân tích dữ liệu vận hành
- Phát hiện bất thường
- Gợi ý tối ưu
- Chuẩn bị cho AI/ML nâng cao
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any
from datetime import datetime, timedelta

# ============================================================
# 1. DATA STRUCTURE
# ============================================================


@dataclass
class AnalyzerAlert:
    level: str  # INFO / WARNING / CRITICAL
    message: str
    source: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AnalyzerSuggestion:
    title: str
    description: str
    priority: int  # 1 = cao nhất


@dataclass
class AnalyzerResult:
    alerts: List[AnalyzerAlert] = field(default_factory=list)
    suggestions: List[AnalyzerSuggestion] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)


# ============================================================
# 2. ANALYZER CON: QUEUE
# ============================================================


class QueueAnalyzer:

    def analyze(self, queues: Dict[str, list]) -> AnalyzerResult:
        result = AnalyzerResult()

        for queue_name, items in queues.items():
            length = len(items)
            result.metrics[f"queue_{queue_name}_length"] = length

            if length > 20:
                result.alerts.append(
                    AnalyzerAlert(
                        level="WARNING",
                        source="QueueAnalyzer",
                        message=f"Hàng đợi {queue_name} quá dài ({length} người)",
                    )
                )

                result.suggestions.append(
                    AnalyzerSuggestion(
                        title="Tăng nhân sự",
                        description=f"Cân nhắc tăng nhân sự cho khu vực {queue_name}",
                        priority=1,
                    )
                )

        return result


# ============================================================
# 3. ANALYZER CON: INVENTORY
# ============================================================


class InventoryAnalyzer:

    def analyze(self, inventory_manager) -> AnalyzerResult:
        result = AnalyzerResult()

        low_stock_items = inventory_manager.get_low_stock_items()
        expiring_batches = inventory_manager.get_expiring_batches(days=30)

        for item in low_stock_items:
            result.alerts.append(
                AnalyzerAlert(
                    level="CRITICAL",
                    source="InventoryAnalyzer",
                    message=f"Tồn kho thấp: {item.name}",
                )
            )

            result.suggestions.append(
                AnalyzerSuggestion(
                    title="Nhập kho gấp",
                    description=f"Cần nhập thêm {item.name}",
                    priority=1,
                )
            )

        for batch in expiring_batches:
            result.alerts.append(
                AnalyzerAlert(
                    level="WARNING",
                    source="InventoryAnalyzer",
                    message=f"Lô {batch.batch_id} sắp hết hạn ({batch.expiry_date})",
                )
            )

        result.metrics["low_stock_count"] = len(low_stock_items)
        result.metrics["expiring_batches_count"] = len(expiring_batches)

        return result


# ============================================================
# 4. ANALYZER CON: HR / PAYROLL
# ============================================================


class HRAnalyzer:

    def analyze(self, payroll_summary) -> AnalyzerResult:
        result = AnalyzerResult()

        total_cost = payroll_summary.total_cost()
        total_tax = payroll_summary.total_tax()

        result.metrics["total_salary_cost"] = total_cost
        result.metrics["total_tax"] = total_tax

        if total_cost > 1_000_000_000:
            result.alerts.append(
                AnalyzerAlert(
                    level="INFO",
                    source="HRAnalyzer",
                    message="Chi phí lương tháng này cao",
                )
            )

            result.suggestions.append(
                AnalyzerSuggestion(
                    title="Tối ưu ca làm",
                    description="Xem xét tối ưu ca làm hoặc OT",
                    priority=2,
                )
            )

        return result


# ============================================================
# 5. ANALYZER CON: SCHEDULING
# ============================================================


class SchedulingAnalyzer:

    def analyze(self, schedules: list) -> AnalyzerResult:
        result = AnalyzerResult()

        busy_slots = {}

        for s in schedules:
            key = f"{s.date} {s.slot.start}-{s.slot.end}"
            busy_slots[key] = busy_slots.get(key, 0) + 1

        for slot, count in busy_slots.items():
            if count > 5:
                result.alerts.append(
                    AnalyzerAlert(
                        level="WARNING",
                        source="SchedulingAnalyzer",
                        message=f"Khung giờ quá tải: {slot}",
                    )
                )

                result.suggestions.append(
                    AnalyzerSuggestion(
                        title="Giãn lịch",
                        description=f"Cân nhắc giãn lịch tại {slot}",
                        priority=2,
                    )
                )

        result.metrics["busy_slots"] = busy_slots
        return result


# ============================================================
# 6. SMART ANALYZER – ENGINE TRUNG TÂM
# ============================================================


class SmartAnalyzer:

    def __init__(self):
        self.queue_analyzer = QueueAnalyzer()
        self.inventory_analyzer = InventoryAnalyzer()
        self.hr_analyzer = HRAnalyzer()
        self.scheduling_analyzer = SchedulingAnalyzer()

    def run(
        self,
        queues=None,
        inventory_manager=None,
        payroll_summary=None,
        schedules=None,
    ) -> AnalyzerResult:

        final_result = AnalyzerResult()

        if queues:
            r = self.queue_analyzer.analyze(queues)
            final_result.alerts += r.alerts
            final_result.suggestions += r.suggestions
            final_result.metrics.update(r.metrics)

        if inventory_manager:
            r = self.inventory_analyzer.analyze(inventory_manager)
            final_result.alerts += r.alerts
            final_result.suggestions += r.suggestions
            final_result.metrics.update(r.metrics)

        if payroll_summary:
            r = self.hr_analyzer.analyze(payroll_summary)
            final_result.alerts += r.alerts
            final_result.suggestions += r.suggestions
            final_result.metrics.update(r.metrics)

        if schedules:
            r = self.scheduling_analyzer.analyze(schedules)
            final_result.alerts += r.alerts
            final_result.suggestions += r.suggestions
            final_result.metrics.update(r.metrics)

        return final_result
