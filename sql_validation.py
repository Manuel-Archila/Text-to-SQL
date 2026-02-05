import re
from config import DEFAULT_LIMIT
from schema_registry import get_schema_bundle

BLOCKED_KEYWORDS = {
    "insert", "update", "delete", "drop", "alter", "truncate",
    "create", "grant", "revoke", "vacuum", "analyze",
}

def _allowed_tables_set() -> set[str]:
    return set(get_schema_bundle().allowed_tables)

def is_select_only(sql: str) -> bool:
    s = sql.strip().lower()
    return s.startswith("select") or s.startswith("with")

def contains_blocked_keywords(sql: str) -> bool:
    s = re.sub(r"(--[^\n]*\n)|(/\*.*?\*/)", " ", sql.lower(), flags=re.S)
    tokens = re.findall(r"[a-z_]+", s)
    return any(tok in BLOCKED_KEYWORDS for tok in tokens)

def reject_non_public_schema(sql: str):
    s = sql.lower()
    pattern = r"\b(from|join)\s+([a-z_][a-z0-9_]*)\.([a-z_][a-z0-9_]*)"

    for _, schema, table in re.findall(pattern, s):
        if schema != "public":
            raise ValueError("Solo se permite consultar tablas en schema public.")

    if "information_schema" in s or "pg_catalog" in s:
        raise ValueError("No se permite consultar catálogos del sistema.")

def extract_table_identifiers(sql: str) -> set[str]:
    s = re.sub(r"(--[^\n]*\n)|(/\*.*?\*/)", " ", sql.lower(), flags=re.S)
    pattern = r"\b(from|join)\s+([a-z_][a-z0-9_\.]*)"
    matches = re.findall(pattern, s)

    tables = set()
    for _, name in matches:
        parts = name.split(".")
        tables.add(parts[-1])
    return tables

def enforce_limit(sql: str) -> str:
    s = sql.strip().rstrip(";")
    if re.search(r"\blimit\b\s+\d+", s, flags=re.I):
        return s + ";"
    return f"{s}\nLIMIT {DEFAULT_LIMIT};"

def validate_sql(sql: str) -> str:
    if not is_select_only(sql):
        raise ValueError("Solo se permiten consultas SELECT (y WITH ... SELECT).")
    if contains_blocked_keywords(sql):
        raise ValueError("Consulta contiene palabras DDL/DML bloqueadas.")
    reject_non_public_schema(sql)

    used_tables = extract_table_identifiers(sql)
    if not used_tables:
        raise ValueError("No se detectaron tablas en FROM/JOIN.")

    allowed = _allowed_tables_set()
    forbidden = used_tables - allowed
    if forbidden:
        raise ValueError(f"Tablas no permitidas: {sorted(forbidden)}")

    return enforce_limit(sql)
