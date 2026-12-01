from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, Table
from reportlab.platypus import TableStyle


AZUL_OSCURO = colors.HexColor("#1a2e4f")
AZUL = colors.HexColor("#2962d9")
AZUL_CLARO = colors.HexColor("#edf3ff")
TEXTO = colors.HexColor("#202b3c")
TEXTO_SUAVE = colors.HexColor("#657286")
BORDE = colors.HexColor("#d9e0e9")
FONDO = colors.HexColor("#f8fafc")


def _formatear_precio(precio):
    try:
        valor = Decimal(str(precio))
    except (InvalidOperation, ValueError):
        raise ValueError("El precio del recibo no es válido.") from None
    if not valor.is_finite() or valor <= 0:
        raise ValueError("El precio del recibo no es válido.")
    entero = valor.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"COP {entero:,.0f}".replace(",", ".")


def _formatear_fecha(fecha):
    if not fecha:
        return "No especificada"
    texto = str(fecha)
    try:
        valor = datetime.fromisoformat(texto.replace("Z", "+00:00"))
    except ValueError:
        try:
            valor = datetime.strptime(texto, "%Y-%m-%d")
        except ValueError:
            return texto
    if valor.hour or valor.minute or valor.second:
        return valor.strftime("%d/%m/%Y %H:%M")
    return valor.strftime("%d/%m/%Y")


def _parrafo(valor, estilo):
    return Paragraph(escape(str(valor or "No especificado")), estilo)


def _estilo_tabla(tabla, encabezado=False):
    reglas = [
        ("GRID", (0, 0), (-1, -1), 0.45, BORDE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]
    if encabezado:
        reglas.extend([
            ("BACKGROUND", (0, 0), (-1, 0), AZUL_OSCURO),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FONDO]),
        ])
    else:
        reglas.extend([
            ("BACKGROUND", (0, 0), (0, -1), FONDO),
            ("BACKGROUND", (1, 0), (-1, -1), colors.white),
        ])
    tabla.setStyle(TableStyle(reglas))
    return tabla


def generar_pdf_recibo(datos, numero, servicio_completado=True):
    """Genera un recibo multipágina a partir de los datos del acuerdo."""
    hojas = getSampleStyleSheet()
    estilos = {
        "titulo": ParagraphStyle(
            "WorkNetTitle",
            parent=hojas["Title"],
            fontName="Helvetica-Bold",
            fontSize=19,
            leading=23,
            textColor=AZUL_OSCURO,
            spaceAfter=5,
        ),
        "seccion": ParagraphStyle(
            "WorkNetSection",
            parent=hojas["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            textColor=AZUL,
            spaceBefore=13,
            spaceAfter=6,
        ),
        "texto": ParagraphStyle(
            "WorkNetBody",
            parent=hojas["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=TEXTO,
        ),
        "etiqueta": ParagraphStyle(
            "WorkNetLabel",
            parent=hojas["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=TEXTO_SUAVE,
        ),
        "tabla": ParagraphStyle(
            "WorkNetTable",
            parent=hojas["BodyText"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=10,
            textColor=TEXTO,
        ),
        "tabla_cabecera": ParagraphStyle(
            "WorkNetTableHeader",
            parent=hojas["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=10,
            textColor=colors.white,
        ),
        "precio": ParagraphStyle(
            "WorkNetPrice",
            parent=hojas["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=AZUL_OSCURO,
        ),
        "nota": ParagraphStyle(
            "WorkNetNote",
            parent=hojas["BodyText"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=TEXTO_SUAVE,
        ),
    }

    def tabla_campos(filas, ancho_etiqueta=48 * mm):
        contenido = [
            [_parrafo(etiqueta, estilos["etiqueta"]),
             _parrafo(valor, estilos["texto"])]
            for etiqueta, valor in filas
        ]
        return _estilo_tabla(Table(
            contenido,
            colWidths=[ancho_etiqueta, 148 * mm - ancho_etiqueta],
            splitByRow=1,
            splitInRow=1,
        ))

    fecha_generacion = datetime.now().strftime("%d/%m/%Y")
    titulo = (
        "Recibo de servicio"
        if servicio_completado
        else "Recibo de acuerdo"
    )
    tipo_documento = (
        "CONSTANCIA DE SERVICIO COMPLETADO"
        if servicio_completado
        else "ACUERDO DE SERVICIO"
    )
    numero_servicio = f"#{numero}"
    nota = (
        "Este documento registra un acuerdo, no acredita pago ni reemplaza "
        "una factura."
        if servicio_completado
        else "Este documento registra las condiciones indicadas. Su "
        "generación no implica la aceptación de la otra parte."
    )
    story = [
        Paragraph(escape(titulo), estilos["titulo"]),
        Paragraph(
            escape(f"Número de servicio: {numero_servicio}"),
            estilos["texto"],
        ),
        Spacer(1, 7),
        Paragraph("Participantes", estilos["seccion"]),
    ]

    participantes = Table(
        [[
            _parrafo("CLIENTE", estilos["etiqueta"]),
            _parrafo("ESPECIALISTA", estilos["etiqueta"]),
        ], [
            _parrafo(datos.get("cliente"), estilos["texto"]),
            _parrafo(datos.get("especialista"), estilos["texto"]),
        ]],
        colWidths=[74 * mm, 74 * mm],
        splitByRow=1,
        splitInRow=1,
    )
    story.append(_estilo_tabla(participantes))
    story.extend([
        Paragraph("Servicio y condiciones acordadas", estilos["seccion"]),
        tabla_campos([
            ("Servicio", datos.get("servicio")),
            (
                "Alcance del servicio",
                datos.get("alcance", datos.get("descripcion")),
            ),
            ("Fecha", _formatear_fecha(datos.get("fecha"))),
            ("Lugar", datos.get("lugar", datos.get("direccion"))),
            ("Condiciones", datos.get("condiciones")),
        ]),
        Spacer(1, 8),
        _estilo_tabla(Table(
            [[
                _parrafo("PRECIO FINAL ACORDADO", estilos["etiqueta"]),
                _parrafo(_formatear_precio(datos.get("precio")), estilos["precio"]),
            ]],
            colWidths=[74 * mm, 74 * mm],
            splitByRow=1,
            splitInRow=1,
        )),
        Paragraph("Fechas del servicio", estilos["seccion"]),
        tabla_campos([
            ("Aceptación", _formatear_fecha(datos.get("fecha_aceptacion"))),
            (
                "Confirmación del cliente",
                _formatear_fecha(datos.get("fecha_confirmacion_cliente")),
            ),
            (
                "Confirmación del especialista",
                _formatear_fecha(
                    datos.get("fecha_confirmacion_especialista")
                ),
            ),
            (
                "Finalización",
                _formatear_fecha(datos.get("fecha_finalizacion")),
            ),
        ]),
        Paragraph("Resumen de la negociación", estilos["seccion"]),
    ])

    negociacion = datos.get("negociacion", [])
    filas_negociacion = [[
        _parrafo("RONDA", estilos["tabla_cabecera"]),
        _parrafo("TIPO", estilos["tabla_cabecera"]),
        _parrafo("AUTOR", estilos["tabla_cabecera"]),
        _parrafo("PRECIO", estilos["tabla_cabecera"]),
        _parrafo("FECHA", estilos["tabla_cabecera"]),
    ]]
    for propuesta in negociacion:
        if not isinstance(propuesta, dict):
            continue
        filas_negociacion.append([
            _parrafo(propuesta.get("ronda"), estilos["tabla"]),
            _parrafo(propuesta.get("tipo"), estilos["tabla"]),
            _parrafo(propuesta.get("autor_rol"), estilos["tabla"]),
            _parrafo(_formatear_precio(propuesta.get("precio")), estilos["tabla"]),
            _parrafo(
                _formatear_fecha(propuesta.get("fecha_creacion")),
                estilos["tabla"],
            ),
        ])
    if len(filas_negociacion) == 1:
        filas_negociacion.append([
            _parrafo("Sin propuestas registradas.", estilos["tabla"]),
            "", "", "", "",
        ])
    tabla_negociacion = LongTable(
        filas_negociacion,
        colWidths=[17 * mm, 29 * mm, 32 * mm, 31 * mm, 39 * mm],
        repeatRows=1,
        splitByRow=1,
        splitInRow=1,
    )
    story.extend([
        _estilo_tabla(tabla_negociacion, encabezado=True),
        Spacer(1, 12),
        _estilo_tabla(Table(
            [[_parrafo(nota, estilos["nota"])]],
            colWidths=[148 * mm],
            splitByRow=1,
            splitInRow=1,
        )),
    ])

    salida = BytesIO()
    documento = SimpleDocTemplate(
        salida,
        pagesize=A4,
        leftMargin=31 * mm,
        rightMargin=31 * mm,
        topMargin=38 * mm,
        bottomMargin=23 * mm,
        title=f"{titulo} {numero_servicio}",
        author="WorkNet",
        pageCompression=0,
    )

    def dibujar_encabezado_pie(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(AZUL_OSCURO)
        canvas.roundRect(
            doc.leftMargin,
            A4[1] - 29 * mm,
            A4[0] - doc.leftMargin - doc.rightMargin,
            15 * mm,
            2 * mm,
            fill=1,
            stroke=0,
        )
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 12)
        canvas.drawString(doc.leftMargin + 5 * mm, A4[1] - 23.5 * mm, "WorkNet")
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(
            A4[0] - doc.rightMargin - 5 * mm,
            A4[1] - 23 * mm,
            f"{tipo_documento}  |  {numero_servicio}",
        )
        canvas.setStrokeColor(BORDE)
        canvas.line(
            doc.leftMargin,
            17 * mm,
            A4[0] - doc.rightMargin,
            17 * mm,
        )
        canvas.setFillColor(TEXTO_SUAVE)
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(
            doc.leftMargin,
            12 * mm,
            f"Generado el {fecha_generacion} | WorkNet | {numero_servicio}",
        )
        canvas.drawRightString(
            A4[0] - doc.rightMargin,
            12 * mm,
            f"Página {doc.page}",
        )
        canvas.restoreState()

    documento.build(
        story,
        onFirstPage=dibujar_encabezado_pie,
        onLaterPages=dibujar_encabezado_pie,
    )
    return salida.getvalue()
