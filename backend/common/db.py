"""Connexion PostgreSQL partagée par tous les modules.

Chaque module (voice, ocr, dashboard, assistant…) passe par ces deux fonctions :
    query(sql, params)    -> lire  (SELECT), renvoie une liste de dictionnaires
    execute(sql, params)  -> écrire (INSERT / UPDATE / DELETE), renvoie les lignes
                             du RETURNING s'il y en a un
Supabase V1 utilise DATABASE_URL. Le mode local V2 impose sa propre cible.

Toujours passer les valeurs dans `params` (avec %s dans le SQL), jamais avec une
f-string : c'est ce qui protège contre les injections SQL.
"""
import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()

MODE = os.getenv("RIZ9I_DB_MODE", "supabase_v1").strip()
if MODE not in {"supabase_v1", "local_v2"}:
    raise RuntimeError("RIZ9I_DB_MODE doit valoir supabase_v1 ou local_v2")

LOCAL_V2 = MODE == "local_v2"
LOCAL_PORT = 55432
LOCAL_DATABASE = "riz9i_local_v2"
LOCAL_USER = "riz9i_local"
DATABASE_URL = "local_v2" if LOCAL_V2 else os.getenv("DATABASE_URL", "").strip()


def is_configured() -> bool:
    return bool(DATABASE_URL)


def _connect() -> psycopg.Connection:
    if LOCAL_V2:
        password = os.getenv("RIZ9I_LOCAL_PG_PASSWORD")
        if not password:
            raise RuntimeError("Démarrer le backend avec le lanceur local V2")
        return psycopg.connect(
            host="127.0.0.1", hostaddr="127.0.0.1", port=LOCAL_PORT,
            dbname=LOCAL_DATABASE, user=LOCAL_USER, password=password,
            sslmode="disable", row_factory=dict_row, connect_timeout=5,
        )
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL manquante dans .env (voir .env.example)")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=10)


def query(sql: str, params: tuple = ()) -> list[dict]:
    """Lecture. Exemple : query("SELECT * FROM clients WHERE user_id = %s", (1,))"""
    with _connect() as conn:
        return conn.execute(sql, params).fetchall()


def execute(sql: str, params: tuple = ()) -> list[dict]:
    """Écriture, validée (commit) automatiquement si tout se passe bien,
    annulée (rollback) en cas d'erreur."""
    with _connect() as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall() if cur.description else []
