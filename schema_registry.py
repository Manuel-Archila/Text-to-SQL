import json
import os
from models import SchemaBundle
from typing import Dict, Any, List

def _default_schema_path() -> str:
    return os.getenv("SCHEMA_JSON_PATH", "./schema_public.json")


def _load_schema_json(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        raise RuntimeError(f"No se encontró schema JSON en: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _build_schema_context(schema: Dict[str, Any]) -> str:

    tables = schema.get("tables", {})
    lines: List[str] = []

    for table_name in sorted(tables.keys()):
        cols = tables[table_name].get("columns", [])
        col_str = ", ".join(f"{c['name']} {c['type']}" for c in cols)
        lines.append(f"- public.{table_name}({col_str})")

    return "\n".join(lines)


def _build_relation_hints(schema: Dict[str, Any]) -> str:
    tables = schema.get("tables", {})
    rels: List[str] = []

    for table_name, meta in tables.items():
        for fk in meta.get("foreign_keys", []):
            rels.append(f"{table_name}.{fk['column']} = {fk['ref_table']}.{fk['ref_column']}")

    rels_sorted = sorted(set(rels))
    if not rels_sorted:
        return "Relaciones sugeridas:\n- NO SE DETECTARON FOREIGN KEYS EN EL ESQUEMA"
    return "Relaciones sugeridas:\n- " + "\n- ".join(rels_sorted)


def get_schema_bundle() -> SchemaBundle:
    path = _default_schema_path()
    schema = _load_schema_json(path)

    tables = sorted(list(schema.get("tables", {}).keys()))
    schema_context = _build_schema_context(schema)
    relation_hints = _build_relation_hints(schema)

    return SchemaBundle(
        allowed_tables=tables,
        schema_context=schema_context,
        relation_hints=relation_hints,
    )
