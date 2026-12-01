"""Relaciona solicitudes cotidianas con los perfiles profesionales disponibles."""

import re
import unicodedata


SOLICITUDES_DE_EJEMPLO = (
    ("Se me dañó un tubo y está saliendo agua", "Plomero"),
    ("Tengo una fuga en la tubería del baño", "Plomero"),
    ("El grifo de la cocina gotea", "Plomero"),
    ("El lavaplatos está tapado", "Plomero"),
    ("El inodoro no descarga y el baño se inunda", "Plomero"),
    ("Necesito cambiar una llave o instalar un lavamanos", "Plomero"),
    ("Hay humedad porque una tubería está rota", "Plomero"),
    ("Necesito destapar el desagüe", "Plomero"),
    ("Necesito un plomero para una reparación de plomería", "Plomero"),
    ("No tengo luz y creo que se dañó un cable", "Electricista"),
    ("Necesito instalar una lámpara o revisar un interruptor", "Electricista"),
    ("Un enchufe o tomacorriente dejó de funcionar", "Electricista"),
    ("El breaker se dispara y se va la energía", "Electricista"),
    ("Quiero poner luces nuevas en mi casa", "Electricista"),
    ("Hay un cable pelado y necesito revisar la instalación", "Electricista"),
    ("Necesito reparar la electricidad de mi casa", "Electricista"),
    ("Mi computador no enciende y necesito soporte técnico", "Ingeniero de sistemas"),
    ("Mi portátil está lento y necesito arreglarlo", "Ingeniero de sistemas"),
    ("No funciona el wifi o la conexión a internet", "Ingeniero de sistemas"),
    ("Necesito configurar una impresora o una red", "Ingeniero de sistemas"),
    ("Quiero crear una página web o arreglar un programa", "Ingeniero de sistemas"),
    ("Necesito desarrollar un sitio web o una aplicación", "Ingeniero de sistemas"),
    ("Busco ayuda con tecnología y soporte técnico", "Ingeniero de sistemas"),
    ("Necesito mantenimiento de mi computador", "Ingeniero de sistemas"),
)

CATEGORIAS_PERFIL = {
    "plomeria": (
        "plomer", "fontaner", "tuber", "plumber", "gasfiter",
        "sanitari", "destap",
    ),
    "electricidad": (
        "electric", "electricist", "electr", "instalador electrico",
    ),
    "tecnologia": (
        "sistema", "software", "informatic", "tecnolog", "comput",
        "programador", "desarrollador", "soporte", "redes",
    ),
}
CATEGORIAS_SOLICITUD = {
    "plomeria": (
        "plomer", "fontaner", "tuber", "fuga", "grifo", "canilla",
        "llave", "lavamanos", "lavaplatos", "lavabo", "desague",
        "inodoro", "sanitario", "ducha", "caño", "gasfiter",
    ),
    "electricidad": (
        "electric", "luz", "cable", "enchufe", "tomacorriente",
        "interruptor", "bombillo", "lampara", "breaker", "disyuntor",
        "cortocircuito", "voltaje", "apagón", "energia",
    ),
    "tecnologia": (
        "tecnolog", "computador", "computadora", "portatil", "laptop",
        "ordenador", "pc", "impresora", "wifi", "internet", "router",
        "soporte", "asistencia tecnica", "computacion",
        "software", "programa", "web", "sistema", "aplicacion", "red",
    ),
    "hogar": ("hogar", "casa", "apartamento", "vivienda", "domicilio"),
}
SERVICIOS_DEL_HOGAR = {"plomeria", "electricidad"}
TERMINOS_BUSQUEDA_GENERAL = (
    "ayud", "servici", "repar", "arregl", "manten", "contrat",
    "instal", "profesional", "especialist", "problema", "solucion",
)
MIN_SIMILITUD = 0.25

_PALABRAS_VACIAS = {
    "a", "al", "de", "del", "el", "en", "es", "esta", "un", "una",
    "y", "la", "los", "las", "me", "mi", "se", "que", "necesito",
    "quiero", "tengo", "para", "por", "con", "no", "cocina", "servicio",
    "servicios", "busco", "ayuda",
}


def _normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


def _tokens(texto):
    return {
        palabra
        for palabra in re.findall(r"[a-z0-9]+", _normalizar(texto))
        if palabra not in _PALABRAS_VACIAS and len(palabra) > 2
    }


def _coincide_termino(texto, termino):
    termino = _normalizar(termino)
    palabras = re.findall(r"[a-z0-9]+", _normalizar(texto))
    if " " in termino:
        return termino in _normalizar(texto)
    return any(palabra.startswith(termino) for palabra in palabras)


def _similitud(solicitud, ejemplo):
    palabras_solicitud = _tokens(solicitud)
    palabras_ejemplo = _tokens(ejemplo)
    if not palabras_solicitud or not palabras_ejemplo:
        return 0
    coincidencias = palabras_solicitud & palabras_ejemplo
    return len(coincidencias) / len(palabras_solicitud | palabras_ejemplo)


def _categoria_perfil(perfil):
    profesion = perfil.get("profesion", "")
    for categoria, terminos in CATEGORIAS_PERFIL.items():
        if any(_coincide_termino(profesion, termino) for termino in terminos):
            return categoria
    return None


def _categorias_solicitud(solicitud):
    categorias = {
        categoria
        for categoria, terminos in CATEGORIAS_SOLICITUD.items()
        if categoria != "hogar"
        and any(_coincide_termino(solicitud, termino) for termino in terminos)
    }
    if not categorias and any(
        _coincide_termino(solicitud, termino)
        for termino in CATEGORIAS_SOLICITUD["hogar"]
    ):
        categorias.update(SERVICIOS_DEL_HOGAR)
    return categorias


def buscar_perfiles(solicitud, perfiles):
    """Devuelve perfiles pertinentes ordenados por similitud con la solicitud."""
    solicitud = str(solicitud or "").strip()
    categorias_solicitadas = _categorias_solicitud(solicitud)
    busqueda_general = (
        not categorias_solicitadas
        and any(
            _coincide_termino(solicitud, termino)
            for termino in TERMINOS_BUSQUEDA_GENERAL
        )
    )

    puntuaciones_categoria = {}
    for ejemplo, profesion in SOLICITUDES_DE_EJEMPLO:
        categoria = _categoria_perfil({"profesion": profesion})
        puntuacion = _similitud(solicitud, ejemplo)
        puntuaciones_categoria[categoria] = max(
            puntuaciones_categoria.get(categoria, 0),
            puntuacion,
        )

    resultados = []
    for perfil in perfiles:
        categoria = _categoria_perfil(perfil)
        puntuacion = puntuaciones_categoria.get(categoria, 0)
        texto_perfil = " ".join(
            str(perfil.get(campo, ""))
            for campo in ("nombre", "profesion", "descripcion")
        )
        puntuacion = max(puntuacion, _similitud(solicitud, texto_perfil))
        if categoria in categorias_solicitadas:
            puntuacion = max(puntuacion, 0.35)
        elif busqueda_general:
            puntuacion = max(puntuacion, MIN_SIMILITUD)
        if puntuacion >= MIN_SIMILITUD:
            resultados.append({**perfil, "match_score": round(puntuacion, 4)})

    return sorted(
        resultados,
        key=lambda perfil: perfil["match_score"],
        reverse=True,
    )
