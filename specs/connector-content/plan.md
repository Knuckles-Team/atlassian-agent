# CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).

## Summary

`pyproject.toml` declares `atlassian-mcp` as the connector identity. `create_mcp_server` resolves the packaged content of `atlassian_agent` from it.

## Technical Context

- **Language/Version**: Python 3.14 (floor 3.12)
- **Primary Dependencies**: scion-sdk, fastmcp
- **Storage**: N/A; the connector stores nothing
- **Testing**: pytest; the proof level each row names
- **Target Platform**: Linux containers
- **Project Type**: connector (MCP server)
- **Performance Goals**: N/A
- **Constraints**: one tool per API operation; shared capabilities come from the SDK
- **Scale/Scope**: 2 rows

## Constitution Check

- One owner per concept: pass. The connector owns one external system's calls, mappings and tools only.
- Connectors depend on the SDK and are called through arbora: pass.
- No ratchets: pass. The rows add no suppression.

## Project Structure

```text
pyproject.toml  existing
tests/test_default_content_surfaces.py  existing
```

## Phase 0: Research

No unknowns. Each row names the code it touches.

## Phase 1: Design

The rows are delivered in place; the design is the caller chain below.

## Phase 2: Task approach

`tasks.md` holds one task line per row, producer first.

## Complexity Tracking

None. The constitution check passed.

## Build contract

The repository pre-commit hooks apply: `ruff-format`, `connector-standard`, `secrets`, `tests-fast`. Each row names its proving test. No suppression and no duplicate implementation.

## Production caller chain

1. `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001`: the scion_sdk.connector entry point atlassian-mcp in pyproject.toml resolves to atlassian_agent/__init__.py::connector (line 100), and the atlassian-mcp console script runs atlassian_agent/mcp_server.py::mcp_server (line 249), which builds the server with ConnectorContent.for_package at line 225.
2. `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004`: the ontology loader reads `atlassian_agent/ontology/` at server start; the engine imports the served pack and finds no redeclared core term.
3. `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007`: MCP `prompts/list` -> `atlassian_agent/prompts/atlassian-data-steward.json` served by the SDK from the package.
4. `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008`: MCP `prompts/list` -> `atlassian_agent/prompts/atlassian-delivery-lead.json` served by the SDK from the package.
5. `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R009`: MCP `prompts/list` -> `atlassian_agent/prompts/atlassian-jira-administrator.json` served by the SDK from the package.
6. `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R010`: MCP `prompts/list` -> `atlassian_agent/prompts/atlassian-knowledge-manager.json` served by the SDK from the package.
7. `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011`: MCP `prompts/list` -> `atlassian_agent/prompts/atlassian-operator.json` served by the SDK from the package.
8. `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R012`: MCP `prompts/list` -> `atlassian_agent/prompts/atlassian-organization-administrator.json` served by the SDK from the package.

## Cross-repo seams

none. The cited owner rows are library capabilities the connector calls in process; spec.md names them.
