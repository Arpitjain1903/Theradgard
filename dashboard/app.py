"""
ThreadGuard — Gradio Dashboard
Tabs:
  1. 📊 Overview     — KPI cards + violation pie + severity bar
  2. 🗺️  Case Map     — India Folium heatmap (rendered as HTML)
  3. 📋 Case List    — Filterable table of all cases
  4. 🔍 Case Detail  — Drill into a single case + complaint preview
  5. 🎙️  Submit Case  — Worker interface: text or audio → full pipeline
"""

import sys
import os

# Ensure project root (parent of dashboard/) is on sys.path
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import gradio as gr
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import folium
import requests
import json
import time
from io import StringIO

from dashboard.data_loader import get_all_cases, get_summary_stats

# ── Backend URL ───────────────────────────────────────────────────────────────
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# ── Backend readiness helper ──────────────────────────────────────────────────
def _get_backend_status() -> dict:
    """Hit /api/warmup and return the JSON payload, or a synthetic error dict."""
    try:
        resp = requests.get(f"{BACKEND_URL}/api/warmup", timeout=5)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"status": "unreachable", "models": {}}
    except Exception as exc:
        return {"status": f"error: {exc}", "models": {}}


def build_backend_status_html() -> str:
    """Return a colour-coded HTML banner showing model readiness."""
    info = _get_backend_status()
    status = info.get("status", "unknown")
    models = info.get("models", {})

    if status == "ready":
        colour, icon, label = "#10B981", "✅", "Backend ready — all models loaded"
    elif status == "warming_up":
        colour, icon, label = "#F59E0B", "⏳", "Backend warming up — models loading (30–90 s)"
    elif status == "unreachable":
        colour, icon, label = "#EF4444", "❌", "Backend unreachable — start FastAPI first"
    else:
        colour, icon, label = "#94A3B8", "ℹ️", f"Backend status: {status}"

    rows = ""
    for name, meta in models.items():
        ready = meta.get("ready", False)
        rows += (
            f"<span style='margin-right:16px'>"
            f"{'✅' if ready else '⏳'} <b>{name}</b>"
            f"</span>"
        )

    return f"""
<div style="background:#1E293B;border:1px solid {colour}33;border-radius:10px;
            padding:12px 16px;margin-bottom:10px;display:flex;align-items:center;gap:12px">
  <span style="font-size:20px">{icon}</span>
  <div>
    <div style="color:{colour};font-weight:700;font-size:14px">{label}</div>
    <div style="color:#94A3B8;font-size:12px;margin-top:4px">{rows or 'No model info available'}</div>
  </div>
</div>
"""

# ── Load data once ────────────────────────────────────────────────────────────
CASES = get_all_cases()
STATS = get_summary_stats(CASES)
DF = pd.DataFrame(CASES)

# ── Color palette ─────────────────────────────────────────────────────────────
CATEGORY_COLORS = {
    "WAGE_THEFT":          "#EF4444",
    "FORCED_OVERTIME":     "#F97316",
    "VERBAL_ABUSE":        "#8B5CF6",
    "CONTRACT_VIOLATION":  "#3B82F6",
    "ILLEGAL_DEDUCTION":   "#10B981",
}
SEVERITY_COLORS = {"HIGH": "#EF4444", "MEDIUM": "#F59E0B", "LOW": "#10B981"}
STATUS_COLORS = {
    "PENDING_REVIEW":       "#F59E0B",
    "UNDER_INVESTIGATION":  "#3B82F6",
    "RESOLVED":             "#10B981",
    "ESCALATED":            "#EF4444",
}

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 1: Overview
# ─────────────────────────────────────────────────────────────────────────────

def build_kpi_html(stats: dict) -> str:
    return f"""
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:8px">
  <div style="background:#1E293B;border:1px solid #334155;border-radius:12px;padding:20px;text-align:center">
    <div style="font-size:36px;font-weight:800;color:#60A5FA">{stats['total']}</div>
    <div style="color:#94A3B8;font-size:13px;margin-top:4px">Total Cases</div>
  </div>
  <div style="background:#1E293B;border:1px solid #334155;border-radius:12px;padding:20px;text-align:center">
    <div style="font-size:36px;font-weight:800;color:#F87171">{stats['high_count']}</div>
    <div style="color:#94A3B8;font-size:13px;margin-top:4px">HIGH Severity</div>
  </div>
  <div style="background:#1E293B;border:1px solid #334155;border-radius:12px;padding:20px;text-align:center">
    <div style="font-size:36px;font-weight:800;color:#FBBF24">{stats['pending_count']}</div>
    <div style="color:#94A3B8;font-size:13px;margin-top:4px">Pending Review</div>
  </div>
  <div style="background:#1E293B;border:1px solid #334155;border-radius:12px;padding:20px;text-align:center">
    <div style="font-size:36px;font-weight:800;color:#34D399">{len(set(c['district'] for c in CASES))}</div>
    <div style="color:#94A3B8;font-size:13px;margin-top:4px">Districts Affected</div>
  </div>
</div>
"""

def build_violation_pie() -> go.Figure:
    cats = list(STATS["by_category"].keys())
    vals = list(STATS["by_category"].values())
    colors = [CATEGORY_COLORS.get(c, "#64748B") for c in cats]
    fig = go.Figure(go.Pie(
        labels=[c.replace("_", " ").title() for c in cats],
        values=vals,
        marker_colors=colors,
        hole=0.45,
        textinfo="label+percent",
        textfont_size=12,
    ))
    fig.update_layout(
        paper_bgcolor="#0F172A", plot_bgcolor="#0F172A",
        font_color="#E2E8F0",
        showlegend=False,
        margin=dict(t=30, b=10, l=10, r=10),
        title=dict(text="Violations by Category", font_color="#94A3B8", font_size=14),
    )
    return fig

def build_severity_bar() -> go.Figure:
    sevs = list(STATS["by_severity"].keys())
    vals = list(STATS["by_severity"].values())
    colors = [SEVERITY_COLORS.get(s, "#64748B") for s in sevs]
    fig = go.Figure(go.Bar(
        x=sevs, y=vals,
        marker_color=colors,
        text=vals, textposition="outside",
        textfont_color="#E2E8F0",
    ))
    fig.update_layout(
        paper_bgcolor="#0F172A", plot_bgcolor="#0F172A",
        font_color="#E2E8F0",
        xaxis=dict(showgrid=False, color="#94A3B8"),
        yaxis=dict(showgrid=True, gridcolor="#1E293B", color="#94A3B8"),
        margin=dict(t=40, b=10, l=10, r=10),
        title=dict(text="Cases by Severity", font_color="#94A3B8", font_size=14),
    )
    return fig

def build_status_bar() -> go.Figure:
    statuses = list(STATS["by_status"].keys())
    vals = list(STATS["by_status"].values())
    colors = [STATUS_COLORS.get(s, "#64748B") for s in statuses]
    fig = go.Figure(go.Bar(
        x=[s.replace("_", " ").title() for s in statuses],
        y=vals,
        marker_color=colors,
        text=vals, textposition="outside",
        textfont_color="#E2E8F0",
    ))
    fig.update_layout(
        paper_bgcolor="#0F172A", plot_bgcolor="#0F172A",
        font_color="#E2E8F0",
        xaxis=dict(showgrid=False, color="#94A3B8"),
        yaxis=dict(showgrid=True, gridcolor="#1E293B", color="#94A3B8"),
        margin=dict(t=40, b=10, l=10, r=10),
        title=dict(text="Cases by Status", font_color="#94A3B8", font_size=14),
    )
    return fig

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 2: Case Map
# ─────────────────────────────────────────────────────────────────────────────

def build_map_html() -> str:
    m = folium.Map(
        location=[20.5937, 78.9629],
        zoom_start=5,
        tiles="CartoDB dark_matter",
    )
    for case in CASES:
        color = SEVERITY_COLORS.get(case["severity"], "gray")
        folium.CircleMarker(
            location=[case["lat"], case["lon"]],
            radius=10,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.85,
            popup=folium.Popup(
                f"<b>{case['case_id']}</b><br>"
                f"{case['category'].replace('_', ' ').title()}<br>"
                f"District: {case['district']}<br>"
                f"Severity: <b style='color:{color}'>{case['severity']}</b><br>"
                f"Status: {case['status'].replace('_', ' ').title()}",
                max_width=220,
            ),
            tooltip=f"{case['case_id']} \u2014 {case['district']}",
        ).add_to(m)

    # Legend
    legend_html = """
    <div style="position:fixed;bottom:30px;left:30px;background:#1E293B;
                border-radius:8px;padding:12px;font-size:12px;color:#E2E8F0;z-index:1000">
      <b>Severity</b><br>
      <span style="color:#EF4444">&#9679;</span> HIGH &nbsp;
      <span style="color:#F59E0B">&#9679;</span> MEDIUM &nbsp;
      <span style="color:#10B981">&#9679;</span> LOW
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # ── Folium blank-tab fix ──────────────────────────────────────────────────
    # Gradio renders tabs lazily; the folium iframe may initialise before the
    # containing tab is visible, leaving the map blank.  We inject a small
    # script that uses IntersectionObserver to force a Leaflet invalidateSize()
    # call the first time the map container enters the viewport.
    fix_script = """
    <script>
    (function() {
      function fixMap() {
        var iframes = document.querySelectorAll('iframe');
        iframes.forEach(function(f) {
          try {
            var win = f.contentWindow;
            if (win && win.document) {
              var maps = win.document.querySelectorAll('.leaflet-container');
              maps.forEach(function(el) {
                // trigger Leaflet's resize handler
                el.dispatchEvent(new Event('resize'));
              });
            }
          } catch(e) {}
        });
      }
      // Fire on tab visibility via MutationObserver
      var observer = new MutationObserver(function() { setTimeout(fixMap, 200); });
      observer.observe(document.body, { subtree: true, attributes: true,
                                        attributeFilter: ['style', 'class'] });
      // Also fire after initial load
      window.addEventListener('load', function() { setTimeout(fixMap, 500); });
    })();
    </script>
    """
    m.get_root().html.add_child(folium.Element(fix_script))

    return m._repr_html_()

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 3: Case List
# ─────────────────────────────────────────────────────────────────────────────

def get_case_table(category_filter: str, severity_filter: str) -> pd.DataFrame:
    df = DF.copy()
    if category_filter != "All":
        df = df[df["category"] == category_filter]
    if severity_filter != "All":
        df = df[df["severity"] == severity_filter]
    return df[["case_id", "category", "severity", "district", "status", "timestamp", "threat_detected"]].rename(columns={
        "case_id":        "Case ID",
        "category":       "Violation",
        "severity":       "Severity",
        "district":       "District",
        "status":         "Status",
        "timestamp":      "Reported At",
        "threat_detected":"Threat?",
    })

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 4: Case Detail
# ─────────────────────────────────────────────────────────────────────────────

def get_case_detail(case_id: str) -> tuple:
    match = [c for c in CASES if c["case_id"] == case_id]
    if not match:
        return "❌ Case not found.", "", ""
    c = match[0]

    info_md = f"""
## {c['case_id']} — {c['category'].replace('_', ' ').title()}

| Field | Value |
|-------|-------|
| **District** | {c['district']} |
| **Severity** | {c['severity']} |
| **Status** | {c['status'].replace('_', ' ').title()} |
| **Reported At** | {c['timestamp']} |
| **Language** | {c['language'].upper()} |
| **Threat Detected** | {'⚠️ Yes' if c['threat_detected'] else 'No'} |
"""

    transcript_md = f"### Transcript\n\n> {c['transcript']}"

    complaint_en = f"""FORMAL LABOUR COMPLAINT — THREADGUARD SYSTEM
Case ID   : {c['case_id']}
District  : {c['district']}
Category  : {c['category'].replace('_', ' ').title()}
Severity  : {c['severity']}

Dear Sir/Madam,

This complaint is filed on behalf of a garment factory worker (identity
protected) regarding a labour violation at a factory in {c['district']}.

The worker reported: "{c['transcript'][:120]}..."

⚠️ AI-generated — requires NGO caseworker review before official submission.

— ThreadGuard Autonomous Complaint System"""

    return info_md, transcript_md, complaint_en

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 5: Worker Submit Interface
# ─────────────────────────────────────────────────────────────────────────────

def submit_text_complaint(text: str, district: str) -> str:
    if not text or not text.strip():
        return "⚠️ Please describe the incident before submitting."
    try:
        resp = requests.post(
            f"{BACKEND_URL}/api/agent/process/text",
            json={"text": text, "district": district},
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()

        if data.get("action_taken") == "COMPLAINT_FILED":
            case_id = data.get("case_id", "N/A")
            routes = ", ".join(data.get("routes", []))
            worker_msg = data.get("worker_message", "")
            return f"""✅ **Complaint Filed Successfully**

**Case ID:** `{case_id}`
**Routed to:** {routes}

---
{worker_msg}

---
📋 **Complaint Draft (English)**
```
{data.get('complaint_draft', {}).get('english', '')[:600]}...
```
"""
        else:
            reason = data.get("reason", "Unknown reason")
            return f"""⚠️ **Complaint Not Filed**

{reason}

Please provide more details about the incident and try again.
"""
    except requests.exceptions.ConnectionError:
        return "❌ Backend server not reachable. Please start the FastAPI server first:\n```\nuvicorn app.main:app --reload\n```"
    except Exception as e:
        return f"❌ Error: {str(e)}"


def submit_audio_complaint(audio_path: str, district: str, progress=gr.Progress()) -> str:
    if not audio_path:
        return "⚠️ Please record or upload an audio file."
    try:
        progress(0.1, desc="📤 Uploading audio…")
        with open(audio_path, "rb") as f:
            audio_bytes = f.read()

        progress(0.3, desc="🎤 Transcribing with Whisper (may take 5–30 s)…")
        resp = requests.post(
            f"{BACKEND_URL}/api/agent/process/voice",
            files={"file": (os.path.basename(audio_path), audio_bytes, "audio/wav")},
            data={"district": district},
            timeout=180,
        )
        resp.raise_for_status()
        progress(0.7, desc="🧠 Classifying violation…")
        data = resp.json()

        transcript = data.get("transcript", "N/A")
        lang = data.get("language_detected", "unknown")

        if data.get("action_taken") == "COMPLAINT_FILED":
            case_id = data.get("case_id", "N/A")
            routes = ", ".join(data.get("routes", []))
            return f"""✅ **Complaint Filed**

**Transcript ({lang.upper()}):** "{transcript}"

**Case ID:** `{case_id}`
**Routed to:** {routes}

{data.get('worker_message', '')}
"""
        else:
            return f"""⚠️ **Not Filed**

**Transcript:** "{transcript}"

{data.get('reason', 'Confidence too low — please try again with more detail.')}
"""
    except requests.exceptions.ConnectionError:
        return "❌ Backend server not reachable. Start FastAPI first."
    except Exception as e:
        return f"❌ Error: {str(e)}"

# ─────────────────────────────────────────────────────────────────────────────
#  Build the Gradio App
# ─────────────────────────────────────────────────────────────────────────────

MOCK_EMAIL_LOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "mock_email_log.jsonl"
)


def build_alert_log_html() -> str:
    """Read mock_email_log.jsonl and render as an HTML table."""
    entries = []
    try:
        if os.path.exists(MOCK_EMAIL_LOG_PATH):
            with open(MOCK_EMAIL_LOG_PATH, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        entries.append(json.loads(line))
    except Exception as e:
        return f"<p style='color:#EF4444'>Error reading alert log: {e}</p>"

    if not entries:
        return (
            "<div style='color:#64748B;padding:20px;text-align:center'>"
            "No alerts logged yet. Submit a complaint via Tab 5 to see entries here."
            "</div>"
        )

    # Show newest first
    entries = list(reversed(entries))
    rows = ""
    for e in entries:
        badge_color = "#10B981" if e.get("status") == "SENT_MOCK" else "#F59E0B"
        route_color = "#EF4444" if e.get("route") == "LABOUR_DEPT" else "#3B82F6"
        rows += f"""
        <tr style="border-bottom:1px solid #1E293B">
          <td style="padding:8px 12px;color:#94A3B8;font-size:12px">{e.get('timestamp','')[:19].replace('T',' ')}</td>
          <td style="padding:8px 12px"><code style="color:#60A5FA">{e.get('case_id','')}</code></td>
          <td style="padding:8px 12px"><span style="color:{route_color};font-weight:600">{e.get('route','')}</span></td>
          <td style="padding:8px 12px;color:#E2E8F0;font-size:12px">{e.get('recipient_name','')}</td>
          <td style="padding:8px 12px;color:#94A3B8;font-size:11px">{e.get('recipient_contact','')}</td>
          <td style="padding:8px 12px"><span style="background:{badge_color}22;color:{badge_color};padding:2px 8px;border-radius:4px;font-size:11px">{e.get('status','')}</span></td>
        </tr>"""

    return f"""
<div style="overflow-x:auto">
<table style="width:100%;border-collapse:collapse;background:#0F172A">
  <thead>
    <tr style="background:#1E293B;color:#94A3B8;font-size:12px;text-transform:uppercase">
      <th style="padding:10px 12px;text-align:left">Timestamp (UTC)</th>
      <th style="padding:10px 12px;text-align:left">Case ID</th>
      <th style="padding:10px 12px;text-align:left">Route</th>
      <th style="padding:10px 12px;text-align:left">Recipient</th>
      <th style="padding:10px 12px;text-align:left">Contact</th>
      <th style="padding:10px 12px;text-align:left">Status</th>
    </tr>
  </thead>
  <tbody>{rows}</tbody>
</table>
</div>
<p style="color:#64748B;font-size:11px;margin-top:8px">
  📧 Demo mode — emails are logged here instead of being sent. Production uses SendGrid/Mailgun.
  Total entries: {len(entries)}
</p>
"""


CUSTOM_CSS = """
body, .gradio-container { background: #0F172A !important; color: #E2E8F0 !important; font-family: 'Inter', sans-serif; }
.gr-button-primary { background: linear-gradient(135deg, #3B82F6, #8B5CF6) !important; border: none !important; color: white !important; }
.gr-button-primary:hover { opacity: 0.9 !important; }
.gr-box { background: #1E293B !important; border-color: #334155 !important; border-radius: 12px !important; }
.gr-input, .gr-textarea { background: #1E293B !important; color: #E2E8F0 !important; border-color: #334155 !important; }
.gr-panel { background: #0F172A !important; }
.gr-tab-item { color: #94A3B8 !important; }
.gr-tab-item.selected { color: #60A5FA !important; border-bottom-color: #3B82F6 !important; }
label { color: #94A3B8 !important; }
"""


HEADER_HTML = """
<div style="text-align:center;padding:28px 0 12px;background:linear-gradient(135deg,#1E293B,#0F172A);
            border-bottom:1px solid #334155;margin-bottom:8px">
  <h1 style="font-size:32px;font-weight:800;background:linear-gradient(135deg,#60A5FA,#8B5CF6);
             -webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:0">
    🧵 ThreadGuard
  </h1>
  <p style="color:#64748B;font-size:14px;margin:6px 0 0">
    AI Agent for Garment Worker Rights &nbsp;|&nbsp; Kyunki sirf bolna kaafi hona chahiye.
  </p>
</div>
"""

DISTRICT_CHOICES = [
    "Bengaluru Urban", "Tiruppur", "Chennai", "Coimbatore",
    "Mysuru", "Surat", "Ludhiana", "Faridabad", "Delhi", "Mumbai Suburban",
]

CATEGORY_CHOICES = ["All"] + [
    "WAGE_THEFT", "FORCED_OVERTIME", "VERBAL_ABUSE",
    "CONTRACT_VIOLATION", "ILLEGAL_DEDUCTION",
]

def build_app():
    with gr.Blocks(title="ThreadGuard NGO Dashboard") as app:
        gr.HTML(HEADER_HTML)

        with gr.Tabs():

            # ── Tab 1: Overview ───────────────────────────────────────────────
            with gr.TabItem("📊 Overview"):
                gr.HTML(build_kpi_html(STATS))
                with gr.Row():
                    pie = gr.Plot(value=build_violation_pie(), label="")
                    sev = gr.Plot(value=build_severity_bar(), label="")
                stat_bar = gr.Plot(value=build_status_bar(), label="")
                refresh_btn = gr.Button("🔄 Refresh Stats", variant="primary")
                def refresh():
                    return build_kpi_html(STATS), build_violation_pie(), build_severity_bar(), build_status_bar()
                refresh_btn.click(refresh, outputs=[gr.HTML(), pie, sev, stat_bar])

            # ── Tab 2: Case Map ───────────────────────────────────────────────
            with gr.TabItem("🗺️ Case Map"):
                gr.HTML("""<p style='color:#64748B;font-size:13px;margin-bottom:8px'>Click any pin for case details. Red = HIGH, Orange = MEDIUM, Green = LOW severity.<br><i style='font-size:11px'>If the map appears blank, click &quot;Reload Map&quot; below.</i></p>""")
                map_html_component = gr.HTML(value=build_map_html())
                reload_map_btn = gr.Button("🗺️ Reload Map", variant="secondary", size="sm")
                reload_map_btn.click(fn=build_map_html, outputs=map_html_component)

            # ── Tab 3: Case List ──────────────────────────────────────────────
            with gr.TabItem("📋 Case List"):
                with gr.Row():
                    cat_filter = gr.Dropdown(
                        choices=CATEGORY_CHOICES, value="All",
                        label="Filter by Violation", scale=2,
                    )
                    sev_filter = gr.Dropdown(
                        choices=["All", "HIGH", "MEDIUM", "LOW"], value="All",
                        label="Filter by Severity", scale=1,
                    )
                case_table = gr.DataFrame(
                    value=get_case_table("All", "All"),
                    interactive=False,
                    wrap=True,
                )
                cat_filter.change(get_case_table, inputs=[cat_filter, sev_filter], outputs=case_table)
                sev_filter.change(get_case_table, inputs=[cat_filter, sev_filter], outputs=case_table)

            # ── Tab 4: Case Detail ────────────────────────────────────────────
            with gr.TabItem("🔍 Case Detail"):
                case_ids = [c["case_id"] for c in CASES]
                case_id_dd = gr.Dropdown(
                    choices=case_ids, label="Select Case ID",
                    value=case_ids[0] if case_ids else None,
                )
                with gr.Row():
                    detail_info = gr.Markdown()
                    transcript_md = gr.Markdown()
                complaint_box = gr.Textbox(
                    label="📄 Auto-Generated Complaint Draft",
                    lines=18, interactive=False,
                )
                case_id_dd.change(
                    get_case_detail,
                    inputs=case_id_dd,
                    outputs=[detail_info, transcript_md, complaint_box],
                )
                # Load initial
                app.load(
                    lambda: get_case_detail(case_ids[0]) if case_ids else ("", "", ""),
                    outputs=[detail_info, transcript_md, complaint_box],
                )

            # ── Tab 5: Submit Case ────────────────────────────────────────────
            with gr.TabItem("🎙️ Submit Case"):
                gr.HTML("""
<div style="background:#1E293B;border:1px solid #334155;border-radius:12px;padding:16px;margin-bottom:12px">
  <p style="color:#94A3B8;margin:0;font-size:13px">
    ⚠️ <b style="color:#F59E0B">Anonymous by design.</b>
    No personal data is stored. Only a Case ID will be returned.
    Your voice is transcribed in memory and immediately discarded.
  </p>
</div>
""")
                # ── Backend readiness banner ──────────────────────────────
                backend_banner = gr.HTML(value=build_backend_status_html())
                refresh_status_btn = gr.Button(
                    "🔄 Check Backend Status",
                    variant="secondary",
                    size="sm",
                )
                refresh_status_btn.click(
                    fn=build_backend_status_html,
                    outputs=backend_banner,
                )

                district_input = gr.Dropdown(
                    choices=DISTRICT_CHOICES,
                    value="Bengaluru Urban",
                    label="Your District",
                )

                with gr.Tabs():
                    with gr.TabItem("✍️ Type your complaint"):
                        text_input = gr.Textbox(
                            placeholder='e.g. "Mujhe is hafte 3 din ke paise nahi mile, supervisor ne dhamki di..."',
                            label="Describe the incident (Hindi / English / Tamil / Kannada)",
                            lines=5,
                        )
                        submit_text_btn = gr.Button("📤 Submit Complaint", variant="primary")
                        text_result = gr.Markdown()
                        submit_text_btn.click(
                            submit_text_complaint,
                            inputs=[text_input, district_input],
                            outputs=text_result,
                        )

                    with gr.TabItem("🎤 Record / Upload Audio"):
                        audio_input = gr.Audio(
                            sources=["microphone", "upload"],
                            type="filepath",
                            label="Record your complaint (Hindi / Tamil / Kannada)",
                        )
                        submit_audio_btn = gr.Button("📤 Transcribe & Submit", variant="primary")
                        audio_result = gr.Markdown()
                        submit_audio_btn.click(
                            submit_audio_complaint,
                            inputs=[audio_input, district_input],
                            outputs=audio_result,
                        )

            # ── Tab 6: Alert Log ──────────────────────────────────────────────
            with gr.TabItem("📧 Alert Log"):
                gr.HTML("""
<div style="background:#1E293B;border:1px solid #334155;border-radius:12px;padding:14px;margin-bottom:12px">
  <p style="color:#94A3B8;margin:0;font-size:13px">
    📧 <b style="color:#60A5FA">Mock Email Dispatch Log</b> — every complaint filing triggers
    an alert to the Labour Department and/or NGO partner. In demo mode these are logged here
    instead of being delivered. Production uses <b>SendGrid / Mailgun</b>.
  </p>
</div>
""")
                alert_log_html = gr.HTML(value=build_alert_log_html())
                refresh_log_btn = gr.Button("🔄 Refresh Alert Log", variant="secondary")
                refresh_log_btn.click(fn=build_alert_log_html, outputs=alert_log_html)

    return app



if __name__ == "__main__":
    dashboard = build_app()
    dashboard.launch(
        server_name="127.0.0.1",
        server_port=7861,
        share=False,
        show_error=True,
        css=CUSTOM_CSS,
        theme=gr.themes.Base(),
    )
