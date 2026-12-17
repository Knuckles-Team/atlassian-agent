# CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT — The connector serves its packaged content

Part: conn.business.atlassian-agent — atlassian-agent

Owner: atlassian-agent. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `atlassian-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Why a new spec

The specs of this repository were read; none owns this capability. This spec states it for this connector only.

## Scope and interfaces

In scope: the rows of [requirements.md](requirements.md). Out of scope: the SDK modules and the engine, which own the shared capabilities.

## User Scenarios & Testing

### User Story 1 - The connector serves its packaged content (Priority: P1)

The `atlassian-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

**Acceptance Scenarios**:

1. **Given** the connector is configured, **When** the behaviour of row `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001` (default content) is exercised, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Test: `tests/test_default_content_surfaces.py::test_default_content_surfaces`.
2. **Given** the connector is configured, **When** the behaviour of row `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002` (declare access contracts for the competency reads of atlassian-agent) is exercised, **Then** declare access contracts for the competency reads of atlassian-agent.

### User Story 2 - The pack extends only the core ontology (Priority: P1)

The fleet operator and the engine rely on this behaviour of ``: its pack adds terms under the core ontology and declares no second copy of a core term. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `` connector built from the default branch, **When** `tests/test_ontology_extends_core.py::test_pack_declares_no_core_term` runs, **Then** the served Turtle declares none of the listed core terms.

### Edge Cases

- If `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001` is not met, its proving test fails: default content.
- If `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002` is not met, its proving test fails: declare access contracts for the competency reads of atlassian-agent.

## Requirements

- **FR-001**: Default content. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001`.
- **FR-002**: Declare access contracts for the competency reads of atlassian-agent. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002`.
- **FR-003**: The pack extends only the core ontology. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004`.
- **FR-004**: Atlassian data steward agent: keep the knowledge graph in step with Jira and Confluence. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007`.
- **FR-005**: Jira delivery lead agent. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008`.
- **FR-006**: Jira administrator agent: administer Jira configuration, access and site services safely. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R009`.
- **FR-007**: Confluence knowledge manager agent. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R010`.
- **FR-008**: Atlassian operator agent. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011`.
- **FR-009**: Atlassian organization administrator agent. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R012`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001`.
- **SC-002**: Declare access contracts for the competency reads of atlassian-agent. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002`.
- **SC-003**: The served Turtle declares none of the listed core terms. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004`.
- **SC-004**: The prompt `atlassian-data-steward` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007`.
- **SC-005**: The prompt `atlassian-delivery-lead` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008`.
- **SC-006**: The prompt `atlassian-jira-administrator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R009`.
- **SC-007**: The prompt `atlassian-knowledge-manager` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R010`.
- **SC-008**: The prompt `atlassian-operator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011`.
- **SC-009**: The prompt `atlassian-organization-administrator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R012`.

## Assumptions

- The external system is reachable with operator-supplied credentials.
- The SDK and engine contracts the rows cite are at the floors declared in `pyproject.toml`.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001` | [plan.md](plan.md) | T-001 | [test-spec.md](test-spec.md) |
| FR-002 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002` | [plan.md](plan.md) | T-002 | [test-spec.md](test-spec.md) |
| FR-003 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004` | plan.md Production caller chain | T-002 | tests/test_ontology_extends_core.py::test_pack_declares_no_core_term |
| FR-004 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007` | [plan.md](plan.md) | T-003 | [test-spec.md](test-spec.md) |
| FR-005 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008` | [plan.md](plan.md) | T-004 | [test-spec.md](test-spec.md) |
| FR-006 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R009` | [plan.md](plan.md) | T-005 | [test-spec.md](test-spec.md) |
| FR-007 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R010` | [plan.md](plan.md) | T-006 | [test-spec.md](test-spec.md) |
| FR-008 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011` | [plan.md](plan.md) | T-007 | [test-spec.md](test-spec.md) |
| FR-009 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R012` | [plan.md](plan.md) | T-008 | [test-spec.md](test-spec.md) |
