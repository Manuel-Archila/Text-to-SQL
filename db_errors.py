import re

def to_user_friendly_message(err: str) -> str:
    e = (err or "").strip()

    if "does not exist" in e and "column" in e:
        # column "x" does not exist
        m = re.search(r'column "([^"]+)" does not exist', e, flags=re.I)
        col = m.group(1) if m else "una columna"
        return f"La consulta usa {col} pero esa columna no existe en el esquema permitido."

    if "does not exist" in e and ("relation" in e or "table" in e):
        m = re.search(r'relation "([^"]+)" does not exist', e, flags=re.I)
        tbl = m.group(1) if m else "una tabla"
        return f"La consulta intenta usar {tbl} pero esa tabla no existe o no está permitida."

    if "syntax error" in e:
        return "La consulta generada tiene un error de sintaxis SQL."

    if "operator does not exist" in e:
        return "La consulta usa un operador incompatible con los tipos de datos (posible problema de casteo)."

    if "permission denied" in e:
        return "La base de datos negó permisos para ejecutar esa consulta (usuario sin permisos)."

    return "No se pudo ejecutar la consulta en la base de datos. Revisa el SQL generado."
