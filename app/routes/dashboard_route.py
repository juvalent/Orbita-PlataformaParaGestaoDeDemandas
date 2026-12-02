from flask import Blueprint, request
from flask_jwt_extended import verify_jwt_in_request

from app.controllers import dashboard_controller

bp_dashboard = Blueprint("dashboard", __name__, url_prefix="/api/v1/dashboard")


@bp_dashboard.before_request
def exigir_token():
    if request.method == "OPTIONS":
        return None
    verify_jwt_in_request()


bp_dashboard.add_url_rule("/resumo", view_func=dashboard_controller.resumo, methods=["GET"])
