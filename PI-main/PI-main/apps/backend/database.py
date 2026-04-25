"""Camada de acesso a dados do SIS.

O modulo encapsula o SQLite e
expõe metodos especificos para usuarios, roles, avisos e solicitacoes.
"""

import logging
import sqlite3
from pathlib import Path


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


class BancoSIS:
    """Encapsula a conexao SQLite e as operacoes de dominio do sistema."""

    def __init__(self, nome_banco, schema_file=None):
        """Abre a conexao e aplica o schema base."""
        self.nome_banco = str(nome_banco)
        default_schema = Path(__file__).resolve().parent / "lib" / "database.sql"
        self.schema_file = Path(schema_file) if schema_file else default_schema

        self.database = sqlite3.connect(self.nome_banco, check_same_thread=False)
        self.database.row_factory = sqlite3.Row
        self.database.execute("PRAGMA foreign_keys = ON;")
        self.database_setup()

    def database_setup(self):
        """Executa o schema SQL base da aplicacao."""
        logger.info("Executando schema: %s", self.schema_file)
        sql = self.schema_file.read_text(encoding="utf-8")
        self.database.executescript(sql)
        self.database.commit()

    def close(self):
        """Fecha a conexao SQLite."""
        self.database.close()

    def _update_by_id(self, table_name, record_id, fields, allowed_fields):
        """Atualiza apenas os campos permitidos de um registro por id."""
        valid_fields = {key: value for key, value in fields.items() if key in allowed_fields}
        if not valid_fields:
            return 0

        set_clause = ", ".join(f"{column} = ?" for column in valid_fields)
        params = tuple(valid_fields.values()) + (record_id,)
        cursor = self.database.execute(
            f"UPDATE {table_name} SET {set_clause} WHERE id = ?",
            params,
        )
        self.database.commit()
        return cursor.rowcount

    def _single_value(self, query, params=()):
        """Executa uma query e retorna o primeiro valor da primeira linha."""
        row = self.database.execute(query, params).fetchone()
        if row is None:
            return None
        return row[0]

    def _row_to_user(self, row):
        """Normaliza uma linha do banco para o formato de usuario esperado pelo app."""
        if not row:
            return None
        user = dict(row)
        roles_csv = user.pop("roles_csv", "")
        roles = roles_csv.split(",") if roles_csv else []
        user["roles"] = roles
        user["role"] = roles[0] if roles else None
        return user

    # =========================
    # Roles
    # =========================
    def create_role(self, name, description=None):
        """Cria um role novo, ou retorna o existente com o mesmo nome."""
        cursor = self.database.execute(
            "INSERT OR IGNORE INTO roles (name, description) VALUES (?, ?)",
            (name, description),
        )
        self.database.commit()
        if cursor.lastrowid:
            return cursor.lastrowid
        return self.get_role_by_name(name)["id"]

    def get_role_by_name(self, name):
        """Busca um role pelo nome."""
        row = self.database.execute("SELECT * FROM roles WHERE name = ?", (name,)).fetchone()
        return dict(row) if row else None

    def list_roles(self):
        """Lista todos os roles cadastrados."""
        rows = self.database.execute("SELECT * FROM roles ORDER BY name").fetchall()
        return [dict(row) for row in rows]

    def assign_role_to_user(self, user_id, role_name):
        """Associa um role especifico a um usuario."""
        role = self.get_role_by_name(role_name)
        if not role:
            raise ValueError(f"Role nao encontrada: {role_name}")

        self.database.execute(
            "INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?)",
            (user_id, role["id"]),
        )
        self.database.commit()

    def set_user_roles(self, user_id, role_names):
        """Substitui todas as roles de um usuario pela lista informada."""
        role_names = list(dict.fromkeys(role_names))
        self.database.execute("DELETE FROM user_roles WHERE user_id = ?", (user_id,))

        for role_name in role_names:
            self.assign_role_to_user(user_id, role_name)

        self.database.commit()

    # =========================
    # Users
    # =========================
    def create_user(self, name, cpf, password, birth_date, phone=None, roles=None, role=None):
        """Cria um usuario e vincula as roles informadas."""
        existing_user = self.get_user_by_cpf(cpf)
        if existing_user:
            return existing_user["id"]

        cursor = self.database.execute(
            """
            INSERT INTO users (name, cpf, password, birth_date, phone)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, cpf, password, birth_date, phone),
        )
        user_id = cursor.lastrowid

        normalized_roles = roles if roles is not None else [role or "visitor"]
        self.set_user_roles(user_id, normalized_roles)
        return user_id

    def list_users(self):
        """Lista usuarios com roles agregadas em uma unica estrutura."""
        rows = self.database.execute(
            """
            SELECT
                u.id,
                u.name,
                u.cpf,
                u.password,
                u.birth_date,
                u.phone,
                u.created_at,
                COALESCE(GROUP_CONCAT(r.name), '') AS roles_csv
            FROM users u
            LEFT JOIN user_roles ur ON ur.user_id = u.id
            LEFT JOIN roles r ON r.id = ur.role_id
            GROUP BY u.id
            ORDER BY u.id
            """
        ).fetchall()
        return [self._row_to_user(row) for row in rows]

    def get_user_by_id(self, user_id):
        """Busca um usuario pelo id incluindo suas roles."""
        row = self.database.execute(
            """
            SELECT
                u.id,
                u.name,
                u.cpf,
                u.password,
                u.birth_date,
                u.phone,
                u.created_at,
                COALESCE(GROUP_CONCAT(r.name), '') AS roles_csv
            FROM users u
            LEFT JOIN user_roles ur ON ur.user_id = u.id
            LEFT JOIN roles r ON r.id = ur.role_id
            WHERE u.id = ?
            GROUP BY u.id
            """,
            (user_id,),
        ).fetchone()
        return self._row_to_user(row)

    def get_user_by_cpf(self, cpf):
        """Busca um usuario pelo CPF incluindo suas roles."""
        row = self.database.execute(
            """
            SELECT
                u.id,
                u.name,
                u.cpf,
                u.password,
                u.birth_date,
                u.phone,
                u.created_at,
                COALESCE(GROUP_CONCAT(r.name), '') AS roles_csv
            FROM users u
            LEFT JOIN user_roles ur ON ur.user_id = u.id
            LEFT JOIN roles r ON r.id = ur.role_id
            WHERE u.cpf = ?
            GROUP BY u.id
            """,
            (cpf,),
        ).fetchone()
        return self._row_to_user(row)

    def update_user(self, user_id, **fields):
        """Atualiza dados basicos do usuario e, opcionalmente, suas roles."""
        roles = fields.pop("roles", None)
        legacy_role = fields.pop("role", None)

        updated_rows = self._update_by_id(
            "users",
            user_id,
            fields,
            {"name", "cpf", "password", "birth_date", "phone"},
        )

        if roles is None and legacy_role is not None:
            roles = [legacy_role]

        if roles is not None:
            self.set_user_roles(user_id, roles)
            updated_rows = max(updated_rows, 1)

        return updated_rows

    def delete_user(self, user_id):
        """Remove um usuario pelo id."""
        cursor = self.database.execute("DELETE FROM users WHERE id = ?", (user_id,))
        self.database.commit()
        return cursor.rowcount

    def list_users_by_role(self, role_name):
        """Lista usuarios que possuem uma role especifica."""
        rows = self.database.execute(
            """
            SELECT u.id, u.name, u.cpf, u.phone
            FROM users u
            INNER JOIN user_roles ur ON ur.user_id = u.id
            INNER JOIN roles r ON r.id = ur.role_id
            WHERE r.name = ?
            ORDER BY u.name
            """,
            (role_name,),
        ).fetchall()
        return [dict(row) for row in rows]

    # =========================
    # Notices
    # =========================
    def create_notice(self, title, message, created_by_user_id=None, is_active=1):
        """Cria um novo aviso na tabela de comunicados."""
        cursor = self.database.execute(
            """
            INSERT INTO notices (title, message, created_by_user_id, is_active)
            VALUES (?, ?, ?, ?)
            """,
            (title, message, created_by_user_id, is_active),
        )
        self.database.commit()
        return cursor.lastrowid

    def list_notices(self, active_only=True):
        """Lista avisos ativos ou todos os avisos, conforme o parametro."""
        if active_only:
            rows = self.database.execute(
                "SELECT * FROM notices WHERE is_active = 1 ORDER BY created_at DESC, id DESC"
            ).fetchall()
        else:
            rows = self.database.execute("SELECT * FROM notices ORDER BY created_at DESC, id DESC").fetchall()
        return [dict(row) for row in rows]

    # =========================
    # Visit Requests
    # =========================
    def create_visit_request(
        self,
        visitor_id,
        patient_id,
        requested_visit_at,
        status="Pending",
        scheduled_visit_at=None,
        decision_by_user_id=None,
        decision_notes=None,
    ):
        """Cria uma solicitacao de visita com os campos de decisao opcionais."""
        cursor = self.database.execute(
            """
            INSERT INTO visit_requests (
                visitor_id,
                patient_id,
                requested_visit_at,
                scheduled_visit_at,
                status,
                decision_by_user_id,
                decision_notes,
                decision_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, CASE WHEN ? IS NOT NULL THEN CURRENT_TIMESTAMP ELSE NULL END)
            """,
            (
                visitor_id,
                patient_id,
                requested_visit_at,
                scheduled_visit_at,
                status,
                decision_by_user_id,
                decision_notes,
                decision_by_user_id,
            ),
        )
        self.database.commit()
        return cursor.lastrowid

    def list_visit_requests_detailed(self, search=None, status=None):
        """Lista solicitacoes com joins de visitante, paciente e admin que decidiu."""
        where = []
        params = []

        if status:
            where.append("vr.status = ?")
            params.append(status)

        if search:
            term = f"%{search.strip()}%"
            where.append("(v.name LIKE ? OR p.name LIKE ? OR v.cpf LIKE ? OR p.cpf LIKE ?)")
            params.extend([term, term, term, term])

        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        rows = self.database.execute(
            f"""
            SELECT
                vr.*,
                v.name AS visitor_name,
                v.cpf AS visitor_cpf,
                v.phone AS visitor_phone,
                p.name AS patient_name,
                p.cpf AS patient_cpf,
                a.name AS decision_by_name
            FROM visit_requests vr
            INNER JOIN users v ON v.id = vr.visitor_id
            INNER JOIN users p ON p.id = vr.patient_id
            LEFT JOIN users a ON a.id = vr.decision_by_user_id
            {where_sql}
            ORDER BY vr.id DESC
            """,
            tuple(params),
        ).fetchall()
        return [dict(row) for row in rows]

    def list_visit_requests_by_visitor_id(self, visitor_id):
        """Lista todas as solicitacoes feitas por um visitante especifico."""
        rows = self.database.execute(
            """
            SELECT
                vr.*,
                p.name AS patient_name
            FROM visit_requests vr
            INNER JOIN users p ON p.id = vr.patient_id
            WHERE vr.visitor_id = ?
            ORDER BY vr.id DESC
            """,
            (visitor_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def update_visit_request(self, request_id, **fields):
        """Atualiza campos permitidos de uma solicitacao de visita."""
        return self._update_by_id(
            "visit_requests",
            request_id,
            fields,
            {
                "visitor_id",
                "patient_id",
                "requested_visit_at",
                "requested_at",
                "scheduled_visit_at",
                "status",
                "decision_by_user_id",
                "decision_notes",
                "decision_at",
            },
        )

    def decide_visit_request(
        self,
        request_id,
        new_status,
        admin_user_id,
        patient_id,
        scheduled_visit_at,
        decision_notes=None,
    ):
        """Grava a decisao administrativa final sobre uma solicitacao."""
        if new_status not in {"Approved", "Rejected", "Restricted"}:
            raise ValueError("Status invalido para decisao")

        cursor = self.database.execute(
            """
            UPDATE visit_requests
            SET
                patient_id = ?,
                scheduled_visit_at = ?,
                status = ?,
                decision_by_user_id = ?,
                decision_notes = ?,
                decision_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (patient_id, scheduled_visit_at, new_status, admin_user_id, decision_notes, request_id),
        )
        self.database.commit()
        return cursor.rowcount

    # =========================
    # Views for admin/user pages
    # =========================
    def list_approved_visit_history(self, search=None):
        """Lista o historico apenas das visitas aprovadas."""
        where = ["vr.status = 'Approved'"]
        params = []

        if search:
            term = f"%{search.strip()}%"
            where.append("(v.name LIKE ? OR p.name LIKE ? OR v.cpf LIKE ?)")
            params.extend([term, term, term])

        rows = self.database.execute(
            f"""
            SELECT
                vr.id,
                v.name AS visitor_name,
                v.cpf AS visitor_cpf,
                p.name AS patient_name,
                COALESCE(vr.scheduled_visit_at, vr.requested_visit_at) AS visit_at,
                vr.status
            FROM visit_requests vr
            INNER JOIN users v ON v.id = vr.visitor_id
            INNER JOIN users p ON p.id = vr.patient_id
            WHERE {' AND '.join(where)}
            ORDER BY COALESCE(vr.scheduled_visit_at, vr.requested_visit_at) DESC
            """,
            tuple(params),
        ).fetchall()
        return [dict(row) for row in rows]

    # =========================
    # Demo seed
    # =========================
    def seed_demo_data(self):
        """Insere dados de exemplo quando o banco ainda esta vazio."""
        if self._single_value("SELECT COUNT(*) FROM users"):
            return

        admin_id = self.create_user(
            name="Admin",
            cpf="12345678910",
            password="admin",
            birth_date="1985-01-01",
            phone="(82) 90000-0000",
            roles=["admin"],
        )
        visitor_id = self.create_user(
            name="Ana Martins",
            cpf="00000000000",
            password="visitor123",
            birth_date="1992-03-10",
            phone="(82) 99999-1111",
            roles=["visitor"],
        )
        patient_1 = self.create_user(
            name="Maria Jose",
            cpf="11111111111",
            password="patient123",
            birth_date="1970-07-22",
            roles=["patient"],
        )
        patient_2 = self.create_user(
            name="Joao Silva",
            cpf="22222222222",
            password="patient123",
            birth_date="1968-02-04",
            roles=["patient"],
        )

        self.create_notice(
            title="Horario de visitas",
            message="As visitas devem ocorrer dentro do horario autorizado pelo hospital.",
            created_by_user_id=admin_id,
            is_active=1,
        )
        self.create_notice(
            title="Uso de mascara",
            message="E obrigatorio o uso de mascara durante toda a visita.",
            created_by_user_id=admin_id,
            is_active=1,
        )

        self.create_visit_request(
            visitor_id=visitor_id,
            patient_id=patient_1,
            requested_visit_at="2026-05-16 16:30",
            status="Pending",
        )
        self.create_visit_request(
            visitor_id=visitor_id,
            patient_id=patient_2,
            requested_visit_at="2026-05-18 17:00",
            status="Approved",
            scheduled_visit_at="2026-05-18 17:00",
            decision_by_user_id=admin_id,
            decision_notes="Liberado",
        )


if __name__ == "__main__":
    db_path = Path(__file__).resolve().parent / "lib" / "SIS.db"
    db = BancoSIS(db_path)
    db.seed_demo_data()
    logger.info("Banco inicializado em %s", db_path)
    db.close()
