import re
from dataclasses import dataclass
from time import time
from typing import Dict, Any, Optional

from groq import Groq


@dataclass
class SQLGenerator:
    groq_client: Groq
    model: str = "openai/gpt-oss-120b"
    prompt_log_path: str = "./prompt.txt"

    def _extract_sql(self, content: str) -> str:
        text = (content or "").strip()
        if not text:
            return ""

        m = re.search(r"```sql\s*(.*?)\s*```", text, flags=re.IGNORECASE | re.DOTALL)
        if m:
            return m.group(1).strip().rstrip(";") + ";"

        m = re.search(r"```\s*(.*?)\s*```", text, flags=re.DOTALL)
        if m:
            candidate = m.group(1).strip()
            if candidate.lower().startswith(("select", "with")):
                return candidate.rstrip(";") + ";"

        if text.lower().startswith(("select", "with")):
            return text.rstrip(";") + ";"

        m = re.search(r"\b(select|with)\b.*", text, flags=re.IGNORECASE | re.DOTALL)
        if m:
            candidate = m.group(0).strip()
            return candidate.rstrip(";") + ";"

        return ""

    def _call_groq_for_sql(self, prompt: str) -> str:
        if self.prompt_log_path:
            with open(self.prompt_log_path, "r", encoding="utf-8") as f:
                f.write("\n\n" + prompt + "\n")

        start = time()
        chat_completion = self.groq_client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Eres un asistente que convierte lenguaje natural a SQL PostgreSQL. "
                        "Solo generas consultas SELECT seguras y usas únicamente el esquema proporcionado."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
        )
        end = time()
        print(f"GROQ response time: {end - start} seconds")

        return (chat_completion.choices[0].message.content or "").strip()

    def generate_sql(
        self,
        question: str,
        schema_context: str,
        relation_hints: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        ctx_block = ""
        if context:
            ctx_block = f"\nContexto adicional (úsalo solo si aplica como filtro):\n{context}\n"

        prompt = f"""
            Actúa como un experto en PostgreSQL y generación de consultas SQL.

            REGLAS OBLIGATORIAS:
            - Devuelve SOLO una consulta SQL.
            - SOLO se permite SELECT o WITH ... SELECT.
            - Usa únicamente tablas y columnas del esquema proporcionado.
            - SIEMPRE referencia tablas como public.<tabla>.
            - NO uses information_schema ni pg_catalog.
            - Si falta LIMIT explícito, agrega LIMIT 200.
            - No inventes tablas ni columnas.

            Pregunta:
            {question}

            Esquema disponible:
            {schema_context}

            Relaciones sugeridas:
            {relation_hints}
            {ctx_block}
        """.strip()

        content = self._call_groq_for_sql(prompt)
        sql = self._extract_sql(content)

        if not sql:
            raise ValueError(f"El modelo no devolvió SQL válido. Respuesta: {content[:400]}")

        return {"sql": sql, "explanation": "SQL generado a partir de la pregunta del usuario."}

    def fix_sql(
        self,
        question: str,
        schema_context: str,
        relation_hints: str,
        previous_sql: str,
        db_error: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        ctx_block = ""
        if context:
            ctx_block = f"\nContexto adicional:\n{context}\n"

        prompt = f"""
            Corrige una consulta SQL para PostgreSQL.

            REGLAS OBLIGATORIAS:
            - Devuelve SOLO una consulta SQL.
            - SOLO se permite SELECT o WITH ... SELECT.
            - Usa únicamente tablas y columnas del esquema proporcionado.
            - SIEMPRE referencia tablas como public.<tabla>.
            - NO uses information_schema ni pg_catalog.
            - Si falta LIMIT explícito, agrega LIMIT 200.
            - No inventes tablas ni columnas.

            Pregunta original:
            {question}

            Esquema disponible:
            {schema_context}

            Relaciones sugeridas:
            {relation_hints}

            SQL anterior (falló):
            {previous_sql}

            Error de PostgreSQL:
            {db_error}
            {ctx_block}
        """.strip()

        content = self._call_groq_for_sql(prompt)
        sql = self._extract_sql(content)

        if not sql:
            raise ValueError(f"No se pudo corregir el SQL. Respuesta: {content[:400]}")

        return {"sql": sql, "explanation": "SQL corregido a partir del error del motor de base de datos."}
