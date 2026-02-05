import json
import os
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv("CONNECTION_STRING")
engine = create_engine(DATABASE_URL)

Q_TABLES = """
SELECT table_name
FROM information_schema.tables
WHERE table_schema='public' AND table_type='BASE TABLE'
ORDER BY table_name;
"""

Q_COLUMNS = """
SELECT table_name, column_name, data_type, is_nullable, column_default, ordinal_position
FROM information_schema.columns
WHERE table_schema='public'
ORDER BY table_name, ordinal_position;
"""

Q_PK = """
SELECT
  tc.table_name,
  kcu.column_name
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
WHERE tc.table_schema='public' AND tc.constraint_type='PRIMARY KEY'
ORDER BY tc.table_name, kcu.ordinal_position;
"""

Q_FK = """
SELECT
  tc.constraint_name,
  tc.table_name,
  kcu.column_name,
  ccu.table_name AS foreign_table_name,
  ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage ccu
  ON ccu.constraint_name = tc.constraint_name
 AND ccu.table_schema = tc.table_schema
WHERE tc.table_schema='public' AND tc.constraint_type='FOREIGN KEY'
ORDER BY tc.table_name, tc.constraint_name;
"""

Q_UNIQUE = """
SELECT
  tc.constraint_name,
  tc.table_name,
  kcu.column_name
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
WHERE tc.table_schema='public' AND tc.constraint_type='UNIQUE'
ORDER BY tc.table_name, tc.constraint_name, kcu.ordinal_position;
"""

def main():
    schema = {"tables": {}}

    with engine.connect() as conn:
        tables = [r[0] for r in conn.execute(text(Q_TABLES)).fetchall()]
        cols = conn.execute(text(Q_COLUMNS)).fetchall()
        pks = conn.execute(text(Q_PK)).fetchall()
        fks = conn.execute(text(Q_FK)).fetchall()
        uniques = conn.execute(text(Q_UNIQUE)).fetchall()

    for t in tables:
        schema["tables"][t] = {
            "columns": [],
            "primary_key": [],
            "foreign_keys": [],
            "unique": {}
        }

    for r in cols:
        schema["tables"][r.table_name]["columns"].append({
            "name": r.column_name,
            "type": r.data_type,
            "nullable": (r.is_nullable == "YES"),
            "default": r.column_default
        })

    for r in pks:
        schema["tables"][r.table_name]["primary_key"].append(r.column_name)

    for r in fks:
        schema["tables"][r.table_name]["foreign_keys"].append({
            "name": r.constraint_name,
            "column": r.column_name,
            "ref_table": r.foreign_table_name,
            "ref_column": r.foreign_column_name
        })

    for r in uniques:
        schema["tables"][r.table_name]["unique"].setdefault(r.constraint_name, []).append(r.column_name)

    with open("schema_public.json", "w", encoding="utf-8") as f:
        json.dump(schema, f, ensure_ascii=False, indent=2)

    print("OK -> schema_public.json generado")

if __name__ == "__main__":
    main()
