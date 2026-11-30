from datetime import datetime
from io import BytesIO
import textwrap


ANCHO_PAGINA = 595
ALTO_PAGINA = 842
MARGEN = 48
ANCHO_CONTENIDO = ANCHO_PAGINA - MARGEN * 2
INICIO_CUERPO = 670
LIMITE_CUERPO = 72

AZUL_OSCURO = "0.10 0.18 0.31"
AZUL = "0.16 0.39 0.88"
AZUL_CLARO = "0.92 0.95 1"
TEXTO = "0.12 0.17 0.24"
TEXTO_SUAVE = "0.40 0.45 0.53"
BORDE = "0.87 0.90 0.94"
FONDO = "0.98 0.985 0.99"
BLANCO = "1 1 1"


def _texto_pdf(texto):
    return texto.encode("cp1252", errors="replace").replace(
        b"\\", b"\\\\"
    ).replace(b"(", b"\\(").replace(b")", b"\\)")


def _dibujar_texto(x, y, texto, fuente="F1", tamano=10, color=TEXTO):
    comando = (
        f"BT /{fuente} {tamano} Tf {color} rg "
        f"1 0 0 1 {x} {y} Tm (".encode("ascii")
        + _texto_pdf(str(texto))
        + b") Tj ET"
    )
    return comando


def _dibujar_rectangulo(x, y, ancho, alto, relleno, borde=None):
    comandos = [
        f"q {relleno} rg {x} {y} {ancho} {alto} re f Q".encode("ascii")
    ]
    if borde:
        comandos.append(
            f"q {borde} RG 0.7 w {x} {y} {ancho} {alto} re S Q".encode("ascii")
        )
    return comandos


def _dibujar_linea(x1, y1, x2, y2, color=BORDE, ancho=0.7):
    return (
        f"q {color} RG {ancho} w {x1} {y1} m {x2} {y2} l S Q"
    ).encode("ascii")


def _envolver(texto, ancho):
    contenido = str(texto).strip() if texto else "No especificado"
    if not contenido:
        contenido = "No especificado"
    return textwrap.wrap(
        contenido,
        width=ancho,
        break_long_words=True,
        break_on_hyphens=False,
    )


def _fecha_servicio(texto):
    if not texto:
        return "No especificado"
    try:
        return datetime.strptime(texto, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return texto


def generar_pdf_recibo(datos, numero, servicio_completado=True):
    """Construye un PDF para un acuerdo o un servicio completado."""
    paginas = []
    operaciones = []
    y = INICIO_CUERPO
    fecha_elaboracion = datetime.now().strftime("%d/%m/%Y")
    precio = f"{datos['precio']:,.0f}".replace(",", ".")
    tipo_documento = (
        "CONSTANCIA DE SERVICIO COMPLETADO"
        if servicio_completado
        else "ACUERDO DE SERVICIO"
    )
    titulo_recibo = (
        "Recibo de servicio" if servicio_completado else "Recibo de acuerdo"
    )

    def comenzar_pagina():
        nonlocal operaciones, y
        if operaciones:
            paginas.append(operaciones)

        x_tipo = max(
            250,
            ANCHO_PAGINA - MARGEN - int(len(tipo_documento) * 4.5),
        )
        operaciones = _dibujar_rectangulo(
            MARGEN,
            752,
            ANCHO_CONTENIDO,
            52,
            AZUL_OSCURO,
        )
        operaciones.extend([
            _dibujar_texto(64, 773, "WORKNET", "F2", 16, BLANCO),
            _dibujar_texto(x_tipo, 773, tipo_documento, "F2", 8, BLANCO),
            _dibujar_texto(
                MARGEN,
                720,
                titulo_recibo,
                "F2",
                20,
                AZUL_OSCURO,
            ),
            _dibujar_texto(
                MARGEN,
                699,
                f"Fecha de emisión: {fecha_elaboracion}",
                "F1",
                9,
                TEXTO_SUAVE,
            ),
        ])
        operaciones.extend(
            _dibujar_rectangulo(420, 699, 127, 28, AZUL_CLARO)
        )
        operaciones.append(
            _dibujar_texto(432, 709, f"REC-{numero}", "F2", 10, AZUL)
        )
        operaciones.append(
            _dibujar_linea(MARGEN, 684, ANCHO_PAGINA - MARGEN, 684)
        )
        y = INICIO_CUERPO

    def asegurar_espacio(alto):
        if y - alto < LIMITE_CUERPO:
            comenzar_pagina()

    def dibujar_seccion(titulo):
        nonlocal y
        asegurar_espacio(96)
        operaciones.append(_dibujar_texto(
            MARGEN,
            y,
            titulo.upper(),
            "F2",
            9,
            AZUL,
        ))
        y -= 8
        operaciones.append(_dibujar_linea(
            MARGEN,
            y,
            ANCHO_PAGINA - MARGEN,
            y,
            BORDE,
            0.6,
        ))
        y -= 15

    def dibujar_tarjeta(etiqueta, valor, ancho_caracteres=90):
        nonlocal y
        lineas = _envolver(valor, ancho_caracteres)
        continuacion = False
        while lineas:
            lineas_disponibles = int(
                (y - LIMITE_CUERPO - 43) // 13
            ) + 1
            if lineas_disponibles < 1:
                comenzar_pagina()
                continue

            cantidad = min(len(lineas), lineas_disponibles)
            bloque = lineas[:cantidad]
            lineas = lineas[cantidad:]
            alto = 43 + 13 * (cantidad - 1)
            operaciones.extend(_dibujar_rectangulo(
                MARGEN,
                y - alto,
                ANCHO_CONTENIDO,
                alto,
                FONDO,
                BORDE,
            ))
            operaciones.extend(_dibujar_rectangulo(
                MARGEN,
                y - alto,
                3,
                alto,
                AZUL,
            ))
            nombre_etiqueta = (
                f"{etiqueta} (continuación)" if continuacion else etiqueta
            )
            operaciones.append(_dibujar_texto(
                MARGEN + 14,
                y - 14,
                nombre_etiqueta.upper(),
                "F2",
                8,
                AZUL,
            ))
            for indice, linea in enumerate(bloque):
                operaciones.append(_dibujar_texto(
                    MARGEN + 14,
                    y - 30 - 13 * indice,
                    linea,
                    "F1",
                    10,
                    TEXTO,
                ))
            y -= alto + 8
            continuacion = True

    def dibujar_par(etiqueta_izquierda, valor_izquierda,
                    etiqueta_derecha, valor_derecha):
        nonlocal y
        ancho_tarjeta = (ANCHO_CONTENIDO - 14) // 2
        lineas_izquierda = _envolver(valor_izquierda, 40)
        lineas_derecha = _envolver(valor_derecha, 40)
        cantidad = max(len(lineas_izquierda), len(lineas_derecha))
        alto = 43 + 13 * (cantidad - 1)
        asegurar_espacio(alto + 8)

        for indice, (etiqueta, lineas) in enumerate((
            (etiqueta_izquierda, lineas_izquierda),
            (etiqueta_derecha, lineas_derecha),
        )):
            x = MARGEN + indice * (ancho_tarjeta + 14)
            operaciones.extend(_dibujar_rectangulo(
                x,
                y - alto,
                ancho_tarjeta,
                alto,
                FONDO,
                BORDE,
            ))
            operaciones.extend(_dibujar_rectangulo(
                x,
                y - alto,
                3,
                alto,
                AZUL,
            ))
            operaciones.append(_dibujar_texto(
                x + 13,
                y - 14,
                etiqueta.upper(),
                "F2",
                8,
                AZUL,
            ))
            for fila, linea in enumerate(lineas):
                operaciones.append(_dibujar_texto(
                    x + 13,
                    y - 30 - 13 * fila,
                    linea,
                    "F1",
                    10,
                    TEXTO,
                ))
        y -= alto + 8

    def dibujar_precio():
        nonlocal y
        alto = 62
        asegurar_espacio(alto + 8)
        operaciones.extend(_dibujar_rectangulo(
            MARGEN,
            y - alto,
            ANCHO_CONTENIDO,
            alto,
            AZUL_CLARO,
        ))
        operaciones.append(_dibujar_texto(
            MARGEN + 16,
            y - 20,
            "TOTAL ACORDADO",
            "F2",
            8,
            AZUL,
        ))
        operaciones.append(_dibujar_texto(
            MARGEN + 16,
            y - 45,
            f"COP {precio}",
            "F2",
            18,
            AZUL_OSCURO,
        ))
        y -= alto + 8

    def dibujar_nota():
        nonlocal y
        aviso = (
            "Este documento no es comprobante de pago ni factura. Registra "
            "un servicio marcado como completado en WorkNet. Los datos "
            "corresponden al acuerdo registrado por las partes."
            if servicio_completado
            else "Este documento no es comprobante de pago. Registra las "
            "condiciones indicadas para el servicio. Su generación no implica "
            "la aceptación de la otra parte."
        )
        lineas = _envolver(aviso, 92)
        alto = 36 + 12 * len(lineas)
        asegurar_espacio(alto + 8)
        operaciones.extend(_dibujar_rectangulo(
            MARGEN,
            y - alto,
            ANCHO_CONTENIDO,
            alto,
            AZUL_CLARO,
        ))
        operaciones.append(_dibujar_texto(
            MARGEN + 14,
            y - 15,
            "INFORMACIÓN IMPORTANTE",
            "F2",
            8,
            AZUL,
        ))
        for indice, linea in enumerate(lineas):
            operaciones.append(_dibujar_texto(
                MARGEN + 14,
                y - 29 - 12 * indice,
                linea,
                "F1",
                8,
                TEXTO_SUAVE,
            ))
        y -= alto + 8

    comenzar_pagina()
    dibujar_seccion("Participantes")
    dibujar_par(
        "Cliente",
        datos["cliente"],
        "Profesional",
        datos["especialista"],
    )

    dibujar_seccion("Servicio acordado")
    dibujar_tarjeta("Nombre del servicio", datos["servicio"])

    dibujar_seccion("Detalles del servicio")
    dibujar_tarjeta("Alcance del servicio", datos.get("alcance"))
    dibujar_par(
        "Fecha del servicio",
        _fecha_servicio(datos.get("fecha")),
        "Hora de inicio",
        datos.get("hora"),
    )
    dibujar_tarjeta("Lugar del servicio", datos.get("direccion"))

    dibujar_seccion("Precio y condiciones")
    dibujar_precio()
    dibujar_tarjeta("Condiciones acordadas", datos.get("condiciones"))
    dibujar_nota()

    if operaciones:
        paginas.append(operaciones)

    for indice, pagina in enumerate(paginas, start=1):
        pagina.append(_dibujar_linea(
            MARGEN,
            52,
            ANCHO_PAGINA - MARGEN,
            52,
        ))
        pagina.append(_dibujar_texto(
            MARGEN,
            35,
            f"WorkNet | REC-{numero}",
            "F1",
            8,
            TEXTO_SUAVE,
        ))
        pagina.append(_dibujar_texto(
            ANCHO_PAGINA - MARGEN - 60,
            35,
            f"Página {indice} de {len(paginas)}",
            "F1",
            8,
            TEXTO_SUAVE,
        ))

    objetos = [b"", b"", b"", b""]
    ids_paginas = []

    for elementos in paginas:
        contenido = b"\n".join(elementos)
        id_contenido = len(objetos) + 1
        objetos.append(
            f"<< /Length {len(contenido)} >>\nstream\n".encode("ascii")
            + contenido
            + b"\nendstream"
        )
        id_pagina = len(objetos) + 1
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox "
            f"[0 0 {ANCHO_PAGINA} {ALTO_PAGINA}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
            f"/Contents {id_contenido} 0 R >>".encode("ascii")
        )
        ids_paginas.append(id_pagina)

    objetos[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objetos[1] = (
        f"<< /Type /Pages /Kids "
        f"[{' '.join(f'{id_pagina} 0 R' for id_pagina in ids_paginas)}] "
        f"/Count {len(ids_paginas)} >>".encode("ascii")
    )
    objetos[2] = (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>"
    )
    objetos[3] = (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
        b"/Encoding /WinAnsiEncoding >>"
    )

    salida = BytesIO()
    salida.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for numero_objeto, objeto in enumerate(objetos, start=1):
        offsets.append(salida.tell())
        salida.write(f"{numero_objeto} 0 obj\n".encode("ascii"))
        salida.write(objeto)
        salida.write(b"\nendobj\n")

    inicio_xref = salida.tell()
    salida.write(f"xref\n0 {len(objetos) + 1}\n".encode("ascii"))
    salida.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        salida.write(f"{offset:010d} 00000 n \n".encode("ascii"))
    salida.write(
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\n"
        f"startxref\n{inicio_xref}\n%%EOF".encode("ascii")
    )
    return salida.getvalue()
