"""Generate a self-contained HTML lab report."""

from __future__ import annotations

import html
import json

from sigil.models import RunScore
from sigil.store import LabStore


def build_report(store: LabStore, score: RunScore | None = None) -> str:
    meta = store.read_meta()
    if score is None and meta.last_run_id:
        path = store.runs_dir / meta.last_run_id / "scores.json"
        if path.is_file():
            score = RunScore.from_dict(json.loads(path.read_text(encoding="utf-8")))

    versions = store.list_versions()
    history = meta.history or []

    rows = ""
    if score:
        for c in score.case_results:
            failed_w = [
                r.assertion for r in c.with_skill.assertion_results if not r.passed
            ]
            rows += f"""
            <tr>
              <td><code>{html.escape(c.case_id)}</code></td>
              <td class="num">{c.with_skill.score:.1f}</td>
              <td class="num">{c.without_skill.score:.1f}</td>
              <td class="num">{c.with_skill.score - c.without_skill.score:+.1f}</td>
              <td class="muted">{html.escape('; '.join(failed_w) or '—')}</td>
            </tr>"""

    hist_points = ""
    for h in history:
        hist_points += (
            f"<li>v{h.get('version')} · "
            f"with {h.get('with_skill_mean')} · "
            f"base {h.get('without_skill_mean')} · "
            f"lift {h.get('lift')}</li>"
        )

    ship = meta.status == "shipped" or (
        score is not None and score.with_skill_mean >= meta.ship_threshold
    )
    badge = "SHIPPED" if ship else meta.status.upper()
    with_mean = score.with_skill_mean if score else meta.best_score
    without_mean = score.without_skill_mean if score else 0
    lift = score.lift if score else 0

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Sigil · {html.escape(meta.name)}</title>
<style>
  :root {{
    --bg: #0b0d10;
    --panel: #12161c;
    --border: #232a33;
    --text: #e8eef5;
    --muted: #8b98a8;
    --accent: #5eead4;
    --warn: #fbbf24;
    --good: #4ade80;
    --bad: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif;
    background: radial-gradient(1200px 600px at 10% -10%, #14302b 0%, transparent 50%),
                radial-gradient(900px 500px at 100% 0%, #1a2030 0%, transparent 45%),
                var(--bg);
    color: var(--text); line-height: 1.5; padding: 2rem;
  }}
  .wrap {{ max-width: 960px; margin: 0 auto; }}
  h1 {{ font-size: 1.6rem; margin: 0 0 0.25rem; letter-spacing: -0.02em; }}
  .sub {{ color: var(--muted); margin-bottom: 1.5rem; }}
  .badge {{
    display: inline-block; font-size: 0.75rem; font-weight: 700;
    padding: 0.2rem 0.55rem; border-radius: 999px;
    background: {('#134e3a' if ship else '#3b2f10')};
    color: {('var(--good)' if ship else 'var(--warn)')};
    border: 1px solid {('#166534' if ship else '#854d0e')};
  }}
  .grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 0.75rem; margin: 1.25rem 0 1.75rem;
  }}
  .card {{
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 12px; padding: 1rem 1.1rem;
  }}
  .card .label {{ color: var(--muted); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.06em; }}
  .card .value {{ font-size: 1.6rem; font-weight: 700; margin-top: 0.2rem; font-variant-numeric: tabular-nums; }}
  .lift {{ color: var(--accent); }}
  table {{
    width: 100%; border-collapse: collapse; background: var(--panel);
    border: 1px solid var(--border); border-radius: 12px; overflow: hidden;
  }}
  th, td {{ text-align: left; padding: 0.7rem 0.85rem; border-bottom: 1px solid var(--border); font-size: 0.92rem; }}
  th {{ color: var(--muted); font-weight: 600; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em; }}
  tr:last-child td {{ border-bottom: 0; }}
  .num {{ font-variant-numeric: tabular-nums; }}
  .muted {{ color: var(--muted); font-size: 0.85rem; }}
  h2 {{ font-size: 1rem; margin: 2rem 0 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; }}
  ul {{ margin: 0; padding-left: 1.1rem; color: var(--muted); }}
  footer {{ margin-top: 2.5rem; color: var(--muted); font-size: 0.8rem; }}
  code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.85em; }}
</style>
</head>
<body>
  <div class="wrap">
    <div class="badge">{html.escape(badge)}</div>
    <h1>{html.escape(meta.name)}</h1>
    <p class="sub">{html.escape(meta.description or 'Sigil lab report')} · threshold {meta.ship_threshold} · best v{meta.best_version}</p>

    <div class="grid">
      <div class="card"><div class="label">With skill</div><div class="value">{with_mean:.1f}</div></div>
      <div class="card"><div class="label">Base model</div><div class="value">{without_mean:.1f}</div></div>
      <div class="card"><div class="label">Lift</div><div class="value lift">{lift:+.1f}</div></div>
      <div class="card"><div class="label">Cases</div><div class="value">{score.passed_cases if score else '—'}/{score.total_cases if score else '—'}</div></div>
    </div>

    <h2>Per-case scores</h2>
    <table>
      <thead>
        <tr>
          <th>Case</th><th>With skill</th><th>Base</th><th>Δ</th><th>Failed assertions</th>
        </tr>
      </thead>
      <tbody>
        {rows or '<tr><td colspan="5" class="muted">No run data yet. Run sigil run.</td></tr>'}
      </tbody>
    </table>

    <h2>Version history</h2>
    <ul>
      {hist_points or '<li class="muted">No runs recorded.</li>'}
    </ul>
    <p class="muted" style="margin-top:0.75rem">Versions on disk: {', '.join(f'v{v}' for v in versions) or 'none'}</p>

    <footer>Sigil · Crimson Horizon · local lab report. Dry-run scores are scripted. Live scores are one model grading another on the locked cases.</footer>
  </div>
</body>
</html>
"""
    return page


def write_report(store: LabStore, score: RunScore | None = None) -> str:
    page = build_report(store, score=score)
    store.report_path.write_text(page, encoding="utf-8")
    return str(store.report_path)
