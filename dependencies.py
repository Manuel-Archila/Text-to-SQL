import os

from fastapi import Depends
from managers.text_to_sql import TextToSQLManager
from sql_generator import SQLGenerator
from groq import Groq


def get_sql_generator() -> SQLGenerator:
    groq = Groq(api_key=os.getenv("GROQ_API_KEY", ""))
    return SQLGenerator(groq_client=groq)

def get_text_to_sql_manager(sql_generator: SQLGenerator = Depends(get_sql_generator)) -> TextToSQLManager:
    return TextToSQLManager(sql_generator)