"""Helper centralizado para respuestas de error de la API.

Formato unificado:
{
  "status": <codigo_http>,
  "message": "texto legible",
  "errors": { "campo": ["detalle"] }   # opcional
}
"""

from flask import jsonify
from typing import Any, Dict, Optional


def api_error(status: int, message: str, errors: Optional[Any] = None):
    """Devuelve tupla Flask compatible con jsonify unificado.

    Si errors es None o vacío, la clave se omite.
    Acepta dict {campo: mensaje|lista} o lista de mensajes.
    """
    payload = {"status": status, "message": message}
    if errors:
        if isinstance(errors, dict):
            normalized = {}
            for k, v in errors.items():
                if isinstance(v, list):
                    normalized[k] = v
                else:
                    normalized[k] = [v]
            payload["errors"] = normalized
        elif isinstance(errors, list):
            payload["errors"] = errors
        else:
            # fallback: tratar como lista simple
            payload["errors"] = [errors]
    return jsonify(payload), status
