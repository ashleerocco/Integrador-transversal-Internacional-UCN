"""Regenera el manual descargable desde manual.md. Requiere ReportLab."""
from pathlib import Path
import re
import unicodedata
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate

ASSETS = Path(__file__).resolve().parent.parent / "assets"
CARPETA = ASSETS / "manual"
MORADO = colors.HexColor("#421668")
VIOLETA = colors.HexColor("#6D5CE8")
FUCSIA = colors.HexColor("#DB4ED2")
MENTA = colors.HexColor("#00DBAD")
TEXTO = colors.HexColor("#292039")
TENUE = colors.HexColor("#70647B")
ANCHO, ALTO = A4

TITULO = ParagraphStyle("titulo", fontName="Helvetica-Bold", fontSize=21, leading=26, textColor=MORADO, spaceAfter=10, keepWithNext=True)
SECCION = ParagraphStyle("seccion", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=MORADO, spaceBefore=15, spaceAfter=9, keepWithNext=True)
CUERPO = ParagraphStyle("cuerpo", fontName="Helvetica", fontSize=10.3, leading=15, textColor=TEXTO, spaceAfter=6, alignment=TA_LEFT, allowWidows=0, allowOrphans=0)
PASO = ParagraphStyle("paso", parent=CUERPO, leftIndent=17, firstLineIndent=-17, spaceAfter=6)
ITEM = ParagraphStyle("item", parent=CUERPO, leftIndent=14, firstLineIndent=-14, spaceAfter=5)
INDICE = ParagraphStyle("indice", fontName="Helvetica", fontSize=10.5, leading=16, textColor=MORADO, spaceAfter=7)
INTRO = ParagraphStyle("intro", parent=CUERPO, fontSize=11, leading=17, textColor=TENUE, spaceAfter=15)


def ancla(titulo):
    texto = unicodedata.normalize("NFKD", titulo.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", "-", re.sub(r"[^a-z0-9\s-]", "", texto).strip())


def formato(texto):
    texto = escape(texto)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)


def franja(canvas, x, y, ancho):
    for i, color in enumerate((VIOLETA, FUCSIA, colors.HexColor("#EC4D85"), colors.HexColor("#FFAD0C"), MENTA)):
        canvas.setFillColor(color)
        canvas.rect(x + ancho * i / 5, y, ancho / 5 + 0.5, 3.2 * mm, fill=1, stroke=0)


def portada(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(MORADO)
    canvas.rect(0, 0, ANCHO, ALTO, fill=1, stroke=0)
    canvas.drawImage(str(ASSETS / "logo_dri_blanco.png"), 22 * mm, ALTO - 62 * mm,
                     width=62 * mm, height=38 * mm, preserveAspectRatio=True, anchor="nw", mask="auto")
    # Las fotografías usan los mismos recursos que la pantalla de inicio.
    fotos = ["inicio-estudiantes.jpg", "inicio-campus.jpg", "inicio-cultura.jpg"]
    y, h, w = 35 * mm, 82 * mm, (ANCHO - 44 * mm) / 3
    for i, nombre in enumerate(fotos):
        canvas.saveState()
        x = 22 * mm + i * w
        recorte = canvas.beginPath()
        recorte.rect(x, y, w, h)
        canvas.clipPath(recorte, stroke=0)
        foto = ImageReader(str(ASSETS / nombre))
        iw, ih = foto.getSize()
        escala = max(w / iw, h / ih)
        canvas.drawImage(foto, x + (w - iw * escala) / 2, y + (h - ih * escala) / 2,
                         width=iw * escala, height=ih * escala)
        canvas.restoreState()
    franja(canvas, 22 * mm, 28 * mm, ANCHO - 44 * mm)
    canvas.setFillColor(colors.HexColor("#D5C4E9"))
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(22 * mm, ALTO - 91 * mm, "SECCIÓN DE IDIOMAS  |  INTERNACIONAL UCN")
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 35)
    canvas.drawString(22 * mm, ALTO - 119 * mm, "Manual de")
    canvas.drawString(22 * mm, ALTO - 136 * mm, "Usuario")
    canvas.setFillColor(colors.HexColor("#E9DCF5"))
    canvas.setFont("Helvetica", 13)
    canvas.drawString(22 * mm, ALTO - 151 * mm, "Plataforma de cursos de idiomas")
    canvas.setFont("Helvetica", 10)
    canvas.drawString(22 * mm, ALTO - 163 * mm, "Una guía para postulantes, docentes y coordinación")
    canvas.restoreState()


def pagina(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(MORADO)
    canvas.rect(0, ALTO - 14 * mm, ANCHO, 14 * mm, stroke=0, fill=1)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(colors.white)
    canvas.drawString(20 * mm, ALTO - 9 * mm, "INTERNACIONAL UCN")
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(ANCHO - 20 * mm, ALTO - 9 * mm, "MANUAL DE USUARIO")
    franja(canvas, 20 * mm, 17 * mm, ANCHO - 40 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(TENUE)
    canvas.drawString(20 * mm, 11 * mm, "Sección de Idiomas  |  Internacional UCN")
    canvas.drawRightString(ANCHO - 20 * mm, 11 * mm, str(doc.page - 1))
    canvas.restoreState()


def generar():
    lineas = (CARPETA / "manual.md").read_text(encoding="utf-8").splitlines()
    titulos = [x[3:] for x in lineas if x.startswith("## ") and x != "## Índice"]
    doc = SimpleDocTemplate(str(CARPETA / "manual_usuario.pdf"), pagesize=A4,
                            leftMargin=21 * mm, rightMargin=21 * mm, topMargin=24 * mm,
                            bottomMargin=25 * mm, title="Manual de Usuario - Internacional UCN",
                            author="Internacional UCN")
    elementos = [PageBreak(), Paragraph("Índice de contenidos", TITULO),
                 Paragraph("Selecciona un tema para ir directamente a sus instrucciones.", INTRO)]
    for numero, titulo in enumerate(titulos, 1):
        elementos.append(Paragraph(f'<font color="#6D5CE8"><b>{numero:02d}</b></font> &nbsp; '
                                   f'<link href="#{ancla(titulo)}" color="#421668">{escape(titulo)}</link>', INDICE))
    elementos.append(PageBreak())
    en_indice = True
    for linea in lineas:
        linea = linea.strip()
        if linea.startswith("## "):
            titulo = linea[3:]
            if titulo == "Índice":
                continue
            en_indice = False
            elementos.append(Paragraph(f'<a name="{ancla(titulo)}"/>{formato(titulo)}', SECCION))
        elif linea and not en_indice:
            estilo = PASO if re.match(r"\d+\. ", linea) else ITEM if linea.startswith("- ") else CUERPO
            if linea.startswith("- "):
                linea = "• " + linea[2:]
            elementos.append(Paragraph(formato(linea), estilo))
    doc.build(elementos, onFirstPage=portada, onLaterPages=pagina)


if __name__ == "__main__":
    generar()
