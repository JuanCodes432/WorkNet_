from .contrato_historial import fn_historial_contratos
from .contrato_modelo import Contrato


def fn_consultar_contrato(p_contrato_id):
    for contrato in fn_historial_contratos():
        if contrato.id == p_contrato_id:
            return contrato
    raise LookupError(f"No existe el contrato con id {p_contrato_id}")
