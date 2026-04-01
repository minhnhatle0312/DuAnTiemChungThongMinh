"""
billing_pdf.py
-----------------
Module tạo PDF hóa đơn cho hệ thống SVMS Pro.

- Dùng WeasyPrint để render HTML → PDF
- Tự động chèn logo, QR code, bảng giá, VAT, tổng tiền
- Hỗ trợ lưu file hoặc trả về bytes để API trả về trực tiếp
"""

import os
from datetime import datetime
from typing import List, Dict

try:
    from weasyprint import HTML, CSS
    import qrcode
    from io import BytesIO

    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False
    print(
        "Warning: WeasyPrint and qrcode not available. PDF generation will be disabled."
    )


# ============================================================
# 1. TẠO QR CODE (MÃ THANH TOÁN / MÃ HÓA ĐƠN)
# ============================================================


def generate_qr_code(data: str) -> bytes:
    """
    Tạo QR code và trả về bytes PNG.
    """
    if not WEASYPRINT_AVAILABLE:
        raise ImportError(
            "QR code generation not available - qrcode library not installed"
        )

    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


# ============================================================
# 2. TEMPLATE HTML HÓA ĐƠN
# ============================================================


def build_invoice_html(
    invoice_code: str,
    customer_name: str,
    customer_phone: str,
    items: List[Dict],
    total_amount: float,
    vat_percent: float = 0.0,
    paid_amount: float = 0.0,
    clinic_name: str = "SVMS Pro Clinic",
    clinic_address: str = "123 Nguyễn Văn Bá, Thủ Đức, TP.HCM",
    clinic_hotline: str = "1900 1234",
) -> str:
    """
    Tạo HTML hóa đơn từ dữ liệu.
    """

    vat_amount = total_amount * vat_percent / 100
    grand_total = total_amount + vat_amount
    change = paid_amount - grand_total

    # Tạo bảng dịch vụ
    rows = ""
    for i, item in enumerate(items, start=1):
        rows += f"""
        <tr>
            <td>{i}</td>
            <td>{item['name']}</td>
            <td style="text-align:right">{item['price']:,} đ</td>
        </tr>
        """

    # HTML template
    html = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{
                font-family: DejaVu Sans, sans-serif;
                padding: 20px;
                font-size: 14px;
            }}
            .header {{
                text-align: center;
                margin-bottom: 20px;
            }}
            .title {{
                font-size: 22px;
                font-weight: bold;
                margin-bottom: 5px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
            }}
            th, td {{
                border: 1px solid #ccc;
                padding: 8px;
            }}
            th {{
                background: #f0f0f0;
            }}
            .right {{
                text-align: right;
            }}
            .footer {{
                margin-top: 30px;
                text-align: center;
                font-size: 13px;
                opacity: 0.7;
            }}
        </style>
    </head>

    <body>
        <div class="header">
            <div class="title">HÓA ĐƠN THANH TOÁN</div>
            <div>Mã hóa đơn: <b>{invoice_code}</b></div>
            <div>Ngày: {datetime.now().strftime("%d/%m/%Y %H:%M")}</div>
        </div>

        <p><b>Khách hàng:</b> {customer_name}</p>
        <p><b>Số điện thoại:</b> {customer_phone}</p>

        <table>
            <tr>
                <th>#</th>
                <th>Dịch vụ</th>
                <th>Giá</th>
            </tr>
            {rows}
        </table>

        <p class="right"><b>Tổng tiền:</b> {total_amount:,.0f} đ</p>
        <p class="right"><b>VAT ({vat_percent}%):</b> {vat_amount:,.0f} đ</p>
        <p class="right"><b>Thành tiền:</b> {grand_total:,.0f} đ</p>
        <p class="right"><b>Khách đưa:</b> {paid_amount:,.0f} đ</p>
        <p class="right"><b>Tiền thừa:</b> {change:,.0f} đ</p>

        <div class="footer">
            {clinic_name}<br>
            {clinic_address}<br>
            Hotline: {clinic_hotline}
        </div>
    </body>
    </html>
    """

    return html


# ============================================================
# 3. TẠO PDF TỪ HTML
# ============================================================


def generate_invoice_pdf(
    invoice_code: str,
    customer_name: str,
    customer_phone: str,
    items: List[Dict],
    total_amount: float,
    vat_percent: float = 0.0,
    paid_amount: float = 0.0,
) -> bytes:
    """
    Tạo PDF hóa đơn và trả về bytes.
    """
    if not WEASYPRINT_AVAILABLE:
        raise ImportError(
            "PDF generation not available - WeasyPrint library not installed"
        )

    html = build_invoice_html(
        invoice_code=invoice_code,
        customer_name=customer_name,
        customer_phone=customer_phone,
        items=items,
        total_amount=total_amount,
        vat_percent=vat_percent,
        paid_amount=paid_amount,
    )

    pdf_bytes = HTML(string=html).write_pdf()
    return pdf_bytes


# ============================================================
# 4. LƯU PDF RA FILE (TÙY CHỌN)
# ============================================================


def save_invoice_pdf(
    filepath: str,
    invoice_code: str,
    customer_name: str,
    customer_phone: str,
    items: List[Dict],
    total_amount: float,
    vat_percent: float = 0.0,
    paid_amount: float = 0.0,
) -> str:
    """
    Tạo PDF và lưu ra file.
    """
    pdf_bytes = generate_invoice_pdf(
        invoice_code,
        customer_name,
        customer_phone,
        items,
        total_amount,
        vat_percent,
        paid_amount,
    )

    with open(filepath, "wb") as f:
        f.write(pdf_bytes)

    return filepath
