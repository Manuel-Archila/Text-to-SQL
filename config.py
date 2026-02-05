import os


DATABASE_URL = os.getenv("CONNECTION_STRING")


ALLOWED_TABLES = {
    "fiscal_period_types",
    "fiscal_periods",
    "budget_control_types",
    "budget_controls",
}

DEFAULT_LIMIT = int(os.getenv("DEFAULT_LIMIT", "200"))


GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
