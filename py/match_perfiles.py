"""Relaciona solicitudes cotidianas con los perfiles profesionales disponibles."""

import re
import unicodedata


SOLICITUDES_DE_EJEMPLO = (
    ("Se me dañó un tubo y está saliendo agua", "Plomero"),
    ("Tengo una fuga en la tubería del baño", "Plomero"),
    ("El grifo de la cocina gotea", "Plomero"),
    ("Necesito destapar el desagüe", "Plomero"),
    ("Necesito un plomero para una reparación de plomería", "Plomero"),
    ("No tengo luz y creo que se dañó un cable", "Electricista"),
    ("Necesito instalar una lámpara o revisar un interruptor", "Electricista"),
    ("Necesito reparar la electricidad de mi casa", "Electricista"),
    ("Mi computador no enciende y necesito soporte técnico", "Ingeniero de sistemas"),
    ("Quiero crear una página web o arreglar un programa", "Ingeniero de sistemas"),
    ("Busco ayuda con tecnología y soporte técnico", "Ingeniero de sistemas"),
)

CATEGORIAS_PERFIL = {
    "plomeria": ("plomer", "fontaner", "tuber", "plumber"),
    "electricidad": ("electric", "electricist"),
    "tecnologia": ("sistema", "software", "informatic", "tecnolog", "comput"),
}
MIN_SIMILITUD = 0.25

_PALABRAS_VACIAS = {
    "a", "al", "de", "del", "el", "en", "es", "esta", "un", "una",
    "y", "la", "los", "las", "me", "mi", "se", "que", "necesito",
    "quiero", "tengo", "para", "por", "con", "no", "cocina",
    "servicio", "servicios", "busco", "ayuda",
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


def _similitud(solicitud, ejemplo):
    palabras_solicitud = _tokens(solicitud)
    palabras_ejemplo = _tokens(ejemplo)
    if not palabras_solicitud or not palabras_ejemplo:
        return 0
    coincidencias = palabras_solicitud & palabras_ejemplo
    return len(coincidencias) / len(palabras_solicitud | palabras_ejemplo)


def _categoria_perfil(perfil):
    profesion = _normalizar(perfil.get("profesion", ""))
    for categoria, terminos in CATEGORIAS_PERFIL.items():
        if any(termino in profesion for termino in terminos):
            return categoria
    return None


def buscar_perfiles(solicitud, perfiles):
    """Devuelve perfiles pertinentes ordenados por similitud con la solicitud."""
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
            for campo in ("profesion", "descripcion")
        )
        puntuacion = max(puntuacion, _similitud(solicitud, texto_perfil))
        if puntuacion >= MIN_SIMILITUD:
            resultados.append({**perfil, "match_score": round(puntuacion, 4)})

    return sorted(
        resultados,
        key=lambda perfil: perfil["match_score"],
        reverse=True,
    )
