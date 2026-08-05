"""Config health check for SkillForge."""

from __future__ import annotations

from skillforge.llm import config_from_env
from skillforge.store import home_dir, list_labs


def collect_health() -> dict:
    """Gather config + lab home status (never raises on missing API key)."""
    cfg = config_from_env()
    home = home_dir()
    try:
        labs = list_labs()
    except OSError:
        labs = []
    return {
        "home": str(home),
        "lab_count": len(labs),
        "api_key": bool(cfg.get("api_key")),
        "base_url": cfg.get("base_url") or "",
        "model": cfg.get("model") or "",
        "judge": cfg.get("judge_model") or "",
    }


def format_health(health: dict | None = None) -> str:
    h = health if health is not None else collect_health()
    api = "yes" if h["api_key"] else "no"
    lines = [
        "skillforge doctor",
        f"  home:     {h['home']}",
        f"  labs:     {h['lab_count']}",
        f"  api_key:  {api}",
        f"  base_url: {h['base_url']}",
        f"  model:    {h['model']}",
        f"  judge:    {h['judge']}",
    ]
    return "\n".join(lines)


def run_doctor() -> int:
    """Print config health and always exit 0."""
    print(format_health())
    return 0
