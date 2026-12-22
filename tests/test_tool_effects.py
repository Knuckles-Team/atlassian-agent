"""The served effect closure of the Atlassian connector.

Two rows of ``CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT`` are bound here:

- R007: every served configuration read serves a closed named output model,
  and the generated Api method narrows the upstream body to the model's
  allowlist, so a run-time-minted secret-like key in an upstream body never
  leaves the connector.
- R008: every write tool is explicitly declared destructive on its Api
  method, and every served tool's annotations follow the effect its Api
  method's declared verb and explicit declarations state — the served tool
  name plays no part.

The served surface is measured over the live server: a tool whose served
annotations drift from its Api declarations fails these tests.
"""

from __future__ import annotations

import asyncio
import importlib
import inspect
import json
import os
import pkgutil
import re
import secrets
from typing import Any, get_args

import pytest
from pydantic import BaseModel
from scion_sdk.connector import build_server
from scion_sdk.mcp.destructive import is_declared_destructive
from scion_sdk.mcp.method_tools import operation_verb

PACKAGE = "atlassian_agent"

_PAGE_FIELDS = frozenset(
    {"isLast", "maxResults", "nextPage", "self", "startAt", "total", "values"}
)

#: The served configuration reads and the closed top-level field sets of their
#: ``data`` models, documented from the upstream APIs: the Jira platform v3
#: API, the Jira Data Center agile 1.0 API and the SCIM 2.0 service-provider
#: config of RFC 7644. A served data model that drifts from these sets fails.
CONFIG_READS: dict[str, frozenset[str]] = {
    "jira_associate_projects_to_field_association_schemes": frozenset({"results"}),
    "jira_associate_schemes_to_projects": frozenset(
        {
            "description",
            "elapsedRuntime",
            "finished",
            "id",
            "lastUpdate",
            "message",
            "progress",
            "result",
            "self",
            "started",
            "status",
            "submitted",
            "submittedBy",
        }
    ),
    "jira_clone_field_association_scheme": frozenset(
        {"description", "id", "links", "name"}
    ),
    "jira_get_all_field_configuration_schemes": _PAGE_FIELDS,
    "jira_get_all_field_configurations": _PAGE_FIELDS,
    "jira_get_configuration": frozenset(
        {
            "attachmentsEnabled",
            "issueLinkingEnabled",
            "subTasksEnabled",
            "timeTrackingConfiguration",
            "timeTrackingEnabled",
            "unassignedIssuesAllowed",
            "votingEnabled",
            "watchingEnabled",
            "columnConfig",
            "estimation",
            "filter",
            "id",
            "name",
            "ranking",
            "self",
            "subQuery",
            "type",
        }
    ),
    "jira_get_custom_field_configuration": _PAGE_FIELDS,
    "jira_get_custom_fields_configurations": _PAGE_FIELDS,
    "jira_get_field_association_scheme_by_id": frozenset(
        {"description", "fieldsCount", "id", "isDefault", "links", "name"}
    ),
    "jira_get_field_association_scheme_item_parameters": frozenset(
        {"fieldId", "parameters", "workTypeParameters"}
    ),
    "jira_get_field_association_schemes": _PAGE_FIELDS,
    "jira_get_field_configuration_items": _PAGE_FIELDS,
    "jira_get_field_configuration_scheme_mappings": _PAGE_FIELDS,
    "jira_get_field_configuration_scheme_project_mapping": _PAGE_FIELDS,
    "jira_get_field_project_associations": _PAGE_FIELDS,
    "jira_get_issue_type_screen_scheme_project_associations": _PAGE_FIELDS,
    "jira_get_project_classification_config": frozenset(
        {
            "classificationLevels",
            "containerOverride",
            "defaultClassificationLevel",
            "organizationClassificationLevel",
        }
    ),
    "jira_get_shared_time_tracking_configuration": frozenset(
        {"defaultUnit", "timeFormat", "workingDaysPerWeek", "workingHoursPerDay"}
    ),
    "jira_get_workflow_scheme_project_associations": frozenset({"values"}),
    "jira_get_workflow_transition_rule_configurations": _PAGE_FIELDS,
    "jira_search_field_association_scheme_fields": _PAGE_FIELDS,
    "jira_search_field_association_scheme_projects": _PAGE_FIELDS,
    "user_provisioning_cloud_get_config": frozenset(
        {
            "authenticationSchemes",
            "bulk",
            "changePassword",
            "documentationUri",
            "etag",
            "filter",
            "meta",
            "patch",
            "schemas",
            "sort",
        }
    ),
}

#: A secret-shaped field name: a model may carry one only under a nested
#: feature model, never under a raw value type (see the guard below).
SECRET_SHAPED = re.compile(
    r"token|secret|password|api_key|apikey|credential|session|private_key",
    re.IGNORECASE,
)


def _api_methods() -> dict[str, Any]:
    """Every public method the generated Api clients define, keyed by name."""
    import atlassian_agent.api as api_package

    methods: dict[str, Any] = {}
    for info in pkgutil.iter_modules(api_package.__path__):
        module = importlib.import_module(f"atlassian_agent.api.{info.name}")
        for _class_name, cls in inspect.getmembers(module, inspect.isclass):
            if cls.__module__ != module.__name__:
                continue
            for method_name, member in vars(cls).items():
                if callable(member) and not method_name.startswith("_"):
                    methods.setdefault(method_name, member)
    return methods


@pytest.fixture(scope="module")
def served() -> dict[str, Any]:
    """The canonical served surface of the default deployment, built once."""
    for name in ("ATLASSIAN_JIRA_DEPLOYMENT", "ATLASSIAN_CONFLUENCE_DEPLOYMENT"):
        os.environ.pop(name, None)
    _, mcp = build_server(
        PACKAGE, command_args=["--transport", "stdio", "--auth-type", "none"]
    )

    async def listed() -> dict[str, Any]:
        return {tool.name: tool for tool in await mcp.list_tools()}

    return asyncio.run(listed())


#: The HTTP verbs whose operations the served surface treats as writes.
_WRITE_VERBS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

#: The ``Method: <VERB>`` line the served tool descriptions carry.
_METHOD_LINE = re.compile(r"Method:\s*(GET|POST|PUT|PATCH|DELETE)\b")


def _tool_verb(tool: Any, dispatched: list[Any]) -> str | None:
    """The verb one served tool declares: its description, else its methods."""
    match = _METHOD_LINE.search(tool.description or "")
    if match:
        return match.group(1)
    for method in dispatched:
        verb = operation_verb(method)
        if verb:
            return verb
    return None


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
def test_every_served_tool_matches_its_declared_verb(served: dict[str, Any]) -> None:
    """Every served tool's annotations follow its Api method's declared verb."""
    from atlassian_agent import tool_effects

    methods = _api_methods()
    for name, tool in sorted(served.items()):
        dispatched = tool_effects._served_tool_methods(name, methods)
        annotations = tool.annotations
        assert annotations is not None, f"{name}: no declared effect"
        verb = _tool_verb(tool, dispatched)
        declared = any(is_declared_destructive(method) for method in dispatched)
        expected = verb in _WRITE_VERBS or declared
        assert annotations.destructive_hint is expected, (
            f"{name}: served destructive is {annotations.destructive_hint}, "
            f"its declared verb {verb} and declaration {declared} "
            f"require {expected}"
        )
        assert annotations.read_only_hint is not expected, (
            f"{name}: the served read-only hint contradicts the declaration"
        )


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
def test_every_write_verb_api_method_carries_the_explicit_declaration() -> None:
    """The verb-keyed import-time loop declares every write-verb Api method."""
    methods = _api_methods()
    write_verbs = {"POST", "PUT", "PATCH", "DELETE"}
    writes = sorted(
        name
        for name, method in methods.items()
        if operation_verb(method) in write_verbs
    )
    assert writes, "no write-verb Api method found"
    undeclared = [name for name in writes if not is_declared_destructive(methods[name])]
    assert undeclared == [], f"undeclared write-verb methods: {undeclared}"


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008
def test_every_served_tool_effect_equals_its_declaration(
    served: dict[str, Any],
) -> None:
    """A tool is served destructive iff an Api method it dispatches to is declared."""
    from atlassian_agent import tool_effects

    methods = _api_methods()
    gate_forced = {
        methods[name]
        for name in (
            tool_effects._GATE_FORCED_READ_METHODS
            | tool_effects._VALUE_BEARING_READ_METHODS
        )
        if name in methods
    }
    assert gate_forced, "the gate-forced read set names no existing method"
    for name in sorted(tool_effects._GATE_FORCED_READ_METHODS):
        assert name in methods, (
            f"the gate-forced read set names a missing method: {name}"
        )
        assert is_declared_destructive(methods[name]), (
            f"{name}: the gate-forced read carries no explicit declaration"
        )
    #: The served tools that dispatch to no Api method: the knowledge-graph
    #: ingest tools, served read-only. Any other unresolved tool means the
    #: served surface drifted away from the generated Api clients.
    no_method_tools = {
        name
        for name in sorted(served)
        if not tool_effects._served_tool_methods(name, methods)
    }
    assert no_method_tools == {
        "atlassian_ingest_confluence",
        "atlassian_ingest_issues",
    }, f"served tools without an Api method: {sorted(no_method_tools)}"
    for name, tool in sorted(served.items()):
        dispatched = tool_effects._served_tool_methods(name, methods)
        declared = any(is_declared_destructive(method) for method in dispatched)
        annotations = tool.annotations
        assert annotations is not None, f"{name}: no declared effect"
        assert annotations.destructive_hint is declared, (
            f"{name}: served destructive is {annotations.destructive_hint}, "
            f"its Api declaration is {declared}"
        )
        assert annotations.read_only_hint is not declared, (
            f"{name}: the served read-only hint contradicts the declaration"
        )
        for method in dispatched:
            if is_declared_destructive(method):
                assert (
                    operation_verb(method) in _WRITE_VERBS or method in gate_forced
                ), (
                    f"{name}: a declared method is neither a write verb nor a "
                    "documented gate-forced or value-bearing read"
                )


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
def test_config_reads_serve_closed_named_models(served: dict[str, Any]) -> None:
    """Every configuration read serves the closed envelope of its named model."""
    for name, expected in sorted(CONFIG_READS.items()):
        tool = served[name]
        schema = tool.output_schema or {}
        properties = schema.get("properties") or {}
        assert properties, f"{name}: the served output schema names no properties"
        assert schema.get("additionalProperties") is False, (
            f"{name}: the served envelope is open"
        )
        data = properties.get("data") or {}
        assert set(data.get("properties") or {}) == expected, (
            f"{name}: the data model drifted from the documented fields"
        )


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
def test_no_closed_model_field_is_secret_shaped() -> None:
    """No closed model field carries a secret-shaped name holding a raw value.

    A secret-shaped name may only ride a nested feature model — the RFC 7644
    ``changePassword`` flag describes a feature, it holds no secret. A raw
    scalar or map under such a name could hold one, so the guard refuses it.
    """
    from atlassian_agent import tool_effects

    def nested_model(annotation: Any) -> bool:
        """True when the annotation is or contains a model, not a raw value."""
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            return True
        return any(nested_model(argument) for argument in get_args(annotation))

    models = [
        member
        for member in vars(tool_effects).values()
        if isinstance(member, type)
        and issubclass(member, BaseModel)
        and member is not BaseModel
    ]
    assert models, "the closure declares no models"
    for model in models:
        for name, field in model.model_fields.items():
            if SECRET_SHAPED.search(name):
                assert nested_model(field.annotation), (
                    f"{model.__name__}.{name} is secret-shaped and holds a raw value"
                )


# spec: CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007
def test_configuration_reads_drop_every_key_outside_the_model() -> None:
    """A run-time-minted secret-like key in an upstream body never leaves."""
    from atlassian_agent.api.api_client_jira_cloud import JiraCloudAPI
    from atlassian_agent.api.api_client_jira_server import JiraServerAPI
    from atlassian_agent.api.api_client_user_provisioning_cloud import (
        UserProvisioningCloudAPI,
    )
    from atlassian_agent.api.base import BaseAtlassianClient
    from atlassian_agent.models import Response

    poison = secrets.token_hex(16)

    def client_for(cls: type) -> Any:
        base = BaseAtlassianClient(
            base_url="https://example.atlassian.net",
            username="fleet@example.com",
            token=secrets.token_hex(16),
        )
        return cls(base)

    def reply(client: Any, body: Any) -> Any:
        def serve(*_args: Any, **_kwargs: Any) -> Response:
            return Response(status_code=200, data=body, message="Success")

        client.base_api.request = serve
        return client

    cloud = reply(
        client_for(JiraCloudAPI),
        {
            "attachmentsEnabled": True,
            "timeTrackingConfiguration": {"defaultUnit": "day", "apiToken": poison},
            "clientSecret": poison,
            "password": poison,
        },
    )
    out = cloud.jira_cloud_get_configuration()
    assert out.data == {
        "attachmentsEnabled": True,
        "timeTrackingConfiguration": {"defaultUnit": "day"},
    }
    assert poison not in json.dumps(out.model_dump())

    listed = reply(
        client_for(JiraCloudAPI),
        {
            "isLast": True,
            "maxResults": 50,
            "nextPage": None,
            "self": "https://example.atlassian.net/rest/api/3/fieldconfigurationscheme",
            "startAt": 0,
            "total": 1,
            "values": [{"description": "d", "id": "1", "name": "n", "apiKey": poison}],
            "internalSecret": poison,
        },
    )
    out = listed.jira_cloud_get_all_field_configuration_schemes()
    assert out.data["values"] == [{"description": "d", "id": "1", "name": "n"}]
    assert "internalSecret" not in out.data
    assert poison not in json.dumps(out.model_dump())

    board = reply(
        client_for(JiraServerAPI),
        {
            "id": 1,
            "name": "Board",
            "columnConfig": {
                "columns": [
                    {
                        "max": 99,
                        "min": 0,
                        "name": "To Do",
                        "statuses": [{"id": "1001", "self": "https://example/x"}],
                    }
                ],
                "constraintType": "None",
                "secret": poison,
            },
            "token": poison,
        },
    )
    out = board.jira_server_get_configuration(board_id=10001)
    assert out.data["columnConfig"]["columns"][0]["statuses"] == [
        {"id": "1001", "self": "https://example/x"}
    ]
    assert "secret" not in out.data["columnConfig"]
    assert "token" not in out.data
    assert poison not in json.dumps(out.model_dump())

    scim = reply(
        client_for(UserProvisioningCloudAPI),
        {
            "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"],
            "patch": {"supported": True},
            "authenticationSchemes": [
                {
                    "name": "Basic",
                    "type": "basic",
                    "primary": True,
                    "tokenEndpoint": poison,
                }
            ],
            "meta": {"resourceType": "DIRECTORY", "extra": poison},
            "clientSecret": poison,
        },
    )
    out = scim.user_provisioning_cloud_get_config(
        directory_id="f47ac10b-58cc-4372-a567-0e02b2c3d479"
    )
    assert out.data["patch"] == {"supported": True}
    assert out.data["authenticationSchemes"] == [
        {"name": "Basic", "type": "basic", "primary": True}
    ]
    assert out.data["meta"] == {"resourceType": "DIRECTORY"}
    assert "clientSecret" not in out.data
    assert poison not in json.dumps(out.model_dump())

    plain = reply(client_for(JiraCloudAPI), "a non-object upstream body")
    out = plain.jira_cloud_get_configuration()
    assert out.data is None
    assert out.message == "The reply is not a JSON object"
