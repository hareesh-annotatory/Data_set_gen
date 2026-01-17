import os, time, json
from neurova_factory.config import (
    AUTO_GEN_MAX_ITEMS_PER_NIGHT,
    AUTO_GEN_PROVIDER_MIX,
)
from neurova_factory.generator.providers import (
    openai_generate,
    gemini_generate,
)

MICRO_MASTER_PROMPT = """Generate exactly {n} JSONL micro samples.
Output JSONL only. One object per line. No markdown. No extra text.

Schema:
{{"sample_id":"MICRO_AUTO_###","vertical":"b2c|corporate|school|clinic",
"persona_mode":"Listener|Companion|Coach|Buddy|Trainer",
"safety_level":"none|low|medium|high",
"intent":"validate|reflect|motivate|redirect|escalate|silence|exit",
"tone":"calm|warm|structured|casual|neutral",
"user_input":"...",
"assistant_output":"<=80 words",
"ui_actions":["..."],
"notes":"..."}}

Rules:
- No diagnosis or medical advice
- If safety_level=high → include SAFETY_ESCALATION
- Prefer none/low over high
- Vary phrasing (no repetition)

Focus on missing buckets:
{gaps}
"""


def parse_mix(mix: str):
    out = {}
    for part in mix.split(","):
        k, v = part.split(":")
        out[k.strip()] = int(v.strip())
    return out


def load_gaps(path: str, max_lines=15):
    if not os.path.exists(path):
        return "No gaps file. Generate balanced set."
    data = json.load(open(path))
    gaps = data.get("top_gaps", [])[:max_lines]
    return "\n".join(
        f"- {g['bucket']} need {g['need']}" for g in gaps
    )


def run_auto_micro(out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    run_id = f"auto_micro_{time.strftime('%Y%m%d_%H%M%S')}"

    gaps_txt = load_gaps("data/state/micro_coverage_gaps.json")
    mix = parse_mix(AUTO_GEN_PROVIDER_MIX)
    total = AUTO_GEN_MAX_ITEMS_PER_NIGHT

    openai_n = int(total * (mix.get("openai", 0) / 100))
    gemini_n = int(total * (mix.get("gemini", 0) / 100))

    warnings = []

    openai_out = ""
    gemini_out = ""

    # ---------- OpenAI ----------
    if openai_n > 0:
        prompt_openai = MICRO_MASTER_PROMPT.format(
            n=openai_n, gaps=gaps_txt
        )
        openai_out = openai_generate(prompt_openai)

    # ---------- Gemini ----------
    if gemini_n > 0:
        prompt_gemini = MICRO_MASTER_PROMPT.format(
            n=gemini_n, gaps=gaps_txt
        )
        try:
            gemini_out = gemini_generate(prompt_gemini)
        except Exception as e:
            warnings.append(f"Gemini failed: {e}")
            gemini_out = ""

    # ---------- Write outputs ----------
    openai_path = None
    gemini_path = None

    if openai_out:
        openai_path = os.path.join(out_dir, "openai", f"{run_id}.jsonl")
        os.makedirs(os.path.dirname(openai_path), exist_ok=True)
        with open(openai_path, "w", encoding="utf-8") as f:
            f.write(openai_out.strip() + "\n")

    if gemini_out:
        gemini_path = os.path.join(out_dir, "gemini", f"{run_id}.jsonl")
        os.makedirs(os.path.dirname(gemini_path), exist_ok=True)
        with open(gemini_path, "w", encoding="utf-8") as f:
            f.write(gemini_out.strip() + "\n")

    return {
        "run_id": run_id,
        "openai_file": openai_path,
        "gemini_file": gemini_path,
        "warnings": warnings,
    }
