from dataclasses import dataclass
from typing import Dict, Any, Optional, Tuple, List
import re

from sqlalchemy import text

from models import BaseResponse
from db import engine
from db_errors import to_user_friendly_message
from sql_generator import SQLGenerator
from sql_validation import validate_sql
from schema_registry import get_schema_bundle


@dataclass
class TextToSQLManager:
    sql_generator: SQLGenerator

    def _run_query(self, sql: str) -> Tuple[List[str], List[Dict[str, Any]]]:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            cols = list(result.keys())
            rows = [dict(zip(cols, r)) for r in result.fetchall()]
        return cols, rows

    def _normalize_sql_schema(self, sql: str) -> str:
        s = (sql or "").strip()
        if not s:
            return s

        allowed_tables = get_schema_bundle().allowed_tables

        for table in sorted(allowed_tables, key=len, reverse=True):
            pattern = rf"(\bfrom|\bjoin)\s+((?![a-z_][a-z0-9_]*\.){table})\b"
            s = re.sub(pattern, rf"\1 public.{table}", s, flags=re.IGNORECASE)

        return s

    def dry_run(self, question: str, context: Optional[Dict[str, Any]] = None) -> BaseResponse:
        try:
            bundle = get_schema_bundle()
            schema_context = bundle.schema_context
            relation_hints = bundle.relation_hints

            out = self.sql_generator.generate_sql(
                question=question,
                schema_context=schema_context,
                relation_hints=relation_hints,
                context=context,
            )

            raw_sql = out["sql"]
            normalized_sql = self._normalize_sql_schema(raw_sql)
            print(normalized_sql)
            safe_sql = validate_sql(normalized_sql)

            return BaseResponse(
                is_success=True,
                message="SQL generado correctamente.",
                data={"sql": safe_sql, "explanation": out.get("explanation", "")},
            )
        except Exception as e:
            return BaseResponse(is_success=False, message=str(e), data=None)

    def execute(self, question: str, context: Optional[Dict[str, Any]] = None) -> BaseResponse:
        bundle = get_schema_bundle()
        schema_context = bundle.schema_context
        relation_hints = bundle.relation_hints

        # 1) intento normal
        try:
            out = self.sql_generator.generate_sql(
                question=question,
                schema_context=schema_context,
                relation_hints=relation_hints,
                context=context,
            )

            raw_sql = out["sql"]
            normalized_sql = self._normalize_sql_schema(raw_sql)
            safe_sql = validate_sql(normalized_sql)

            cols, rows = self._run_query(safe_sql)

            return BaseResponse(
                is_success=True,
                message="Consulta ejecutada correctamente.",
                data={
                    "sql": safe_sql,
                    "columns": cols,
                    "rows": rows,
                    "explanation": out.get("explanation", ""),
                    "attempts": 1,
                },
            )

        except Exception as e1:
            first_error = str(e1)

            # 2) retry: pedir corrección a Groq con el error
            try:
                prev_sql = ""
                try:
                    prev_sql = out["sql"]
                except Exception:
                    prev_sql = ""

                fix = self.sql_generator.fix_sql(
                    question=question,
                    schema_context=schema_context,
                    relation_hints=relation_hints,
                    previous_sql=prev_sql,
                    db_error=first_error,
                    context=context,
                )

                raw_sql_2 = fix["sql"]
                normalized_sql_2 = self._normalize_sql_schema(raw_sql_2)
                safe_sql_2 = validate_sql(normalized_sql_2)

                cols, rows = self._run_query(safe_sql_2)

                return BaseResponse(
                    is_success=True,
                    message="Consulta ejecutada correctamente (corregida tras error).",
                    data={
                        "sql": safe_sql_2,
                        "columns": cols,
                        "rows": rows,
                        "explanation": fix.get("explanation", ""),
                        "attempts": 2,
                        "first_error": to_user_friendly_message(first_error),
                    },
                )

            except Exception as e2:
                return BaseResponse(
                    is_success=False,
                    message=to_user_friendly_message(first_error),
                    data={
                        "attempts": 2,
                        "first_error": first_error[:500],
                        "second_error": str(e2)[:500],
                    },
                )
