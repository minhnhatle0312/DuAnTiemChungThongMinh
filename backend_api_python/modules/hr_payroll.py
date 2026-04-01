"""
hr_payroll.py
-----------------
Module tính lương cho hệ thống SVMS Pro.

Bao gồm:
- Tính lương cơ bản theo tháng
- Tính công thực tế
- Tính OT (150% / 200% / 300%)
- Tính phụ cấp (ăn ca, trách nhiệm, chuyên môn…)
- Tính thưởng / phạt
- Tính BHXH – BHYT – BHTN
- Tính thuế TNCN
- Tạo phiếu lương (Payroll Slip)
- Tạo bảng lương tổng hợp (Payroll Summary)

Có thể tích hợp với:
- hr_attendance.py (chấm công)
- hr_employee.py (hồ sơ nhân viên)
- billing_pdf.py (xuất phiếu lương PDF)
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime

# ============================================================
# 1. CẤU HÌNH MẶC ĐỊNH
# ============================================================

DEFAULT_WORKING_DAYS = 26  # Số ngày công chuẩn
DEFAULT_WORKING_HOURS = 8  # Số giờ làm chuẩn mỗi ngày

OT_RATE_150 = 1.5
OT_RATE_200 = 2.0
OT_RATE_300 = 3.0

SOCIAL_INSURANCE_RATE = 0.08  # BHXH 8%
HEALTH_INSURANCE_RATE = 0.015  # BHYT 1.5%
UNEMPLOYMENT_INSURANCE_RATE = 0.01  # BHTN 1%

PERSONAL_DEDUCTION = 11000000  # Giảm trừ bản thân
DEPENDENT_DEDUCTION = 4400000  # Giảm trừ người phụ thuộc


# ============================================================
# 2. DATA CLASS CHO PHIẾU LƯƠNG
# ============================================================


@dataclass
class PayrollItem:
    name: str
    amount: float


@dataclass
class PayrollSlip:
    employee_id: int
    employee_name: str
    month: str
    base_salary: float
    working_days: float
    ot_hours: Dict[str, float]
    allowances: List[PayrollItem] = field(default_factory=list)
    bonuses: List[PayrollItem] = field(default_factory=list)
    deductions: List[PayrollItem] = field(default_factory=list)
    insurance: Dict[str, float] = field(default_factory=dict)
    taxable_income: float = 0.0
    personal_income_tax: float = 0.0
    net_salary: float = 0.0


# ============================================================
# 3. CLASS TÍNH LƯƠNG
# ============================================================


class PayrollCalculator:

    def __init__(self, base_salary: float):
        self.base_salary = base_salary
        self.daily_salary = base_salary / DEFAULT_WORKING_DAYS
        self.hourly_salary = self.daily_salary / DEFAULT_WORKING_HOURS

    # -------------------------------
    # Tính lương theo ngày công
    # -------------------------------
    def calc_working_salary(self, working_days: float) -> float:
        return working_days * self.daily_salary

    # -------------------------------
    # Tính OT
    # -------------------------------
    def calc_ot_salary(self, ot_hours: Dict[str, float]) -> float:
        total = 0
        total += ot_hours.get("150", 0) * self.hourly_salary * OT_RATE_150
        total += ot_hours.get("200", 0) * self.hourly_salary * OT_RATE_200
        total += ot_hours.get("300", 0) * self.hourly_salary * OT_RATE_300
        return total

    # -------------------------------
    # Tính phụ cấp
    # -------------------------------
    def calc_allowances(self, allowances: List[PayrollItem]) -> float:
        return sum(a.amount for a in allowances)

    # -------------------------------
    # Tính thưởng
    # -------------------------------
    def calc_bonuses(self, bonuses: List[PayrollItem]) -> float:
        return sum(b.amount for b in bonuses)

    # -------------------------------
    # Tính khấu trừ
    # -------------------------------
    def calc_deductions(self, deductions: List[PayrollItem]) -> float:
        return sum(d.amount for d in deductions)

    # -------------------------------
    # Tính BHXH – BHYT – BHTN
    # -------------------------------
    def calc_insurance(self) -> Dict[str, float]:
        bhxh = self.base_salary * SOCIAL_INSURANCE_RATE
        bhyt = self.base_salary * HEALTH_INSURANCE_RATE
        bhtn = self.base_salary * UNEMPLOYMENT_INSURANCE_RATE
        return {"BHXH": bhxh, "BHYT": bhyt, "BHTN": bhtn, "TOTAL": bhxh + bhyt + bhtn}

    # -------------------------------
    # Tính thuế TNCN
    # -------------------------------
    def calc_personal_income_tax(
        self, gross_income: float, dependents: int = 0
    ) -> float:

        taxable = gross_income - PERSONAL_DEDUCTION - dependents * DEPENDENT_DEDUCTION

        if taxable <= 0:
            return 0

        # Thuế theo biểu lũy tiến
        if taxable <= 5000000:
            tax = taxable * 0.05
        elif taxable <= 10000000:
            tax = 250000 + (taxable - 5000000) * 0.1
        elif taxable <= 18000000:
            tax = 750000 + (taxable - 10000000) * 0.15
        else:
            tax = 1950000 + (taxable - 18000000) * 0.2

        return tax


# ============================================================
# 4. ENGINE TẠO PHIẾU LƯƠNG
# ============================================================


class PayrollEngine:

    def generate_slip(
        self,
        employee_id: int,
        employee_name: str,
        month: str,
        base_salary: float,
        working_days: float,
        ot_hours: Dict[str, float],
        allowances: List[PayrollItem],
        bonuses: List[PayrollItem],
        deductions: List[PayrollItem],
        dependents: int = 0,
    ) -> PayrollSlip:

        calc = PayrollCalculator(base_salary)

        salary_working = calc.calc_working_salary(working_days)
        salary_ot = calc.calc_ot_salary(ot_hours)
        total_allowances = calc.calc_allowances(allowances)
        total_bonuses = calc.calc_bonuses(bonuses)
        total_deductions = calc.calc_deductions(deductions)
        insurance = calc.calc_insurance()

        gross_income = salary_working + salary_ot + total_allowances + total_bonuses

        tax = calc.calc_personal_income_tax(
            gross_income=gross_income, dependents=dependents
        )

        net_salary = gross_income - insurance["TOTAL"] - total_deductions - tax

        slip = PayrollSlip(
            employee_id=employee_id,
            employee_name=employee_name,
            month=month,
            base_salary=base_salary,
            working_days=working_days,
            ot_hours=ot_hours,
            allowances=allowances,
            bonuses=bonuses,
            deductions=deductions,
            insurance=insurance,
            taxable_income=gross_income,
            personal_income_tax=tax,
            net_salary=net_salary,
        )

        return slip


# ============================================================
# 5. TẠO BẢNG LƯƠNG TỔNG HỢP
# ============================================================


class PayrollSummary:

    def __init__(self):
        self.slips: List[PayrollSlip] = []

    def add_slip(self, slip: PayrollSlip):
        self.slips.append(slip)

    def total_cost(self) -> float:
        return sum(s.net_salary for s in self.slips)

    def total_tax(self) -> float:
        return sum(s.personal_income_tax for s in self.slips)

    def total_insurance(self) -> float:
        return sum(s.insurance["TOTAL"] for s in self.slips)

    def export_summary(self) -> List[Dict]:
        return [
            {
                "employee_id": s.employee_id,
                "employee_name": s.employee_name,
                "net_salary": s.net_salary,
                "tax": s.personal_income_tax,
                "insurance": s.insurance["TOTAL"],
            }
            for s in self.slips
        ]
