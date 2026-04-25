PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL,
    cpf      TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
  birth_date DATE NOT NULL,
  phone    TEXT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS roles (
  id   INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL UNIQUE,
  description TEXT
);

CREATE TABLE IF NOT EXISTS user_roles (
    user_id INTEGER NOT NULL,
  role_id INTEGER NOT NULL,
  assigned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, role_id),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS visit_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  visitor_id INTEGER NOT NULL,
  patient_id INTEGER NOT NULL,
  requested_visit_at TEXT NOT NULL,
  requested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  scheduled_visit_at TEXT,
  status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Approved', 'Rejected', 'Restricted')),
  decision_by_user_id INTEGER,
  decision_notes TEXT,
  decision_at TEXT,
  FOREIGN KEY (visitor_id) REFERENCES users (id),
  FOREIGN KEY (patient_id) REFERENCES users (id),
  FOREIGN KEY (decision_by_user_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS patient_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  patient_id INTEGER NOT NULL,
  admission_date TEXT NOT NULL,
  discharge_date TEXT,
  FOREIGN KEY (patient_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS visit_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  visitor_id INTEGER NOT NULL,
  patient_id INTEGER NOT NULL,
  visit_request_id INTEGER NOT NULL,
  start_date TEXT NOT NULL,
  end_date TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Scheduled' CHECK (status IN ('Scheduled', 'Completed', 'Cancelled')),
  FOREIGN KEY (visitor_id) REFERENCES users (id),
  FOREIGN KEY (patient_id) REFERENCES users (id),
  FOREIGN KEY (visit_request_id) REFERENCES visit_requests (id)
);

CREATE TABLE IF NOT EXISTS notices (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  message TEXT NOT NULL,
  created_by_user_id INTEGER,
  is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (created_by_user_id) REFERENCES users (id)
);

INSERT OR IGNORE INTO roles (name, description)
VALUES
  ('visitor', 'Usuario que solicita visitas'),
  ('patient', 'Paciente internado no hospital'),
  ('admin', 'Administrador do sistema');
