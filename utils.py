import os
from datetime import datetime
import pandas as pd
from fpdf import FPDF

EXPORT_DIR = 'exports'
os.makedirs(EXPORT_DIR, exist_ok=True)

# ------------------- Экспорт в Excel -------------------
def export_requests_to_excel(requests):
    data = []
    for r in requests:
        data.append({
            'ID': r.id,
            'Title': r.title,
            'Description': r.description,
            'Status': r.status,
            'Author': r.author.username if r.author else '',
            'Email': r.author.email if r.author else '',
            'Date': r.date_created.strftime('%Y-%m-%d %H:%M')
        })
    df = pd.DataFrame(data)
    filename = f"requests_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.xlsx"
    path = os.path.join(EXPORT_DIR, filename)
    # Новый синтаксис pandas - убираем encoding
    df.to_excel(path, index=False)
    return path

# ------------------- Экспорт в PDF -------------------
def export_requests_to_pdf(requests):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Добавляем шрифты для кириллицы
    pdf.add_font('DejaVu', '', 'DejaVuSans.ttf', uni=True)
    pdf.add_font('DejaVu', 'B', 'DejaVuSans-Bold.ttf', uni=True)
    pdf.set_font("DejaVu", size=12)

    pdf.cell(0, 10, "Экспорт заявок", ln=True, align='C')
    pdf.ln(5)

    max_width = 180  # фиксированная ширина для multi_cell

    for r in requests:
        pdf.set_font("DejaVu", 'B', 11)
        pdf.multi_cell(max_width, 7, f"ID: {r.id}  |  Title: {r.title}")
        pdf.set_font("DejaVu", size=10)

        author_text = f"Author: {r.author.username if r.author else ''}\n<{r.author.email if r.author else ''}>"
        pdf.multi_cell(max_width, 6, author_text)

        pdf.multi_cell(max_width, 6, f"Date: {r.date_created.strftime('%Y-%m-%d %H:%M')}")
        pdf.multi_cell(max_width, 6, f"Status: {r.status}")
        pdf.multi_cell(max_width, 6, f"Description: {r.description}")
        pdf.ln(4)

    filename = f"requests_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.pdf"
    path = os.path.join(EXPORT_DIR, filename)
    pdf.output(path)
    return path
