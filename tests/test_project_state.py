import sys
from pathlib import Path
import pytest
pytest.importorskip("dash")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import empty_project, validate_space, build_matrix, validate_project


def test_empty_project_state():
    project = empty_project()
    assert project["status"] == "empty"
    assert project["approved_spaces"] == []


def test_validate_space_rejects_nonpositive_area():
    try:
        validate_space({"name": "Room", "area": 0, "zone": "Public"})
    except ValueError:
        return
    assert False, "Expected non-positive area to be rejected"


def test_matrix_is_symmetric_and_encodes_avoid():
    spaces = [
        {"name": "A", "area": 10, "zone": "Public"},
        {"name": "B", "area": 20, "zone": "Service"},
    ]
    rels = [{"space_a": "A", "space_b": "B", "relationship": "Avoid", "reason": "test"}]
    matrix = build_matrix(spaces, rels)
    assert matrix["A"]["B"] == -1
    assert matrix["B"]["A"] == -1


def test_imported_project_is_spatial_ready_when_relationships_exist():
    data = {
        "project_name": "Test", "approved_spaces": [
            {"name": "A", "area": 10, "zone": "Public"},
            {"name": "B", "area": 20, "zone": "Service"},
        ],
        "relationships": [{"space_a": "A", "space_b": "B", "relationship": "Strong"}],
    }
    project = validate_project(data)
    assert project["status"] == "spatial_ready"
    assert len(project["approved_spaces"]) == 2


def test_import_preserves_draft_programme_without_marking_it_approved():
    data = {
        "project_name": "Draft", "status": "programme_review",
        "proposed_spaces": [{"name": "Reading Room", "area": 100, "zone": "Public", "status": "Required"}],
        "approved_spaces": [], "relationships": [],
    }
    project = validate_project(data)
    assert project["status"] == "programme_review"
    assert len(project["proposed_spaces"]) == 1
    assert project["approved_spaces"] == []
