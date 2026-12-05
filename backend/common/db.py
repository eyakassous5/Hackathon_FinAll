"""Connexion unique à la base Supabase, partagée par tous les modules.

Chaque module (voice, ocr, dashboard, assistant…) passe par ces deux fonctions :
    query(sql, params)    -> lire  (SELECT), renvoie une liste de dictionnaires
    execute(sql, params)  -> écrire (INSERT / UPDATE / DELETE), renvoie les lignes
                             du RETURNING s'il y en a un
L'adresse de la base est lue dans .env (DATABASE_URL), jamais écrite dans le code.

Toujours passer les valeurs dans `params` (avec %s dans le SQL), jamais avec une
f-string : c'est ce qui protège contre les injections SQL.
"""
import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()


def is_configured() -> bool:
    return bool(DATABASE_URL)


def _connect() -> psycopg.Connection:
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
