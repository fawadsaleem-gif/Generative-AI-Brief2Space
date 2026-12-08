
import base64
import json
import math
from pathlib import Path

import dash
from dash import html, dcc, Input, Output, State, ctx, no_update
import dash_cytoscape as cyto
import plotly.express as px

from src.conversation_engine import (
    generate_or_refine_programme,
    generate_adjacencies,
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)
STATE_FILE = OUTPUT_DIR / "project_state.json"

ZONES = ["Public", "Private", "Service", "External"]
RELATIONSHIP_TYPES = ["Strong", "Medium", "Weak", "Avoid"]

ZONE_COLORS = {
    "Public": "#8DB9D9",
    "Private": "#D8B5A5",
    "Service": "#B7B7B7",
    "External": "#A7C9A1",
}
RELATIONSHIP_COLORS = {
    "Strong": "#287D68",
    "Medium": "#D3A24C",
    "Weak": "#9AA6B2",
    "Avoid": "#D46A6A",
}
RELATIONSHIP_WEIGHTS = {"Strong": 3, "Medium": 2, "Weak": 1, "Avoid": -1}


def empty_project():
    return {
        "project_name": "",
        "location": "",
        "capacity": None,
        "brief": "",
        "status": "empty",  # empty -> programme_review -> spatial_ready
        "proposed_spaces": [],
        "approved_spaces": [],
        "relationships": [],
        "adjacency_matrix": {},
    }


def save_project(project):
    """Atomically persist the active project snapshot to outputs/project_state.json."""
    temp_file = STATE_FILE.with_suffix(".json.tmp")
    temp_file.write_text(json.dumps(project, indent=2, ensure_ascii=False), encoding="utf-8")
    temp_file.replace(STATE_FILE)


def load_saved_project():
    if not STATE_FILE.exists():
        return None
    try:
        return validate_project(json.loads(STATE_FILE.read_text(encoding="utf-8")))
    except Exception:
        return None


def validate_space(space):
    name = str(space.get("name", "")).strip()
    if not name:
        raise ValueError("Every space must have a name.")
    area = float(space.get("area", 0))
    if area <= 0:
        raise ValueError(f"{name}: area must be greater than zero.")
    zone = space.get("zone", "Public")
    if zone not in ZONES:
        raise ValueError(f"{name}: invalid zone '{zone}'.")
    status = space.get("status", "Required")
    if status not in ("Required", "Suggested"):
        status = "Suggested"
    return {
        "name": name,
        "area": area,
        "zone": zone,
        "status": status,
        "approved": False,
        "description": str(space.get("description", "")),
    }


def build_matrix(spaces, relationships):
    names = [s["name"] for s in spaces]
    matrix = {a: {b: ("-" if a == b else 0) for b in names} for a in names}
    for rel in relationships:
        a, b = rel["space_a"], rel["space_b"]
        if a in matrix and b in matrix:
            w = RELATIONSHIP_WEIGHTS[rel["relationship"]]
            matrix[a][b] = w
            matrix[b][a] = w
    return matrix


def validate_project(data):
    """Validate an exported project without losing draft/approval state."""
    if not isinstance(data, dict):
        raise ValueError("The uploaded file must contain a JSON object.")

    project = empty_project()
    project.update({
        "project_name": str(data.get("project_name") or "Imported project"),
        "location": str(data.get("location") or ""),
        "capacity": data.get("capacity"),
        "brief": str(data.get("brief") or ""),
    })

    raw_approved = data.get("approved_spaces") or []
    raw_proposed = data.get("proposed_spaces") or []
    if not raw_approved and not raw_proposed:
        raw_spaces = data.get("spaces") or []
        if data.get("status") == "programme_review":
            raw_proposed = raw_spaces
        else:
            raw_approved = raw_spaces

    approved_spaces = [validate_space(item) for item in raw_approved]
    proposed_spaces = [validate_space(item) for item in raw_proposed]
    for item in approved_spaces:
        item["approved"] = True
    for item in proposed_spaces:
        item["approved"] = False

    approved_names = {item["name"] for item in approved_spaces}
    relationships = []
    seen = set()
    for rel in data.get("relationships", []) or []:
        if not isinstance(rel, dict):
            continue
        a, b = rel.get("space_a"), rel.get("space_b")
        kind = rel.get("relationship")
        if a in approved_names and b in approved_names and a != b and kind in RELATIONSHIP_TYPES:
            key = tuple(sorted((a, b), key=str.casefold))
            if key in seen:
                continue
            seen.add(key)
            relationships.append({
                "space_a": a, "space_b": b, "relationship": kind,
                "reason": str(rel.get("reason", "")),
            })

    requested_status = data.get("status")
    if proposed_spaces:
        status = "programme_review"
        # Never treat a draft as approved just because an exported status is stale.
        approved_spaces = []
        relationships = []
    elif approved_spaces and relationships:
        status = "spatial_ready"
    elif approved_spaces:
        status = "programme_review"
    else:
        status = "empty"

    project["approved_spaces"] = approved_spaces
    project["proposed_spaces"] = proposed_spaces
    project["relationships"] = relationships
    project["adjacency_matrix"] = build_matrix(approved_spaces, relationships) if approved_spaces else {}
    project["status"] = status
    project["last_intent"] = data.get("last_intent", "import")
    return project


def format_area(value):
    return f"{value:,.1f} m²"


def graph_elements(project):
    spaces = project["approved_spaces"]
    relationships = project["relationships"]
    elements = []
    for space in spaces:
        size = max(55, min(105, 25 + math.sqrt(max(space["area"], 1)) * 4))
        elements.append({
            "data": {
                "id": space["name"], "label": space["name"],
                "size": size, "zone": space["zone"],
                "area": space["area"], "description": space["description"],
            },
            "classes": space["zone"].lower(),
        })
    for i, rel in enumerate(relationships):
        kind = rel["relationship"]
        elements.append({
            "data": {
                "id": f"edge-{i}", "source": rel["space_a"],
                "target": rel["space_b"], "color": RELATIONSHIP_COLORS[kind],
                "width": {"Strong": 3.8, "Medium": 2.5, "Weak": 1.4, "Avoid": 2}[kind],
            },
            "classes": kind.lower(),
        })
    return elements


GRAPH_STYLES = [
    {"selector": "node", "style": {
        "label": "data(label)", "width": "data(size)", "height": "data(size)",
        "background-color": "#8DB9D9", "border-width": 2,
        "border-color": "#fff", "color": "#263746", "font-size": 10,
        "font-weight": 600, "text-wrap": "wrap", "text-max-width": 90,
        "text-valign": "center", "text-halign": "center",
    }},
    {"selector": ".public", "style": {"background-color": ZONE_COLORS["Public"]}},
    {"selector": ".private", "style": {"background-color": ZONE_COLORS["Private"]}},
    {"selector": ".service", "style": {"background-color": ZONE_COLORS["Service"]}},
    {"selector": ".external", "style": {"background-color": ZONE_COLORS["External"]}},
    {"selector": "edge", "style": {
        "curve-style": "unbundled-bezier", "control-point-distances": 32,
        "control-point-weights": 0.5, "line-color": "data(color)",
        "width": "data(width)", "opacity": 0.68, "line-cap": "round",
    }},
    {"selector": ".medium", "style": {"line-style": "dashed"}},
    {"selector": ".weak", "style": {"line-style": "dotted"}},
    {"selector": ".avoid", "style": {"line-style": "dashed", "opacity": 0.42}},
]


def chat_bubble(item):
    user = item["role"] == "user"

    if user:
        return html.Div(
            className="message-row user-row",
            children=html.Div(
                className="bubble user-bubble",
                children=[
                    html.Div("You", className="message-author"),
                    html.Div(item["content"], className="message-content"),
                ],
            ),
        )

    return html.Div(
        className="message-row assistant-row",
        children=[
            html.Div("B2", className="avatar"),
            html.Div(
                className="bubble assistant-bubble",
                children=[
                    html.Div("Brief2Space", className="message-author"),
                    html.Div(item["content"], className="message-content"),
                ],
            ),
        ],
    )


app = dash.Dash(__name__, title="Brief2Space | Start a Project", suppress_callback_exceptions=True)
server = app.server

sidebar = html.Aside(className="sidebar", children=[
    html.Div(className="brand", children=[
        html.Div("B", className="brand-mark"),
        html.Div([html.Div("BRIEF2SPACE", className="brand-name"),
                  html.Div("AI ARCHITECTURAL ASSISTANT", className="brand-sub")]),
    ]),
    html.Div(className="rule"),
    html.Div("PROJECT", className="eyebrow"),
    html.Div(id="project-card", className="project-card", children=[
        html.Div("No active project", className="project-name"),
        html.Div("Start by describing your brief", className="project-meta"),
    ]),
    html.Div("WORKSPACE", className="eyebrow section-gap"),
    html.Div("✦  AI Conversation", className="nav-item active"),
    html.Div("◈  Spatial Editor", className="nav-item"),
    html.Div("▦  Programme & Insights", className="nav-item"),
    html.Div(className="rule"),
    html.Div("PROJECT SPACES", className="eyebrow"),
    html.Div(id="sidebar-spaces", className="sidebar-spaces",
             children=html.Div("No spaces yet", className="muted")),
    html.Div(className="sidebar-bottom", children=[
        html.Div("GEMINI POWERED", className="powered"),
        html.Div("New project workspace", className="muted small"),
    ]),
])

chat_panel = html.Section(className="chat-panel", children=[
    html.Div(className="chat-header", children=[
        html.Div([
            html.Div("Architectural Assistant", className="chat-title"),
            html.Div("Describe a project to begin. Your workspace will populate after generation.",
                     className="chat-subtitle"),
        ]),
        html.Div("● READY", className="ready"),
    ]),
    dcc.Loading(
        id="chat-loading",
        type="circle",
        color="#39836f",
        parent_className="chat-loading-shell",
        parent_style={"width": "100%", "minWidth": "0", "flex": "1", "display": "flex"},
        custom_spinner=html.Div(className="processing-indicator", children=[
            html.Div(className="processing-orbit", children=[
                html.Span(), html.Span(), html.Span()
            ]),
            html.Div("Brief2Space is thinking", className="processing-title"),
            html.Div("Interpreting your architectural request…", className="processing-subtitle"),
        ]),
        children=html.Div(id="chat-messages", className="chat-messages", children=[
        chat_bubble({
            "role": "assistant",
            "content": (
                "Welcome to Brief2Space.\n\n"
                "Start by describing your architectural project. For example:\n"
                "“Design a community library in Barcelona for 200 people, with reading areas, "
                "a children's library, computer room, administration, toilets, a cafe and "
                "an outdoor reading space.”\n\n"
                "I'll turn your brief into a draft space programme. Nothing will appear in "
                "the spatial editor until you review and approve the programme."
            ),
        })
        ]),
    ),
    html.Div(className="prompt-suggestions", children=[
        html.Button("Create a community library", id="example-library", className="suggestion"),
        html.Button("Create a small health centre", id="example-health", className="suggestion"),
    ]),
    html.Div(className="composer", children=[
        dcc.Textarea(id="chat-input", className="chat-input", rows=2,
                     placeholder="Describe your architectural project..."),
        html.Div(className="composer-bottom", children=[
            html.Div("Preliminary planning only · architect review required", className="composer-note"),
            html.Button("Send ↑", id="send-button", className="send-button"),
        ]),
    ]),
    html.Div(id="chat-status", className="chat-status"),
])

empty_workspace = html.Div(id="empty-workspace", className="empty-workspace", children=[
    html.Div("✧", className="empty-icon"),
    html.Div("Your spatial workspace is waiting", className="empty-title"),
    html.Div("Describe your project in the chat. The programme and spatial editor will appear here after generation and approval.",
             className="empty-copy"),
    html.Div("NO PROJECT GENERATED", className="empty-tag"),
])

programme_workspace = html.Div(id="programme-workspace", children=[
    html.Div(className="workspace-heading", children=[
        html.Div([html.Div("Programme review", className="workspace-title"),
                  html.Div("Review the AI-proposed spaces before approving them.",
                           className="workspace-subtitle")]),
        html.Div(id="programme-status", className="status-pill"),
    ]),
    html.Div(id="programme-table", className="programme-table"),
    html.Div(className="approval-bar", children=[
        html.Div("Approving confirms this draft as the current project programme.",
                 className="approval-note"),
        html.Button("Approve programme & generate adjacencies →",
                    id="approve-programme", className="approve-button"),
    ]),
])

spatial_workspace = html.Div(id="spatial-workspace", children=[
    html.Div(className="workspace-heading", children=[
        html.Div([html.Div("Spatial Editor v2", className="workspace-title"),
                  html.Div("Explore room relationships after programme approval.",
                           className="workspace-subtitle")]),
        dcc.Dropdown(
            id="layout-selector",
            options=[{"label": "Organic", "value": "cose"},
                     {"label": "Circle", "value": "circle"},
                     {"label": "Grid", "value": "grid"},
                     {"label": "Concentric", "value": "concentric"}],
            value="cose", clearable=False, className="layout-select",
        ),
    ]),
    html.Div(className="legend", children=[
        html.Span([html.I(className="dot public"), " Public"]),
        html.Span([html.I(className="dot private"), " Private"]),
        html.Span([html.I(className="dot service"), " Service"]),
        html.Span([html.I(className="dot external"), " External"]),
    ]),
    html.Div(className="filter-row", children=[
        html.Span("SHOW CONNECTIONS", className="eyebrow"),
        dcc.Checklist(
            id="relationship-filter",
            options=[{"label": x, "value": x} for x in RELATIONSHIP_TYPES],
            value=RELATIONSHIP_TYPES,
            inline=True,
            className="relationship-filter",
        ),
    ]),
    dcc.Loading(
        id="spatial-loading",
        type="circle",
        color="#39836f",
        parent_className="spatial-loading-shell",
        parent_style={"width": "100%", "minWidth": "0"},
        custom_spinner=html.Div(className="processing-indicator compact", children=[
            html.Div(className="processing-orbit", children=[
                html.Span(), html.Span(), html.Span()
            ]),
            html.Div("Preparing spatial relationships", className="processing-title"),
            html.Div("Building your interactive spatial map…", className="processing-subtitle"),
        ]),
        children=cyto.Cytoscape(
            id="spatial-graph", elements=[], stylesheet=GRAPH_STYLES,
            layout={"name": "cose", "animate": True, "animationDuration": 700,
                    "nodeRepulsion": 85000, "idealEdgeLength": 230,
                    "componentSpacing": 220, "nodeOverlap": 35, "padding": 70},
            style={"width": "100%", "height": "470px"},
            minZoom=0.25, maxZoom=2.5, userZoomingEnabled=True,
            userPanningEnabled=True, boxSelectionEnabled=False,
        ),
    ),
    html.Div(id="room-inspector", className="room-inspector",
             children="Select a room bubble to inspect it."),
])

insights_workspace = html.Div(id="insights-workspace", children=[
    html.Div(className="workspace-heading", children=[
        html.Div([html.Div("Programme insights", className="workspace-title"),
                  html.Div("Area distribution and adjacency summary.",
                           className="workspace-subtitle")]),
    ]),
    html.Div(id="insight-kpis", className="kpi-row"),
    dcc.Graph(id="area-chart", config={"displayModeBar": False}),
])

right_panel = html.Aside(className="right-panel", children=[
    html.Div("PROJECT WORKSPACE", className="eyebrow"),
    html.Div(id="workspace-caption", className="right-caption",
             children="No project loaded"),
    dcc.RadioItems(
        id="workspace-tabs",
        options=[{"label": "Overview", "value": "empty"}],
        value="empty",
        className="workspace-nav",
        inputStyle={"display": "none"},
        labelStyle={"display": "inline-block"},
    ),
    html.Div(id="overview-panel", children=empty_workspace),
    html.Div(id="programme-panel", children=programme_workspace, style={"display": "none"}),
    html.Div(id="spatial-panel", children=spatial_workspace, style={"display": "none"}),
    html.Div(id="insights-panel", children=insights_workspace, style={"display": "none"}),
    html.Div(className="project-actions", children=[
        html.Button("Open saved project", id="open-project-button", className="secondary-button"),
        dcc.Upload(id="upload-project", children=html.Div("Choose project JSON"),
                   className="upload-control", multiple=False),
        html.Button("Export project ↓", id="export-button", className="secondary-button"),
        dcc.Download(id="download-project"),
    ]),
])

app.layout = html.Div(className="app-shell", children=[
    dcc.Store(id="project-store", data=empty_project(), storage_type="session"),
    dcc.Store(id="chat-history", data=[]),
    dcc.Store(id="selected-room", data=None),
    sidebar,
    html.Main(className="main-area", children=[
        html.Header(className="topbar", children=[
            html.Div([html.Div("Brief2Space", className="top-title"),
                      html.Div("Conversational architectural programming", className="top-subtitle")]),
            html.Div("● NEW SESSION", className="session-indicator"),
        ]),
        html.Div(className="main-grid", children=[chat_panel, right_panel]),
    ]),
])


# ---------------------------------------------------------------------
# CHAT: first brief creates draft programme; later prompts refine it.
# ---------------------------------------------------------------------

@app.callback(
    Output("chat-history", "data"),
    Output("chat-messages", "children"),
    Output("project-store", "data"),
    Output("chat-input", "value"),
    Output("chat-status", "children"),
    Input("send-button", "n_clicks"),
    Input("example-library", "n_clicks"),
    Input("example-health", "n_clicks"),
    State("chat-input", "value"),
    State("chat-history", "data"),
    State("project-store", "data"),
    prevent_initial_call=True,
    running=[
        (Output("send-button", "disabled"), True, False),
        (Output("send-button", "children"), "Processing…", "Send ↑"),
        (Output("chat-input", "disabled"), True, False),
        (Output("example-library", "disabled"), True, False),
        (Output("example-health", "disabled"), True, False),
    ],
)
def chat_turn(send_n, library_n, health_n, typed, history, project):
    trigger = ctx.triggered_id
    if trigger == "example-library":
        message = ("Design a community library in Barcelona for approximately 200 people. "
                   "Include reading areas, a children's library, computer room, administration, "
                   "toilets, cafe and outdoor reading space.")
    elif trigger == "example-health":
        message = ("Create a small neighbourhood health centre for around 80 daily visitors. "
                   "Include reception, waiting, consultation rooms, treatment, staff, toilets "
                   "and storage.")
    else:
        message = (typed or "").strip()

    if not message:
        return no_update, no_update, no_update, no_update, "Enter a project brief first."

    history = history or []
    updated_history = history + [{"role": "user", "content": message}]
    try:
        result = generate_or_refine_programme(
            user_message=message,
            project=project or empty_project(),
            history=history,
        )
        updated_project = result["project"]
        answer = result["assistant_message"]
        intent = result.get("intent", "question")
        if intent != "question":
            # Persist only actual project mutations. Questions leave project data untouched.
            save_project(updated_project)
            status = "Draft programme generated. Review it before approval." if updated_project.get("status") == "programme_review" else "Project updated."
        else:
            status = "Answered using the current project context. Project unchanged."
    except Exception as exc:
        updated_project = project or empty_project()
        answer = ("I couldn't process that request, and the project has not been changed.\n\n"
                  f"Technical detail: {exc}")
        status = "Request failed; existing state unchanged."

    updated_history += [{"role": "assistant", "content": answer}]
    return updated_history, [chat_bubble(m) for m in updated_history], updated_project, "", status


# ---------------------------------------------------------------------
# APPROVAL: explicit architect action triggers adjacency generation.
# ---------------------------------------------------------------------

@app.callback(
    Output("project-store", "data", allow_duplicate=True),
    Output("chat-history", "data", allow_duplicate=True),
    Output("chat-messages", "children", allow_duplicate=True),
    Output("chat-status", "children", allow_duplicate=True),
    Input("approve-programme", "n_clicks"),
    State("project-store", "data"),
    State("chat-history", "data"),
    prevent_initial_call=True,
    running=[
        (Output("approve-programme", "disabled"), True, False),
        (Output("approve-programme", "children"), "Generating adjacencies…", "Approve programme & generate adjacencies →"),
    ],
)
def approve_and_generate(n_clicks, project, history):
    if not project.get("proposed_spaces"):
        return no_update, no_update, no_update, "No draft programme to approve."

    approved = json.loads(json.dumps(project))
    approved_spaces = []
    for s in approved["proposed_spaces"]:
        item = validate_space(s)
        item["approved"] = True
        approved_spaces.append(item)

    try:
        relationships = generate_adjacencies(
            project_name=approved.get("project_name", "Architectural project"),
            brief=approved.get("brief", ""),
            spaces=approved_spaces,
        )
        names = {s["name"] for s in approved_spaces}
        clean = []
        seen = set()
        for rel in relationships:
            a, b, kind = rel["space_a"], rel["space_b"], rel["relationship"]
            if a not in names or b not in names or a == b or kind not in RELATIONSHIP_TYPES:
                continue
            key = tuple(sorted((a, b)))
            if key in seen:
                continue
            seen.add(key)
            clean.append({
                "space_a": a, "space_b": b, "relationship": kind,
                "reason": str(rel.get("reason", "")),
            })

        expected = len(approved_spaces) * (len(approved_spaces) - 1) // 2
        if len(clean) != expected:
            raise ValueError(
                f"Adjacency response incomplete: expected {expected} unique pairs, got {len(clean)}. "
                "Try approving again."
            )

        approved["approved_spaces"] = approved_spaces
        approved["proposed_spaces"] = []
        approved["relationships"] = clean
        approved["adjacency_matrix"] = build_matrix(approved_spaces, clean)
        approved["status"] = "spatial_ready"
        save_project(approved)

        response = (
            f"Programme approved. I've generated {len(clean)} adjacency relationships "
            f"for {len(approved_spaces)} spaces. The Spatial Editor is now available. "
            "These are preliminary AI recommendations for architect review."
        )
        status = "Programme approved · adjacency map generated."
        tab = "spatial"
    except Exception as exc:
        # Keep the draft in review state if adjacency generation fails.
        approved = project
        response = (
            "Your programme is valid, but I couldn't complete the adjacency generation. "
            f"The draft has been kept unchanged.\n\nTechnical detail: {exc}"
        )
        status = "Adjacency generation failed; draft preserved."
        tab = "programme"

    history = (history or []) + [{"role": "assistant", "content": response}]
    return approved, history, [chat_bubble(m) for m in history], status


# ---------------------------------------------------------------------
# RENDER PROJECT DATA AND SHOW/HIDE WORKSPACE TABS.
# ---------------------------------------------------------------------

@app.callback(
    Output("project-card", "children"),
    Output("sidebar-spaces", "children"),
    Output("workspace-caption", "children"),
    Output("overview-panel", "children"),
    Output("workspace-tabs", "options"),
    Output("workspace-tabs", "value"),
    Output("programme-table", "children"),
    Output("programme-status", "children"),
    Output("spatial-graph", "elements"),
    Output("insight-kpis", "children"),
    Output("area-chart", "figure"),
    Input("project-store", "data"),
    Input("relationship-filter", "value"),
)
def render_project(project, selected_relationships):
    status = project.get("status", "empty")
    name = project.get("project_name") or "No active project"
    location = project.get("location") or "Start by describing your brief"
    capacity = project.get("capacity")
    meta = location + (f" · {capacity} people" if capacity else "")

    project_card = [
        html.Div(name, className="project-name"),
        html.Div(meta, className="project-meta"),
        html.Div(status.replace("_", " ").upper(), className="project-pill"),
    ]

    spaces_for_sidebar = project.get("approved_spaces", []) or project.get("proposed_spaces", [])
    sidebar_items = [
        html.Div(className="sidebar-space-row", children=[
            html.I(className="space-dot", style={"backgroundColor": ZONE_COLORS[s["zone"]]}),
            html.Span(s["name"]),
            html.Span(f'{s["area"]:g}', className="space-area"),
        ])
        for s in spaces_for_sidebar
    ] or [html.Div("No spaces yet", className="muted")]

    # All panel components remain mounted. Only navigation options change.
    tab_options = [{"label": "Overview", "value": "empty"}]
    if status in ("programme_review", "spatial_ready"):
        tab_options.append({"label": "Programme", "value": "programme"})
    if status == "spatial_ready":
        tab_options.extend([
            {"label": "Spatial Editor", "value": "spatial"},
            {"label": "Insights", "value": "insights"},
        ])

    # Automatically open the most useful panel for the current workflow stage.
    active_tab = {
        "empty": "empty",
        "programme_review": "programme",
        "spatial_ready": "spatial",
    }.get(status, "empty")

    proposed = project.get("proposed_spaces", [])
    approved = project.get("approved_spaces", [])
    visible_spaces = approved or proposed
    if status == "empty" or not visible_spaces:
        overview_children = empty_workspace
    else:
        total_area = sum(float(s["area"]) for s in visible_spaces)
        internal_area = sum(float(s["area"]) for s in visible_spaces if s["zone"] != "External")
        external_area = total_area - internal_area
        overview_children = html.Div(className="overview-content", children=[
            html.Div(className="overview-hero", children=[
                html.Div(name, className="overview-project-title"),
                html.Div(meta, className="muted"),
                html.P(project.get("brief", ""), className="overview-brief"),
            ]),
            html.Div(className="overview-kpis", children=[
                html.Div([html.Span("SPACES"), html.Strong(str(len(visible_spaces)))], className="kpi"),
                html.Div([html.Span("TOTAL PROGRAMME"), html.Strong(f"{total_area:.1f} m²")], className="kpi"),
                html.Div([html.Span("INTERNAL"), html.Strong(f"{internal_area:.1f} m²")], className="kpi"),
                html.Div([html.Span("EXTERNAL"), html.Strong(f"{external_area:.1f} m²")], className="kpi"),
            ]),
            html.Div("CURRENT PROJECT SPACES", className="eyebrow"),
            html.Div([html.Div(className="overview-space-row", children=[
                html.Span(s["name"]), html.Span(f'{float(s["area"]):g} m² · {s["zone"]}', className="muted")
            ]) for s in visible_spaces]),
            html.Div("Draft programme — awaiting architect approval." if status == "programme_review" else "Approved programme and adjacency data.", className="overview-note"),
        ])
    draft_rows = [
        html.Div(className="programme-row", children=[
            html.Div([
                html.Div(s["name"], className="room-name"),
                html.Div(f'{s["zone"]} · {s.get("status", "Suggested")}', className="room-meta"),
                html.Div(s.get("description", ""), className="room-description"),
            ]),
            html.Div(f'{float(s["area"]):g} m²', className="room-area"),
        ])
        for s in proposed
    ]
    if not proposed and approved:
        draft_rows = [
            html.Div(className="programme-row", children=[
                html.Div([
                    html.Div(s["name"], className="room-name"),
                    html.Div(f'{s["zone"]} · Approved', className="room-meta"),
                ]),
                html.Div(f'{float(s["area"]):g} m²', className="room-area"),
            ])
            for s in approved
        ]
    programme_table_children = draft_rows or html.Div(
        "Your generated room schedule will appear here.", className="muted"
    )

    if proposed:
        internal = sum(float(s["area"]) for s in proposed if s["zone"] != "External")
        external = sum(float(s["area"]) for s in proposed if s["zone"] == "External")
        programme_status = f'{len(proposed)} proposed spaces · {internal + external:.1f} m² total'
    elif approved:
        programme_status = f'{len(approved)} approved spaces'
    else:
        programme_status = "Awaiting project brief"

    elements = []
    if status == "spatial_ready":
        elements = graph_elements(project)
        selected = set(selected_relationships or RELATIONSHIP_TYPES)
        elements = [
            e for e in elements
            if "source" not in e["data"] or any(
                r["space_a"] == e["data"]["source"]
                and r["space_b"] == e["data"]["target"]
                and r["relationship"] in selected
                for r in project["relationships"]
            )
        ]

    spaces = approved
    total = sum(float(s["area"]) for s in spaces)
    internal = sum(float(s["area"]) for s in spaces if s["zone"] != "External")
    external = total - internal
    counts = {k: sum(1 for r in project.get("relationships", []) if r["relationship"] == k)
              for k in RELATIONSHIP_TYPES}
    kpis = [
        html.Div([html.Div("SPACES"), html.Strong(str(len(spaces)))], className="kpi"),
        html.Div([html.Div("TOTAL AREA"), html.Strong(f"{total:.0f} m²")], className="kpi"),
        html.Div([html.Div("INTERNAL"), html.Strong(f"{internal:.0f} m²")], className="kpi"),
        html.Div([html.Div("EXTERNAL"), html.Strong(f"{external:.0f} m²")], className="kpi"),
        html.Div([html.Div("RELATIONSHIPS"), html.Strong(str(len(project.get("relationships", []))))],
                 className="kpi"),
    ]

    zone_areas = {}
    for s in spaces:
        zone_areas[s["zone"]] = zone_areas.get(s["zone"], 0) + float(s["area"])
    if zone_areas:
        fig = px.pie(names=list(zone_areas), values=list(zone_areas.values()), hole=0.65,
                     color=list(zone_areas), color_discrete_map=ZONE_COLORS)
        fig.update_traces(textinfo="percent", hovertemplate="%{label}: %{value:.1f} m²<extra></extra>")
    else:
        fig = px.pie(names=["No approved spaces"], values=[1], hole=0.65)
        fig.update_traces(textinfo="none", hoverinfo="skip")
    fig.update_layout(
        margin=dict(l=5, r=5, t=5, b=5), paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=-0.12),
        font=dict(color="#53616f", size=10),
    )

    return project_card, sidebar_items, (
        "Live project context" if status != "empty" else "No project loaded"
    ), overview_children, tab_options, active_tab, programme_table_children, programme_status, elements, kpis, fig


@app.callback(
    Output("overview-panel", "style"),
    Output("programme-panel", "style"),
    Output("spatial-panel", "style"),
    Output("insights-panel", "style"),
    Input("workspace-tabs", "value"),
    Input("project-store", "data"),
)
def show_workspace_panel(active_tab, project):
    status = project.get("status", "empty")
    allowed = {"empty"}
    if status in ("programme_review", "spatial_ready"):
        allowed.add("programme")
    if status == "spatial_ready":
        allowed.update({"spatial", "insights"})
    selected = active_tab if active_tab in allowed else "empty"
    return tuple(
        {"display": "block"} if tab == selected else {"display": "none"}
        for tab in ("empty", "programme", "spatial", "insights")
    )


@app.callback(
    Output("spatial-graph", "layout"),
    Input("layout-selector", "value"),
)
def change_layout(value):
    if value == "cose":
        return {"name": "cose", "animate": True, "animationDuration": 700,
                "nodeRepulsion": 85000, "idealEdgeLength": 230,
                "componentSpacing": 220, "nodeOverlap": 35, "padding": 70}
    return {"name": value, "animate": True, "animationDuration": 500, "padding": 45}


@app.callback(
    Output("room-inspector", "children"),
    Input("spatial-graph", "tapNodeData"),
    State("project-store", "data"),
)
def inspect_room(node, project):
    if not node:
        return "Select a room bubble to inspect it."
    room_name = node["id"]
    room = next((s for s in project.get("approved_spaces", []) if s["name"] == room_name), None)
    if not room:
        return "Room not found."
    related = []
    for r in project.get("relationships", []):
        if r["space_a"] == room_name:
            other = r["space_b"]
        elif r["space_b"] == room_name:
            other = r["space_a"]
        else:
            continue
        related.append(html.Div(className="relation-row", children=[
            html.Span(other),
            html.Strong(r["relationship"], style={"color": RELATIONSHIP_COLORS[r["relationship"]]}),
            html.Div(r["reason"], className="relation-reason"),
        ]))
    return html.Div([
        html.Div(room["name"], className="inspector-room-title"),
        html.Div(f'{room["zone"]} · {room["area"]:g} m²', className="inspector-meta"),
        html.P(room.get("description", ""), className="inspector-description"),
        html.Div("ADJACENCY RELATIONSHIPS", className="eyebrow"),
        *(related or [html.Div("No relationships.", className="muted")]),
    ])


@app.callback(
    Output("download-project", "data"),
    Input("export-button", "n_clicks"),
    State("project-store", "data"),
    prevent_initial_call=True,
)
def export_project(n, project):
    return dcc.send_string(json.dumps(project, indent=2, ensure_ascii=False),
                           "brief2space_project.json")


@app.callback(
    Output("project-store", "data", allow_duplicate=True),
    Output("chat-history", "data", allow_duplicate=True),
    Output("chat-messages", "children", allow_duplicate=True),
    Output("chat-status", "children", allow_duplicate=True),
    Input("open-project-button", "n_clicks"),
    State("chat-history", "data"),
    prevent_initial_call=True,
)
def open_saved_project(n_clicks, history):
    saved = load_saved_project()
    if not saved:
        return no_update, no_update, no_update, "No valid saved project was found in outputs/project_state.json."
    history = (history or []) + [{"role": "assistant", "content": f"Restored saved project: {saved.get('project_name', 'Project')}."}]
    return saved, history, [chat_bubble(m) for m in history], "Saved project restored."


@app.callback(
    Output("project-store", "data", allow_duplicate=True),
    Output("chat-history", "data", allow_duplicate=True),
    Output("chat-messages", "children", allow_duplicate=True),
    Output("chat-status", "children", allow_duplicate=True),
    Input("upload-project", "contents"),
    State("upload-project", "filename"),
    State("chat-history", "data"),
    prevent_initial_call=True,
)
def import_project(contents, filename, history):
    if not contents:
        return no_update, no_update, no_update, no_update
    try:
        _, encoded = contents.split(",", 1)
        data = json.loads(base64.b64decode(encoded).decode("utf-8"))
        project = validate_project(data)
        save_project(project)
        message = f"Loaded saved project: {project['project_name']}."
        history = (history or []) + [{"role": "assistant", "content": message}]
        return project, history, [chat_bubble(m) for m in history], f"Imported {filename or 'project'}."
    except Exception as exc:
        return no_update, no_update, no_update, f"Could not open project: {exc}"


if __name__ == "__main__":
    app.run(debug=True, port=8050)
