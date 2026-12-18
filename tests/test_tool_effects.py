"""Every hand-written tool states its effect (CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R020)."""

from __future__ import annotations

import asyncio
import importlib
import re
import sys

import pytest
from scion_sdk.mcp.declared_effects import declared_effects

pytestmark = pytest.mark.spec("CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R020")

PACKAGE = "atlassian_agent"


def _served() -> dict:
    module = None
    try:
        module = importlib.import_module(f"{PACKAGE}.mcp_server")
    except ModuleNotFoundError as error:
        if error.name != f"{PACKAGE}.mcp_server":
            raise
    if module is not None and hasattr(module, "get_mcp_instance"):
        argv, sys.argv = sys.argv, [sys.argv[0]]
        try:
            built = module.get_mcp_instance()
        finally:
            sys.argv = argv
        mcp = next(x for x in (built if isinstance(built, tuple) else (built,)) if hasattr(x, "list_tools"))
    else:
        from scion_sdk.connector import build_server

        mcp = build_server(PACKAGE, command_args=[])[1]
    return {tool.name: tool for tool in asyncio.run(mcp.list_tools())}


def test_every_served_tool_states_read_only_destructive_or_an_effect() -> None:
    unstated = [
        name
        for name, tool in _served().items()
        if getattr(tool.annotations, "read_only_hint", None) is not True
        and getattr(tool.annotations, "destructive_hint", None) is None
        and not (tool.meta or {}).get("effect")
    ]
    assert unstated == []


def test_the_declared_effects_name_served_tools() -> None:
    assert set(declared_effects(PACKAGE)) <= set(_served())


def test_a_tool_declared_destructive_is_served_destructive() -> None:
    served = _served()
    for name, effect in declared_effects(PACKAGE).items():
        if effect == "destructive":
            assert served[name].annotations.destructive_hint is True


# A tool generated from a POST operation reads when the body only carries a query, an expression or
# a list of ids. These verbs, found in a tool's name, mark such a tool; every match must declare
# `read` unless it is on the allow-list below.
READ_VERBS = frozenset(
    {
        "analyse",
        "check",
        "count",
        "evaluate",
        "fetch",
        "find",
        "get",
        "list",
        "lookup",
        "match",
        "migrate",  # rewrites the text of JQL queries and returns them; stores nothing
        "parse",
        "preview",
        "previews",
        "query",
        "read",
        "sanitise",
        "search",
        "suggested",
        "validate",
    }
)

# Names with a read verb that really write. Each is justified here and reviewed.
WRITES_DESPITE_A_READ_VERB = {
    # POST /rest/api/3/issue/properties/multi: "list" names the request body, the call sets the
    # properties on many issues.
    "jira_bulk_set_issues_properties_list",
}


def _method(tool) -> str | None:
    match = re.search(r"Method: (\w+)", tool.description or "")
    return match.group(1) if match else None


def test_a_post_tool_with_a_read_verb_declares_read() -> None:
    declared = declared_effects(PACKAGE)
    found = {
        name: tool
        for name, tool in _served().items()
        if _method(tool) == "POST"
        and READ_VERBS & set(name.split("_"))
        and name not in WRITES_DESPITE_A_READ_VERB
    }
    assert len(found) >= 40  # the live list, not an empty match
    wrong = {
        name: (declared.get(name), (tool.meta or {}).get("effect"))
        for name, tool in found.items()
        if declared.get(name) != "read"
        or (tool.meta or {}).get("effect") != "read"
        or tool.annotations.read_only_hint is not True
    }
    assert wrong == {}


def test_the_read_verb_allow_list_names_served_writing_tools() -> None:
    served = _served()
    for name in WRITES_DESPITE_A_READ_VERB:
        assert name in served
        assert _method(served[name]) == "POST"
        assert declared_effects(PACKAGE).get(name, "write") != "read"
        assert served[name].annotations.read_only_hint is not True
