"""CSV / PDF export helpers, kept separate from the UI code.

PDF export depends on the optional third-party 'reportlab' package. If it
is not installed, export_pdf raises ImportError with a clear message that
the UI layer turns into a friendly dialog instead of a crash.
"""

import csv

HEADERS = ["Roll No", "Name", "Email", "Gender", "Contact", "D.O.B", "Address", "Username"]


def export_csv(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        for row in rows:
            writer.writerow(row)


def export_pdf(rows, path):
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
    except ImportError as exc:
        raise ImportError(
            "PDF export requires the 'reportlab' package. Install it with:\n"
            "    pip install reportlab"
        ) from exc

    pdf = canvas.Canvas(path, pagesize=A4)
    w, h = A4
    y = h - 50

    pdf.setTitle("Student Records")
    x_positions = [20, 80, 150, 270, 320, 380, 440, 515]

    def draw_headers():
        nonlocal y
        pdf.setFont("Helvetica-Bold", 14)
        pdf.drawCentredString(w / 2, y, "Student Records")
        y -= 24
        pdf.setFont("Helvetica", 9)
        for i, hdr in enumerate(HEADERS):
            pdf.drawString(x_positions[i], y, hdr)
        y -= 16

    draw_headers()

    for row in rows:
        data = [str(v) if v is not None else "" for v in row]
        for i, val in enumerate(data):
            pdf.drawString(x_positions[i], y, val[:35])
        y -= 14
        if y < 40:
            pdf.showPage()
            y = h - 50
            draw_headers()

    pdf.save()
