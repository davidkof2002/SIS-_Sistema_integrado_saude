"""Rotas de acao do SIS.

Este modulo recebe submits de formularios, aplica validacao minima,
persiste dados e retorna redirects com flash messages.
"""

from flask import Blueprint, current_app, flash, g, redirect, request, url_for


api_bp = Blueprint("api", __name__)


def _get_db():
    """Atalho para acessar a instancia compartilhada do banco."""
    return current_app.config["db"]


def _login_response(location, user_id):
    """Cria um redirect e grava o cookie de autenticacao do usuario."""
    response = redirect(location)
    response.set_cookie("sis_user_id", str(user_id), max_age=60 * 60 * 24 * 30, httponly=True, samesite="Lax")
    return response


@api_bp.route("/api/auth/cadastro", methods=["POST"])
def cadastro():
    """Processa o formulario de cadastro e autentica o usuario criado."""
    if g.current_user:
        return redirect(url_for("pages.pagina_inicio_app"))

    db = _get_db()
    name = request.form.get("name", "").strip()
    cpf = request.form.get("cpf", "").strip()
    birth_date = request.form.get("birth_date", "").strip()
    phone = request.form.get("phone", "").strip() or None
    password = request.form.get("password", "").strip()

    if not name or not cpf or not birth_date or not password:
        flash("Preencha nome, CPF, data de nascimento e senha.", "error")
        return redirect(url_for("pages.cadastro_page"))

    user_id = db.create_user(name, cpf, password, birth_date, phone=phone, roles=["visitor"])
    flash("Cadastro concluído.", "success")
    return _login_response(url_for("pages.pagina_inicio_app"), user_id)


@api_bp.route("/api/auth/login", methods=["POST"])
def login():
    """Valida CPF e senha e cria a sessao do usuario autenticado."""
    if g.current_user:
        return redirect(url_for("pages.pagina_inicio_app"))

    db = _get_db()
    cpf = request.form.get("cpf", "").strip()
    password = request.form.get("password", "").strip()
    user = db.get_user_by_cpf(cpf)

    if not user or user.get("password") != password:
        flash("CPF ou senha inválidos.", "error")
        return redirect(url_for("pages.login_page"))

    flash("Login realizado com sucesso.", "success")
    return _login_response(url_for("pages.pagina_inicio_app"), user["id"])


@api_bp.route("/logout")
def logout():
    """Encerra a sessao removendo o cookie de autenticacao."""
    response = redirect(url_for("pages.home"))
    response.delete_cookie("sis_user_id")
    return response


@api_bp.route("/api/visit-requests", methods=["POST"])
def criar_solicitacao_visita():
    """Registra uma nova solicitacao de visita para o usuario atual."""
    db = _get_db()
    current_user = g.current_user or db.get_user_by_cpf("00000000000")
    visitor_id = current_user["id"] if current_user else 1

    patient_id = request.form.get("patient_id", type=int)
    requested_visit_at = request.form.get("requested_visit_at", "").strip()

    if not patient_id or not requested_visit_at:
        flash("Selecione o paciente e o horário para solicitar a visita.", "error")
        return redirect(url_for("pages.pagina_calendario_visitas", visitor_id=visitor_id))

    db.create_visit_request(
        visitor_id=visitor_id,
        patient_id=patient_id,
        requested_visit_at=requested_visit_at,
        status="Pending",
    )
    flash("Solicitação enviada com sucesso.", "success")
    return redirect(url_for("pages.pagina_calendario_visitas", visitor_id=visitor_id))


@api_bp.route("/api/notices", methods=["POST"])
def criar_aviso():
    """Cria um novo aviso administrativo."""
    db = _get_db()
    current_user = g.current_user or db.get_user_by_cpf("99999999999")
    admin_user_id = current_user["id"] if current_user else 1

    title = request.form.get("title", "").strip()
    message = request.form.get("message", "").strip()

    if not title or not message:
        flash("Titulo e mensagem sao obrigatorios para criar aviso.", "error")
        return redirect(url_for("pages.pagina_avisos_user"))

    db.create_notice(title=title, message=message, created_by_user_id=admin_user_id)
    flash("Aviso criado com sucesso.", "success")
    return redirect(url_for("pages.pagina_avisos_user"))


@api_bp.route("/admin/visit-requests/<int:request_id>/decision", methods=["POST"])
def decidir_solicitacao(request_id):
    """Processa a decisao do administrador sobre uma solicitacao."""
    db = _get_db()
    current_user = g.current_user or db.get_user_by_cpf("99999999999")

    action = request.form.get("action", "").strip().lower()
    patient_id = request.form.get("patient_id", type=int)
    scheduled_visit_at = request.form.get("scheduled_visit_at", "").strip()
    decision_notes = request.form.get("decision_notes", "").strip() or None
    admin_user_id = request.form.get("admin_user_id", type=int) or (current_user["id"] if current_user else 1)

    status_map = {
        "approve": "Approved",
        "reject": "Rejected",
        "restrict": "Restricted",
    }
    new_status = status_map.get(action)

    if not new_status:
        flash("Acao invalida.", "error")
        return redirect(url_for("pages.pagina_solicitacoes_visitas_adm"))

    if not patient_id or not scheduled_visit_at:
        flash("Selecione paciente e horário antes de decidir a solicitação.", "error")
        return redirect(url_for("pages.pagina_solicitacoes_visitas_adm"))

    db.decide_visit_request(
        request_id=request_id,
        new_status=new_status,
        admin_user_id=admin_user_id,
        patient_id=patient_id,
        scheduled_visit_at=scheduled_visit_at,
        decision_notes=decision_notes,
    )

    flash("Solicitação atualizada com sucesso.", "success")
    return redirect(url_for("pages.pagina_solicitacoes_visitas_adm"))
