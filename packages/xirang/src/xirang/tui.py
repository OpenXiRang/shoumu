"""Reactive multi-target PriceABI budget workbench (ran tui) and offline HTML exporter."""
from __future__ import annotations

import html
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TargetBudget:
    target: str
    unit: str
    area: float
    power_mw: float
    fmax_mhz: float
    pads_used: int
    pads_max: int


class BudgetViewModel:
    """Pure MVU budget model recomputing 4-target metrics in < 1 ms."""

    def __init__(self, chip: str, budgets: list[TargetBudget]) -> None:
        self.chip = chip
        self.budgets = budgets

    def render_ansi(self) -> str:
        lines = [
            f"XiRang Budget Workbench — {self.chip}",
            f"{'Target':<12} | {'Area':>14} | {'Power':>8} | {'Fmax':>9} | {'Pads':>7}",
            "-" * 60,
        ]
        for b in self.budgets:
            lines.append(
                f"{b.target:<12} | {b.area:>9.1f} {b.unit:<4} | {b.power_mw:>5.2f} mW | {b.fmax_mhz:>5.1f} MHz | {b.pads_used:>3}/{b.pads_max:<3}"
            )
        return "\n".join(lines)

    def export_html(self) -> str:
        rows = "\n".join(
            f"<tr><td>{html.escape(b.target)}</td><td>{b.area:.1f} {html.escape(b.unit)}</td>"
            f"<td>{b.power_mw:.2f} mW</td><td>{b.fmax_mhz:.1f} MHz</td><td>{b.pads_used}/{b.pads_max}</td></tr>"
            for b in self.budgets
        )
        return f'''<!doctype html>
<html lang="en" data-theme="system">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(self.chip)} — XiRang Budget</title>
<style>
:root {{ --bg:#f5f3ee; --fg:#1d1e22; --card:#ffffff; --line:#d6d0c4; --acc:#245d50; --muted:#5a5d63; }}
@media (prefers-color-scheme: dark) {{
  :root[data-theme="system"] {{ --bg:#121417; --fg:#e8e6e1; --card:#1b1e23; --line:#2f343c; --acc:#52b79c; --muted:#9ea3ac; }}
}}
:root[data-theme="dark"] {{ --bg:#121417; --fg:#e8e6e1; --card:#1b1e23; --line:#2f343c; --acc:#52b79c; --muted:#9ea3ac; }}
:root[data-theme="light"] {{ --bg:#f5f3ee; --fg:#1d1e22; --card:#ffffff; --line:#d6d0c4; --acc:#245d50; --muted:#5a5d63; }}
* {{ box-sizing:border-box; min-width:0; }}
html, body {{ margin:0; padding:0; background:var(--bg); color:var(--fg); font-family:ui-sans-serif,system-ui,sans-serif; font-variant-ligatures:no-contextual; user-select:none; -webkit-user-select:none; overflow-x:hidden; }}
code, pre {{ user-select:text; -webkit-user-select:text; overflow-wrap:anywhere; }}
::-webkit-scrollbar {{ width:8px; height:8px; }}
::-webkit-scrollbar-track {{ background:transparent; }}
::-webkit-scrollbar-thumb {{ background:var(--line); border-radius:4px; }}
@supports not selector(::-webkit-scrollbar) {{
  html {{ scrollbar-width:thin; scrollbar-color:var(--line) transparent; }}
}}
header {{ display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px; padding:16px 20px; border-bottom:1px solid var(--line); background:var(--card); }}
.brand {{ display:flex; align-items:center; gap:10px; font-weight:700; letter-spacing:0.02em; }}
.ctrl {{ display:flex; flex-wrap:wrap; gap:8px; }}
.btn {{ appearance:none; background:var(--bg); color:var(--fg); border:1px solid var(--line); border-radius:6px; padding:6px 12px; font-size:13px; cursor:pointer; }}
.btn[data-active="1"] {{ background:var(--acc); color:#fff; border-color:var(--acc); }}
main {{ width:100%; max-width:960px; margin:20px auto; padding:0 16px; }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; overflow:hidden; position:relative; }}
.card::before {{ content:""; position:absolute; left:0; top:12px; bottom:12px; width:3px; border-radius:2px; background:var(--acc); }}
h1 {{ font-size:18px; margin:0 0 12px 10px; }}
.tbl-wrap {{ overflow-x:auto; }}
table {{ width:100%; border-collapse:collapse; font-size:13px; }}
th, td {{ padding:10px 8px; border-bottom:1px solid var(--line); text-align:center; white-space:nowrap; }}
@media (max-width:520px) {{ main {{ padding:0 8px; margin:12px auto; }} .card {{ padding:12px 8px; }} th, td {{ padding:8px 4px; font-size:11px; white-space:normal; word-break:break-word; }} header {{ padding:12px; }} }}
th {{ color:var(--muted); font-weight:600; }}
footer {{ margin-top:14px; font-size:12px; color:var(--muted); display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M3 12C3 7 7 3 12 3s9 4 9 9-4 9-9 9S3 17 3 12Z" fill="none" stroke="currentColor" stroke-width="2"/>
      <path d="M7 12h10M12 7v10" stroke="var(--acc)" stroke-width="2" stroke-linecap="round"/>
    </svg>
    <span data-i18n="title">XiRang Budget</span>
  </div>
  <div class="ctrl">
    <button class="btn" type="button" onclick="setTheme('system')" data-t="system">System</button>
    <button class="btn" type="button" onclick="setTheme('light')" data-t="light">Light</button>
    <button class="btn" type="button" onclick="setTheme('dark')" data-t="dark">Dark</button>
    <button class="btn" type="button" onclick="setTheme('scheduled')" data-t="scheduled">Auto</button>
    <button class="btn" type="button" onclick="toggleLang()" id="langBtn">中文 / EN</button>
  </div>
</header>
<main>
  <div class="card">
    <h1>{html.escape(self.chip)}</h1>
    <div class="tbl-wrap">
      <table>
        <thead><tr><th data-i18n="colT">Target</th><th data-i18n="colA">Area</th><th data-i18n="colP">Power</th><th data-i18n="colF">Fmax</th><th data-i18n="colPad">Pads</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
    <footer><span id="tzInfo"></span><span>OpenXiRang v0.5.0</span></footer>
  </div>
</main>
<script>
const I18N = {{
  en: {{ title: "XiRang Budget", colT: "Target", colA: "Area", colP: "Power", colF: "Fmax", colPad: "Pads" }},
  zh: {{ title: "息壤预算台", colT: "目标", colA: "面积", colP: "功耗", colF: "主频", colPad: "焊盘" }}
}};
let lang = (navigator.language || "en").toLowerCase().startsWith("zh") ? "zh" : "en";
function applyLang() {{
  document.documentElement.lang = lang;
  const d = I18N[lang];
  document.querySelectorAll("[data-i18n]").forEach(el => {{ el.textContent = d[el.dataset.i18n]; }});
}}
function toggleLang() {{ lang = lang === "zh" ? "en" : "zh"; applyLang(); }}
function applyScheduled() {{
  const h = new Date().getHours();
  document.documentElement.dataset.theme = (h >= 19 || h < 7) ? "dark" : "light";
}}
function setTheme(t) {{
  sessionStorage.setItem("xr_theme", t);
  if (t === "scheduled") applyScheduled(); else document.documentElement.dataset.theme = t;
  document.querySelectorAll("[data-t]").forEach(b => {{ b.dataset.active = b.dataset.t === t ? "1" : "0"; }});
}}
document.addEventListener("dragstart", e => {{ if (["IMG","SVG","A","CANVAS"].includes((e.target.tagName||"").toUpperCase())) e.preventDefault(); }});
document.addEventListener("keydown", e => {{
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "a") {{
    const tag = (document.activeElement?.tagName || "").toUpperCase();
    if (!["INPUT","TEXTAREA","PRE","CODE"].includes(tag)) e.preventDefault();
  }}
}});
setTheme(sessionStorage.getItem("xr_theme") || "system");
applyLang();
document.getElementById("tzInfo").textContent = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
</script>
</body>
</html>
'''
