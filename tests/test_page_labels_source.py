"""CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007: the page-labels read is a declared source."""

from __future__ import annotations

import pytest
from link_support import emit, recording
from scion_sdk.ingest.live_declaration import load_declaration

PACKAGE = "atlassian_agent"
SOURCE = "atlassian-confluence-page-labels"
PARENT = "atlassian-confluence-pages"
PAGES_TOOL = "confluence_get_pages"
LABELS_TOOL = "confluence_get_page_labels"


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
@pytest.mark.spec("CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007")
def test_the_page_labels_source_fans_out_over_the_pages_source() -> None:
    spec = load_declaration(PACKAGE).source(SOURCE)
    assert spec is not None
    assert spec.tools == (LABELS_TOOL,)
    assert spec.record_type == "ConfluencePage"
    assert spec.records_path == "data.results"
    assert spec.id_field == "id"
    assert spec.for_each is not None
    assert (spec.for_each.source, spec.for_each.argument, spec.for_each.field) == (
        PARENT,
        "id_",
        "id",
    )


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
@pytest.mark.spec("CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007")
def test_the_source_reads_one_page_per_parent_record() -> None:
    pages = recording("pages.json")
    labels = recording("page_labels.json")
    report, changes, session = emit(
        PACKAGE,
        SOURCE,
        {PAGES_TOOL: pages, LABELS_TOOL: labels},
    )
    assert report.state == "completed"
    page_ids = [page["id"] for page in pages["data"]["results"]]
    child_calls = [
        arguments for name, arguments in session.calls if name == LABELS_TOOL
    ]
    assert [arguments["id_"] for arguments in child_calls] == page_ids
    entities = [entity for batch in changes for entity in batch.entities]
    records = [entity for entity in entities if entity.node_type != "LinkKey"]
    assert {entity.node_type for entity in records} == {"ConfluencePage"}
    assert {entity.id for entity in records} == {
        label["id"] for label in labels["data"]["results"]
    }
