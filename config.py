# Configurations (paths, API keys, model settings)
import os

FINAGENTX_ENV: str = os.getenv("FINAGENTX_ENV", "developer")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
