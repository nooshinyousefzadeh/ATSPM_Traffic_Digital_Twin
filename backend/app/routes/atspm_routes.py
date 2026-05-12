from flask import Blueprint, jsonify, request

from ..services.atspm_kpi_service import (
    build_intermediate_db,
    build_kpi,
    build_ranking,
    get_signal_phases,
)

atspm_bp = Blueprint("atspm", __name__, url_prefix="/api/atspm")


def _parse_phases(value: str):
    if not value:
        return []
    phases = []
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            phases.append(int(part))
        except ValueError:
            continue
    return phases


@atspm_bp.route("/phases/<signal_id>", methods=["GET"], strict_slashes=False)
def phases(signal_id: str):
    return jsonify({"signal_id": str(signal_id), "phases": get_signal_phases(signal_id)})


@atspm_bp.route("/kpi", methods=["GET"], strict_slashes=False)
def kpi():
    signal_id = request.args.get("signal_id")
    if not signal_id:
        return jsonify({"error": "Missing required parameter: signal_id"}), 400

    phases = _parse_phases(request.args.get("phases", ""))
    start_time = request.args.get("start_time")
    end_time = request.args.get("end_time")

    result = build_kpi(
        signal_id=signal_id,
        phases=phases,
        start_time=start_time,
        end_time=end_time,
    )
    if not result.get("has_data"):
        return jsonify(result)
    return jsonify(result)


@atspm_bp.route("/ranking", methods=["GET"], strict_slashes=False)
def ranking():
    start_time = request.args.get("start_time")
    end_time = request.args.get("end_time")
    county = request.args.get("county")
    top_k = request.args.get("top_k", default=20, type=int)

    result = build_ranking(
        start_time=start_time,
        end_time=end_time,
        county=county,
        top_k=top_k,
    )
    return jsonify(result)


@atspm_bp.route("/intermediate/rebuild", methods=["POST"], strict_slashes=False)
def rebuild_intermediate():
    result = build_intermediate_db(force_rebuild=True)
    status = 200 if result.get("ok") else 500
    return jsonify(result), status
