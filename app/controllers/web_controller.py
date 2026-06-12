"""Controlador web — renderiza páginas HTML con Flask + Jinja2."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.exceptions import NotFoundException, ValidationException
from app.repositories.prediction_repository import PredictionRepository
from app.services.match_service import MatchService
from app.services.prediction_service import PredictionService

web_bp = Blueprint("web", __name__)

_match_svc = MatchService()
_pred_svc = PredictionService()
_pred_repo = PredictionRepository()


# ── Página principal ──────────────────────────────────────────────────────────

@web_bp.get("/")
def index():
    """Inicio: estadísticas generales + partidos de la fase final."""
    all_matches = _match_svc.get_all_matches()
    all_preds = _pred_svc.get_all_predictions()

    teams = {m.home_team for m in all_matches} | {m.away_team for m in all_matches}
    groups = sorted({m.group_name for m in all_matches if m.group_name})
    finals = [m for m in all_matches if m.stage in ("Final", "Semi-finals", "Third Place", "Quarter-finals")]

    return render_template(
        "index.html",
        finals=finals,
        groups=groups,
        stats={
            "total_matches": len(all_matches),
            "finished": sum(1 for m in all_matches if m.status == "FINISHED"),
            "total_predictions": len(all_preds),
            "teams": len(teams),
        },
    )


# ── Listado de partidos ───────────────────────────────────────────────────────

@web_bp.get("/partidos")
def list_matches():
    """Listado completo de partidos con filtros por fase, equipo y grupo."""
    stage = request.args.get("fase", "").strip()
    team = request.args.get("equipo", "").strip()
    group = request.args.get("grupo", "").strip()

    if stage:
        matches = _match_svc.get_matches_by_stage(stage)
    elif team:
        matches = _match_svc.get_matches_by_team(team)
    elif group:
        all_m = _match_svc.get_all_matches()
        matches = [m for m in all_m if m.group_name == group]
    else:
        matches = _match_svc.get_all_matches()

    all_matches = _match_svc.get_all_matches()
    stages = sorted({m.stage for m in all_matches if m.stage})
    groups = sorted({m.group_name for m in all_matches if m.group_name})

    return render_template(
        "matches.html",
        matches=matches,
        stages=stages,
        groups=groups,
        current_stage=stage,
        current_team=team,
        current_group=group,
    )


# ── Detalle de partido ────────────────────────────────────────────────────────

@web_bp.get("/partidos/<int:match_id>")
def match_detail(match_id: int):
    """Detalle de un partido con formulario de predicción y lista de predicciones."""
    try:
        match = _match_svc.get_match_by_id(match_id)
    except NotFoundException:
        flash("Partido no encontrado.", "error")
        return redirect(url_for("web.list_matches"))

    predictions = _pred_svc.get_predictions_by_match(match_id)
    stats = _pred_svc.get_match_stats(match_id)

    return render_template(
        "match_detail.html",
        match=match,
        predictions=predictions,
        stats=stats,
    )


# ── Crear predicción (POST desde formulario HTML) ─────────────────────────────

@web_bp.post("/partidos/<int:match_id>/predecir")
def create_prediction(match_id: int):
    """Procesa el formulario de predicción y redirige de vuelta al partido."""
    try:
        data = {
            "match_id": match_id,
            "predicted_winner": request.form.get("predicted_winner", ""),
            "home_score_prediction": request.form.get("home_score", 0),
            "away_score_prediction": request.form.get("away_score", 0),
            "user_name": request.form.get("user_name") or None,
            "notes": request.form.get("notes") or None,
        }
        _pred_svc.create_prediction(data)
        flash("¡Predicción registrada exitosamente! 🎯", "success")
    except (NotFoundException, ValidationException) as exc:
        flash(f"Error: {exc.message}", "error")

    return redirect(url_for("web.match_detail", match_id=match_id))


# ── Listado de predicciones ───────────────────────────────────────────────────

@web_bp.get("/predicciones")
def list_predictions():
    """Listado de todas las predicciones con filtro por usuario."""
    user = request.args.get("usuario", "").strip()

    if user:
        predictions = _pred_svc.get_predictions_by_user(user)
    else:
        predictions = _pred_svc.get_all_predictions()

    home_count = sum(1 for p in predictions if p.predicted_winner == "home")
    away_count = sum(1 for p in predictions if p.predicted_winner == "away")
    draw_count = sum(1 for p in predictions if p.predicted_winner == "draw")

    return render_template(
        "predictions.html",
        predictions=predictions,
        current_user=user,
        home_count=home_count,
        away_count=away_count,
        draw_count=draw_count,
    )


# ── Eliminar predicción (POST desde botón HTML) ───────────────────────────────

@web_bp.post("/predicciones/<int:prediction_id>/eliminar")
def delete_prediction(prediction_id: int):
    """Elimina una predicción y redirige a la página anterior."""
    referrer = request.referrer or url_for("web.list_predictions")
    try:
        _pred_svc.delete_prediction(prediction_id)
        flash("Predicción eliminada.", "success")
    except NotFoundException:
        flash("Predicción no encontrada.", "error")
    return redirect(referrer)
