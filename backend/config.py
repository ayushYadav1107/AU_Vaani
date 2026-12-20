"""Paths and settings. Values can be overridden in a .env file at the project root."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
KB_DIR = ROOT / "kb"
FRONTEND_DIR = ROOT / "web" / "dist"  # React build: cd web && npm ci && npm run build


def _load_env_file():
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()

AUDIT_DB = Path(os.environ.get("AUDIT_DB", DATA_DIR / "audit.db"))
CONFIRM_TTL_SECONDS = int(os.environ.get("CONFIRM_TTL_SECONDS", 90))
MAX_AUTH_ATTEMPTS = int(os.environ.get("MAX_AUTH_ATTEMPTS", 3))
LOW_CONFIDENCE_LIMIT = int(os.environ.get("LOW_CONFIDENCE_LIMIT", 2))
# Dashboard "agent effort saved" estimate. Assumptions, shown next to the number: average agent handle time for a
# call Vaani resolves alone, and agent time a warm transfer saves (no re-verification or re-explaining).
AGENT_AHT_MIN = float(os.environ.get("AGENT_AHT_MIN", 4))
HANDOFF_SAVED_MIN = float(os.environ.get("HANDOFF_SAVED_MIN", 1))
SIMULATED_BANK_LATENCY_MS = (int(os.environ.get("BANK_LATENCY_MIN_MS", 30)), int(os.environ.get("BANK_LATENCY_MAX_MS", 90)))

# Optional LLM. Leave unset to run fully offline on the rule-based engine.
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "").lower()  # "groq" | "openai" | "anthropic" | "bedrock" | ""
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")  # any service that speaks the OpenAI format
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")  # free keys: https://console.groq.com/keys
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
# Amazon Bedrock (on-demand). Credentials come from the AWS SSO profile (AWS_PROFILE) locally or the Lambda role
# in AWS: no keys in code or .env. Any Converse-capable model ID or inference profile works.
AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1")
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "apac.amazon.nova-lite-v1:0")
# Cost guard: hard cap on LLM calls per server process (a public demo URL must not run up the team budget).
LLM_MAX_CALLS = int(os.environ.get("LLM_MAX_CALLS", 2000))
