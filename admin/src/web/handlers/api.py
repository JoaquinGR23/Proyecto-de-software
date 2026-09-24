
from flask import Blueprint, jsonify
from src.core.database import db

# Todo lo que programes acá va a arrancar con /api/v1/...
api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

@api_bp.route('/status')
def status():
    # Un endpoint simple para verificar que la API responde
    return jsonify({"status": "ok", "message": "API de Gestión de Comidas activa"})
