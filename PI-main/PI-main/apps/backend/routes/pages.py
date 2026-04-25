"""Rotas de pagina do SIS.

Este modulo concentra apenas renderizacao de HTML e redirects simples.
As ações de escrita ficam no modulo ``api.py``.
"""

from flask import Blueprint, current_app, g, redirect, render_template, request, url_for


pages_bp = Blueprint("pages", __name__)


def _get_db():
    """Atalho para acessar a instancia compartilhada do banco."""
    return current_app.config["db"]


def _redirect_if_logged_in():
    """Impede acesso ao login/cadastro quando ja existe sessao ativa."""
    if g.current_user:
        return redirect(url_for("pages.pagina_inicio_app"))
    return None


@pages_bp.route("/")
def home():
    """Redireciona a raiz do site para a landing page principal."""
    return redirect(url_for("pages.pagina_inicial"))


@pages_bp.route("/cadastro", methods=["GET"])
def cadastro_page():
    """Renderiza o formulario de pre-cadastro para visitantes nao autenticados."""
    redirect_response = _redirect_if_logged_in()
    if redirect_response:
        return redirect_response
    return render_template("routes/auth/cadastro.html")


@pages_bp.route("/login", methods=["GET"])
def login_page():
    """Renderiza o formulario de login para visitantes nao autenticados."""
    redirect_response = _redirect_if_logged_in()
    if redirect_response:
        return redirect_response
    return render_template("routes/auth/login.html")


@pages_bp.route("/app/inicio", methods=["GET"])
def pagina_inicio_app():
    return render_template("routes/app/inicio.html")


@pages_bp.route("/app/solicitar", methods=["GET"])
def pagina_calendario_visitas():
    """Prepara os pacientes e o visitante atual para a tela de solicitacao."""
    db = _get_db()
    current_user = g.current_user or db.get_user_by_cpf("00000000000")
    visitor_id = current_user["id"] if current_user else 1
    patients = db.list_users_by_role("patient")

    return render_template(
        "routes/app/solicitar.html",
        patients=patients,
        visitor_id=visitor_id,
    )


@pages_bp.route("/app/avisos", methods=["GET"])
def pagina_avisos_user():
    """Carrega avisos ativos e informa se a pagina pode exibir o formulario admin."""
    db = _get_db()
    current_user = g.current_user or db.get_user_by_cpf("99999999999")
    is_admin = bool(current_user and "admin" in current_user.get("roles", []))
    notices = db.list_notices(active_only=True)

    return render_template("routes/app/avisos.html", notices=notices, is_admin=is_admin)


@pages_bp.route("/app/minhas-solicitacoes")
def pagina_suas_solicitacoes_user():
    """Lista todas as solicitacoes feitas pelo visitante atual."""
    db = _get_db()
    current_user = g.current_user or db.get_user_by_cpf("00000000000")
    visitor_id = current_user["id"] if current_user else 1
    requests_data = db.list_visit_requests_by_visitor_id(visitor_id)
    return render_template(
        "routes/app/minhas_solicitacoes.html",
        requests_data=requests_data,
    )


@pages_bp.route("/app/admin/solicitacoes")
def pagina_solicitacoes_visitas_adm():
    """Exibe a fila administrativa com filtros de busca e status."""
    db = _get_db()
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip() or None

    requests_data = db.list_visit_requests_detailed(search=search or None, status=status)
    patients = db.list_users_by_role("patient")
    return render_template(
        "routes/app/admin/solicitacoes.html",
        requests_data=requests_data,
        patients=patients,
        search=search,
        status=status,
    )


@pages_bp.route("/app/admin/historico")
def pagina_historico_visitas_adm():
    """Lista apenas as visitas aprovadas para auditoria administrativa."""
    db = _get_db()
    search = request.args.get("search", "").strip()
    visits = db.list_approved_visit_history(search=search or None)
    return render_template("routes/app/admin/historico.html", visits=visits, search=search)


@pages_bp.route("/home")
def pagina_inicial():
    return render_template("routes/home.html")

@pages_bp.route("/about")
def sobre():
    return render_template("routes/about.html")
