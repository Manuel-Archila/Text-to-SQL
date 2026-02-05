from schema_registry import get_schema_bundle

def build_schema_context() -> str:
    return get_schema_bundle().schema_context

def get_relation_hints() -> str:
    return get_schema_bundle().relation_hints
