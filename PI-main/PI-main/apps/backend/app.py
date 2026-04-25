"""Bootstrap principal do backend Flask do SIS.

Este modulo inicializa o app, conecta o banco, carrega o usuario atual
via cookie e expõe helpers globais para os templates.
"""

from datetime import datetime
from pathlib import Path

from flask import Flask, flash, g, redirect, request, url_for

from database import BancoSIS
from routes.api import api_bp
from routes.pages import pages_bp


BACKEND_DIR = Path(__file__).resolve().parent
FRONTEND_SRC = BACKEND_DIR.parent / "frontend" / "src"
DB_PATH = BACKEND_DIR / "lib" / "SIS.db"
SCHEMA_PATH = BACKEND_DIR / "lib" / "database.sql"

app = Flask(
    __name__,
    template_folder=str(FRONTEND_SRC),
    static_folder=str(FRONTEND_SRC / "public"),
    static_url_path="/src/public",
)
app.secret_key = "sis-dev-secret"

db = BancoSIS(DB_PATH, SCHEMA_PATH)
db.seed_demo_data()
app.config["db"] = db



# ? Pega o cookie da sessão, verifica se é um ID de usuário válido e retorna os dados do usuário correspondente. Se o cookie não existir ou for inválido, retorna None.
def _get_current_user():
    """Recupera o usuario autenticado a partir do cookie da sessao.

    Se o cookie nao existir, estiver invalido ou nao corresponder a um
    usuario existente, a funcao retorna ``None``.
    """
    user_id = request.cookies.get("sis_user_id")
    if not user_id:
        return None

    try:
        return db.get_user_by_id(int(user_id))
    except (TypeError, ValueError):
        return None


# ? Antes de cada requisição, essa função é executada para carregar os dados do usuário atual (se houver) e armazená-los no objeto global `g`, tornando-os acessíveis durante o processamento da requisição.
@app.before_request
def load_current_user():
    """Carrega o usuario atual em ``g.current_user`` antes de cada request."""
    g.current_user = _get_current_user()


@app.before_request
def block_unauthenticated_app_pages():
    """Impede acesso a qualquer rota de pagina que comece com ``/app`` sem login."""
    if request.path.startswith("/app") and not getattr(g, "current_user", None):
        flash("Faça login para acessar esta área.", "error")
        return redirect(url_for("pages.login_page"))

# ? Converte uma string de data e hora do formato ISO (usado pelo banco) para um formato mais legível em português, como "dd/mm/yyyy às HH:MM". Se a string de entrada for inválida ou vazia, retorna um valor padrão ("-").
def _to_br_datetime(value):
    """Converte datas do banco para o formato brasileiro exibido na UI."""
    if not value:
        return "-"

    cleaned = value.replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            parsed = datetime.strptime(cleaned, fmt)
            return parsed.strftime("%d/%m/%Y às %H:%M")
        except ValueError:
            continue

    return value


@app.context_processor
def template_helpers():
    """Expõe helpers e flags globais para todos os templates Jinja.

    O retorno inclui o usuario atual, flags de autenticacao e classes CSS
    usadas para esconder ou mostrar partes da interface.
    """
    body_classes = []
    current_user = getattr(g, "current_user", None)

    if current_user:
        body_classes.append("isOnline")
        if "admin" in current_user.get("roles", []):
            body_classes.append("admin")

    return {
        "to_br_datetime": _to_br_datetime,
        "current_user": current_user,
        "body_classes": " ".join(body_classes),
        "is_online": current_user is not None,
        "is_admin": bool(current_user and "admin" in current_user.get("roles", [])),
    }


app.register_blueprint(pages_bp)
app.register_blueprint(api_bp)


if __name__ == "__main__":
    app.run(debug=True)
