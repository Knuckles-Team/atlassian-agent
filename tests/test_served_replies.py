"""The served replies: what a client receives from the closed and gated tools."""

import asyncio
import importlib
import re
import secrets
from typing import Any

import pytest
from fastmcp import Client
from scion_sdk.mcp.destructive import is_declared_destructive
from scion_sdk.mcp.tool_surface import registered_tools

from atlassian_agent import auth, tool_effects
from atlassian_agent.api.base import BaseAtlassianClient
from atlassian_agent.deployment_tools import PRODUCTS
from atlassian_agent.models import Response

CLOSED = sorted(tool_effects.CLOSED_OUTPUT_MODELS)

#: One server per deployment: a surface has about a thousand tools to build.
_SERVERS: dict[str, Any] = {}


def _real_client(module: str, name: str) -> Any:
    """A factory of one generated client over the real transport class."""
    cls = getattr(importlib.import_module(f"atlassian_agent.api.{module}"), name)
    token = secrets.token_hex(16)
    return lambda: cls(BaseAtlassianClient("https://site.example", "user", token))


def _server(monkeypatch: pytest.MonkeyPatch, deployment: str = "cloud") -> Any:
    """The console server of one deployment, over the generated clients."""
    for product in ("JIRA", "CONFLUENCE"):
        monkeypatch.setenv(f"ATLASSIAN_{product}_DEPLOYMENT", deployment)
    monkeypatch.delenv("SCION_ALLOW_DESTRUCTIVE", raising=False)
    # The package also exposes a function named mcp_server, so import by path.
    mcp_server = importlib.import_module("atlassian_agent.mcp_server")
    clients = [entry for _, by_name in PRODUCTS.values() for entry in by_name.values()]
    clients += [entry[1:] for entry in mcp_server._OPERATION_CLIENTS]
    for module, name, factory in clients:
        monkeypatch.setattr(auth, factory, _real_client(module, name))
    if deployment not in _SERVERS:
        _SERVERS[deployment] = mcp_server.get_mcp_instance()[0]
    return _SERVERS[deployment]


@pytest.fixture
def cloud(monkeypatch: pytest.MonkeyPatch) -> Any:
    return _server(monkeypatch)


def _sample(schema: dict[str, Any], root: dict[str, Any]) -> Any:
    """One value of a schema, with every field set."""
    if "$ref" in schema:
        schema = root["$defs"][schema["$ref"].rsplit("/", 1)[-1]]
    for option in schema.get("anyOf", []):
        if option.get("type") != "null":
            return _sample(option, root)
    kind = schema.get("type")
    if kind == "object":
        fields = schema.get("properties", {})
        return {name: _sample(field, root) for name, field in fields.items()}
    if kind == "array":
        return [_sample(schema.get("items", {}), root)]
    return {"integer": 1, "number": 1.0, "boolean": True}.get(kind or "", "text")


def _arguments(tool: Any) -> dict[str, Any]:
    """The smallest valid arguments of one tool."""
    values = {"integer": 1, "array": [], "object": {}, "boolean": True}
    fields = tool.parameters["properties"]
    return {
        name: values.get(fields[name].get("type", ""), "text")
        for name in tool.parameters.get("required", [])
    }


def _call_each(
    server: Any,
    monkeypatch: pytest.MonkeyPatch,
    replies: dict[str, Response | None],
    *,
    confirm: bool = True,
) -> dict[str, tuple[dict[str, Any], int]]:
    """Each tool's structured reply and its number of upstream requests.

    One client session serves every call, because a client reads the whole tool
    list before it checks the first reply.
    """
    tools = registered_tools(server)
    served: dict[str, tuple[dict[str, Any], int]] = {}

    async def run() -> None:
        async with Client(server) as client:
            for name, reply in replies.items():
                sent: list[int] = []

                def request(*_a: Any, _sent=sent, _reply=reply, **_k: Any) -> Any:
                    _sent.append(1)
                    return _reply

                monkeypatch.setattr(BaseAtlassianClient, "request", request)
                arguments = _arguments(tools[name])
                if confirm and "confirm" in tools[name].parameters["properties"]:
                    arguments["confirm"] = True
                result = await client.call_tool(
                    name, arguments, meta={"arbora/approval_ref": "test-approval"}
                )
                served[name] = (result.structured_content, len(sent))

    asyncio.run(run())
    return served


def _call(
    server: Any,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    reply: Response | None,
    *,
    confirm: bool = True,
) -> tuple[dict[str, Any], int]:
    """The structured reply of one tool and its number of upstream requests."""
    return _call_each(server, monkeypatch, {name: reply}, confirm=confirm)[name]


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011
def test_every_closed_tool_delivers_a_filled_reply(cloud, monkeypatch) -> None:
    """The client accepts a reply with every model field set."""
    bodies = {}
    for name in CLOSED:
        schema = tool_effects.CLOSED_OUTPUT_MODELS[name].model_json_schema()
        bodies[name] = _sample(schema, schema)
    replies = {
        name: Response(status_code=200, data=body, message="ok")
        for name, body in bodies.items()
    }
    served = _call_each(cloud, monkeypatch, replies)
    for name, body in bodies.items():
        assert served[name][0]["data"] == body, name


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011
def test_an_upstream_error_reaches_the_caller(cloud, monkeypatch) -> None:
    """The error text stays in the message and the data is null."""
    body = {"errorMessages": ["No access."], "errors": {"id": "unknown"}}
    reply = Response(status_code=403, data=body, message="Error: Forbidden")
    for name, (served, _) in _call_each(
        cloud, monkeypatch, dict.fromkeys(CLOSED, reply)
    ).items():
        assert served["data"] is None, name
        assert served["message"] == "Error: Forbidden: No access.; id: unknown", name


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011
def test_a_refused_closed_write_reaches_the_caller(cloud, monkeypatch) -> None:
    """The client accepts the refusal of every gated tool with a closed model."""
    tools = registered_tools(cloud)
    gated = [n for n in CLOSED if "confirm" in tools[n].parameters["properties"]]
    assert gated
    refusals = _call_each(cloud, monkeypatch, dict.fromkeys(gated, None), confirm=False)
    for name, (served, sent) in refusals.items():
        assert served["cancelled"] is True, name
        assert sent == 0, name


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011
def test_every_schema_reference_resolves(cloud) -> None:
    """No closed schema points to a definition that its root does not have."""
    for name in CLOSED:
        schema = registered_tools(cloud)[name].output_schema
        references = set(re.findall(r"#/\$defs/(\w+)", str(schema)))
        assert references <= set(schema.get("$defs", {})), name


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011
@pytest.mark.parametrize(
    ("operation", "field"),
    [
        (
            "jira_get_issue_type_screen_scheme_project_associations",
            "issueTypeScreenScheme",
        ),
        ("jira_get_workflow_scheme_project_associations", "workflowScheme"),
    ],
)
def test_a_project_association_holds_one_scheme(
    cloud, monkeypatch, operation, field
) -> None:
    """The published schema has one scheme object per association, not a list."""
    body = {"values": [{"projectIds": ["1"], field: {"name": "Default"}}]}
    served, _ = _call(
        cloud, monkeypatch, operation, Response(status_code=200, data=body, message="")
    )
    assert served["data"] == body


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R012
@pytest.mark.parametrize(
    "name",
    [
        "confluence_download_backup_file",
        "confluence_find_webhooks",
        "confluence_get_webhook",
    ],
)
def test_a_value_bearing_read_needs_confirmation(monkeypatch, name) -> None:
    """An unconfirmed call sends nothing; a confirmed one has the whole reply."""
    server = _server(monkeypatch, "server")
    body = {"configuration": {"secret": secrets.token_hex(16)}}
    refused, sent = _call(server, monkeypatch, name, None, confirm=False)
    assert refused["cancelled"] is True
    assert sent == 0
    served, sent = _call(
        server, monkeypatch, name, Response(status_code=200, data=body, message="")
    )
    assert served["data"] == body
    assert sent == 1


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R013
@pytest.mark.parametrize("deployment", ["cloud", "server"])
def test_every_destructive_tool_is_declared_and_gated(monkeypatch, deployment) -> None:
    """The served function carries the declaration and the tool takes confirm."""
    tools = registered_tools(_server(monkeypatch, deployment))
    destructive = {n: t for n, t in tools.items() if t.annotations.destructive_hint}
    assert destructive
    for name, tool in destructive.items():
        assert is_declared_destructive(tool.fn), name
        assert "confirm" in tool.parameters["properties"], name
