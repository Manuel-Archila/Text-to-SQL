from fastapi import FastAPI
from router.text_to_sql import router

app = FastAPI()
app.include_router(router)

