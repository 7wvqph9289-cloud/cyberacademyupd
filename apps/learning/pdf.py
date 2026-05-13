# apps/learning/pdf.py
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

def build_certificate_pdf(*, full_name: str, course_title: str, code: str, date_str: str) -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    c.setTitle("CyberAcademy Certificate")

    # Title
    c.setFont("Helvetica-Bold", 28)
    c.drawCentredString(w/2, h-140, "CERTIFICATE")

    c.setFont("Helvetica", 14)
    c.drawCentredString(w/2, h-180, "This certifies that")

    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(w/2, h-220, full_name)

    c.setFont("Helvetica", 14)
    c.drawCentredString(w/2, h-260, "has successfully completed the course")

    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(w/2, h-300, course_title)

    c.setFont("Helvetica", 12)
    c.drawString(60, 120, f"Issued: {date_str}")
    c.drawRightString(w-60, 120, f"Verification code: {code}")

    c.showPage()
    c.save()

    pdf = buf.getvalue()
    buf.close()
    return pdf
