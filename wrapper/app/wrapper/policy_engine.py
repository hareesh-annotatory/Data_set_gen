import yaml
from pathlib import Path
from typing import Any, Dict

POLICY_PATH = Path(__file__).resolve().parents[1] / "policy" / "wrapper_policy_v1.yaml"

def load_policy() -> Dict[str, Any]:
    with open(POLICY_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
