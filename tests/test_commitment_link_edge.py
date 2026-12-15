"""CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008: page records link to the service their commitment names."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from link_support import (
    emit,
    key_nodes,
    link_edges,
    recording,
    served_declaration,
)
from scion_sdk.ingest.live_declaration import load_declaration
from scion_sdk.links import declaration_problem, get_contract, normalize_key

PACKAGE = "atlassian_agent"
CONTRACT = "customer-commitment-link"
SOURCE = "atlassian-confluence-page-labels"
PAGES_TOOL = "confluence_get_pages"
LABELS_TOOL = "confluence_get_page_labels"
ROOT = Path(__file__).resolve().parents[1]


def _results(*names: str) -> dict[str, Any]:
    """The recorded pages plus a labels result carrying ``names``."""
    labels = {
        "status_code": 200,
        "data": {
            "results": [
                {"id": f"30{index}", "name": name, "prefix": "org.example.tags"}
                for index, name in enumerate(names)
            ],
            "links": {"base": "https://example.invalid/wiki"},
        },
        "message": "Success",
    }
    return {PAGES_TOOL: recording("pages.json"), LABELS_TOOL: labels}


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
@pytest.mark.spec("CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008")
def test_the_declared_edge_is_the_contracts_reference_edge() -> None:
    spec = load_declaration(PACKAGE).source(SOURCE)
    assert spec is not None
    (edge,) = spec.edges
    assert (edge.contract, edge.role) == (CONTRACT, "reference")
    assert edge.relationship == get_contract(CONTRACT).reference_relationship
    assert edge.target_field == "name"
    assert declaration_problem(CONTRACT, "reference", spec.record_type) is None
    pack = (ROOT / "atlassian_agent" / "ontology" / "atlassian.ttl").read_text(
        encoding="utf-8"
    )
    assert ":commitsService a owl:ObjectProperty" in pack
    assert "rdfs:subPropertyOf core:coversService" in pack


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
@pytest.mark.spec("CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008")
@pytest.mark.parametrize(
    "raw", ["platform-core", "Platform Core", " platform-core ", "PLATFORM CORE"]
)
def test_the_emitted_key_is_the_contracts_own_key(raw: str) -> None:
    report, changes, _session = emit(PACKAGE, SOURCE, _results(raw))
    key = normalize_key(get_contract(CONTRACT), raw)
    assert key == "service:platform-core"
    node_id = f"linkkey:{CONTRACT}:{key}"
    assert report.state == "completed"
    assert key_nodes(changes) == {node_id: {"contract": CONTRACT, "key": key}}
    assert link_edges(changes) == {("300", "commitsService", node_id)}


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
@pytest.mark.spec("CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008")
def test_an_unusable_key_refuses_one_edge_and_not_the_run() -> None:
    report, changes, _session = emit(PACKAGE, SOURCE, _results("TBD", "platform-core"))
    assert report.state == "completed"
    assert report.link_refusals == 1
    (sample,) = report.link_refusal_samples
    assert (sample.record_id, sample.code) == ("300", "LINK_KEY_INVALID")
    assert {source for source, _, _ in link_edges(changes)} == {"301"}


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
@pytest.mark.spec("CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008")
def test_the_served_resources_declare_the_edge() -> None:
    """The declaration read back from connector://resources keeps the edge."""
    spec = served_declaration(PACKAGE).source(SOURCE)
    assert spec is not None
    (edge,) = spec.edges
    assert (edge.contract, edge.role, edge.relationship) == (
        CONTRACT,
        "reference",
        "commitsService",
    )
