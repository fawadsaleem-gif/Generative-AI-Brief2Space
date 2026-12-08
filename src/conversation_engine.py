"""Gemini orchestration for Brief2Space.

The model proposes architectural information. Python owns project state,
validation, approval and calculations.
"""
import json
import os
from dotenv import load_dotenv
from google import genai

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
_CLIENT = None


def client():
    global _CLIENT
    if _CLIENT is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is missing. Add it to the project .env file.")
        _CLIENT = genai.Client(api_key=key)
    return _CLIENT


PROGRAMME_SYSTEM = """
You are Brief2Space, a conversational architectural space-programming assistant.
Return only JSON with keys:
{
 "intent":"new_project|refine_draft|modify_approved|question",
 "assistant_message":"...",
 "project_name":"...", "location":"...", "capacity":100,
 "brief":"...",
 "proposed_spaces":[{"name":"...","area":50,"zone":"Public",
  "status":"Required","description":"..."}]
}
Classify intent carefully:
- question: user asks for explanation, rationale, summary, or information and does not request a project change.
- new_project: no existing project and user gives a design brief.
- refine_draft: existing programme_review and user requests a change to the draft.
- modify_approved: existing spatial_ready project and user explicitly requests a change to the approved programme.
For question intent, preserve all project fields and proposed_spaces exactly; do not generate or replace spaces.
For refine_draft / modify_approved, apply the requested changes and preserve all unrelated spaces.
Use zones Public, Private, Service, External and status Required or Suggested.
Explicitly requested spaces are Required; useful additions may be Suggested.
Areas are preliminary assumptions, not code-compliant values. Never claim code compliance.
Do not claim a draft is approved. The architect approves in the application.
For a question, return current project metadata and current proposed_spaces unchanged.
"""


def _call_json(prompt):
    response = client().models.generate_content(
        model=MODEL, contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")
    try:
        payload = json.loads(response.text)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Gemini returned invalid JSON. Please retry.") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("Gemini response must be a JSON object.")
    return payload


def _clean_spaces(items):
    if not isinstance(items, list):
        raise RuntimeError("Gemini proposed_spaces must be a list.")
    cleaned, seen = [], set()
    for item in items:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        if not name or name.casefold() in seen:
            continue
        seen.add(name.casefold())
        area = float(item.get("area", 0))
        if area <= 0:
            raise ValueError(f"{name}: area must be greater than zero.")
        zone = item.get("zone", "Public")
        if zone not in {"Public", "Private", "Service", "External"}:
            raise ValueError(f"{name}: invalid zone {zone!r}.")
        status = item.get("status", "Suggested")
        if status not in {"Required", "Suggested"}:
            status = "Suggested"
        cleaned.append({
            "name": name, "area": area, "zone": zone,
            "status": status, "description": str(item.get("description", "")),
        })
    return cleaned


def generate_or_refine_programme(user_message, project, history=None):
    history = history or []
    prompt = f"""{PROGRAMME_SYSTEM}
CURRENT PROJECT JSON:
{json.dumps(project, ensure_ascii=False)}
RECENT CONVERSATION:
{json.dumps(history[-8:], ensure_ascii=False)}
USER MESSAGE:
{user_message}
Return JSON only.
"""
    data = _call_json(prompt)
    intent = data.get("intent", "new_project" if project.get("status") == "empty" else "question")
    if intent not in {"new_project", "refine_draft", "modify_approved", "question"}:
        intent = "question"

    # Questions must never mutate architectural project state.
    if intent == "question":
        updated = json.loads(json.dumps(project))
    else:
        spaces = _clean_spaces(data.get("proposed_spaces", []))
        if not spaces:
            raise RuntimeError("No valid spaces were returned. The existing project was preserved.")
        updated = json.loads(json.dumps(project))
        updated.update({
            "project_name": str(data.get("project_name") or updated.get("project_name") or "Untitled project"),
            "location": str(data.get("location") or updated.get("location") or ""),
            "capacity": data.get("capacity", updated.get("capacity")),
            "brief": str(data.get("brief") or updated.get("brief") or user_message),
            "proposed_spaces": spaces,
            "approved_spaces": [],
            "relationships": [],
            "adjacency_matrix": {},
            "status": "programme_review",
            "last_intent": intent,
        })

    return {
        "assistant_message": str(data.get("assistant_message") or "I've processed your request."),
        "project": updated,
        "intent": intent,
    }


ADJACENCY_SYSTEM = """
You are an architectural adjacency-planning assistant. Return only JSON:
{"relationships":[{"space_a":"A","space_b":"B","relationship":"Strong|Medium|Weak|Avoid","reason":"..."}]}
Return exactly one relationship for every unique unordered pair. No duplicates.
Treat recommendations as preliminary and context-dependent, not code compliance.
Consider functional workflow, acoustic separation, privacy, supervision, servicing,
daylight and outdoor access. Do not invent rooms.
"""


def generate_adjacencies(project_name, brief, spaces):
    prompt = f"""{ADJACENCY_SYSTEM}
PROJECT: {project_name}
BRIEF: {brief}
SPACES: {json.dumps(spaces, ensure_ascii=False)}
Generate all unique pairs exactly once. Return JSON only.
"""
    data = _call_json(prompt)
    relationships = data.get("relationships")
    if not isinstance(relationships, list):
        raise RuntimeError("Adjacency response is missing relationships.")
    valid_names = {s["name"] for s in spaces}
    cleaned, seen = [], set()
    for rel in relationships:
        if not isinstance(rel, dict):
            continue
        a, b = str(rel.get("space_a", "")).strip(), str(rel.get("space_b", "")).strip()
        kind = rel.get("relationship")
        if a not in valid_names or b not in valid_names or a == b:
            continue
        if kind not in {"Strong", "Medium", "Weak", "Avoid"}:
            continue
        key = tuple(sorted((a, b), key=str.casefold))
        if key in seen:
            continue
        seen.add(key)
        cleaned.append({"space_a": a, "space_b": b, "relationship": kind,
                        "reason": str(rel.get("reason", ""))})
    expected = len(spaces) * (len(spaces) - 1) // 2
    if len(cleaned) != expected:
        raise RuntimeError(f"Adjacency response incomplete: expected {expected} pairs, received {len(cleaned)}.")
    return cleaned
