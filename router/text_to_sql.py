from fastapi import APIRouter, Depends

from models import BaseResponse
from dependencies import get_text_to_sql_manager
from models import TextToSQLRequest
from managers.text_to_sql import TextToSQLManager
from schema_registry import get_schema_bundle

router = APIRouter()



@router.get("/schema", response_model=BaseResponse)
def get_schema():
    b = get_schema_bundle()
    return BaseResponse(
        is_success=True,
        message="Schema cargado desde schema_public.json",
        data={
            "tables_count": len(b.allowed_tables),
            "tables": b.allowed_tables,
            "relation_hints": b.relation_hints,
        },
    )



@router.post("/dry-run")
def dry_run(
    req: TextToSQLRequest,
    manager: TextToSQLManager = Depends(get_text_to_sql_manager),
):
    return manager.dry_run(question=req.question, context=req.context)


@router.post("/text-to-sql")
def text_to_sql(
    req: TextToSQLRequest,
    manager: TextToSQLManager = Depends(get_text_to_sql_manager),
):
    return manager.execute(question=req.question, context=req.context)
