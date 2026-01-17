import os
from dotenv import load_dotenv

load_dotenv()

def env(key: str, default=None):
    v = os.getenv(key)
    return v if v is not None and v != "" else default

# STORAGE
DATA_DIR = env("DATA_DIR", "./data")
STORAGE_BACKEND = env("STORAGE_BACKEND", "local")

# OPENAI
OPENAI_API_KEY = env("OPENAI_API_KEY")
OPENAI_MODEL = env("OPENAI_MODEL", "gpt-4o-mini")

# GEMINI
GEMINI_API_KEY = env("GEMINI_API_KEY")
GEMINI_MODEL = env("GEMINI_MODEL", "models/gemini-1.5-flash")

# RUN CONTROL
RUN_ID_PREFIX = env("RUN_ID_PREFIX", "run")
DEFAULT_TRAIN_SPLIT = float(env("DEFAULT_TRAIN_SPLIT", 0.80))
DEFAULT_SEED = int(env("DEFAULT_SEED", 42))

# GENERATION CONTROL
AUTO_GEN_ENABLED = env("AUTO_GEN_ENABLED", "true").lower() == "true"
AUTO_GEN_MAX_ITEMS_PER_NIGHT = int(env("AUTO_GEN_MAX_ITEMS_PER_NIGHT", 80))
AUTO_GEN_PROVIDER_MIX = env("AUTO_GEN_PROVIDER_MIX", "openai:60,gemini:40")

# OPTIONAL S3
S3_BUCKET = env("S3_BUCKET")
S3_PREFIX = env("S3_PREFIX", "neurova-data-factory")
AWS_REGION = env("AWS_REGION", "ap-south-1")
