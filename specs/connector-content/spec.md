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

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001`.
- **SC-002**: Declare access contracts for the competency reads of atlassian-agent. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002`.
- **SC-003**: The served Turtle declares none of the listed core terms. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004`.

## Assumptions

- The external system is reachable with operator-supplied credentials.
- The SDK and engine contracts the rows cite are at the floors declared in `pyproject.toml`.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001` | [plan.md](plan.md) | T-001 | [test-spec.md](test-spec.md) |
| FR-002 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002` | [plan.md](plan.md) | T-002 | [test-spec.md](test-spec.md) |
| FR-003 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004` | plan.md Production caller chain | T-002 | tests/test_ontology_extends_core.py::test_pack_declares_no_core_term |

## Cross-connector use cases

### CQ-1 Which services do the commitment and runbook pages commit to?

Joins ConfluencePage records from atlassian-agent with CmdbBusinessService from servicenow-api and FactSheet from leanix-agent.

- Join keys: the shared service key `service:{name}` of the customer-commitment-link contract; the business service name is the anchor, the page's service label is the reference.
- OWL: `atlassian:commitsService` is a sub-property of `core:coversService` with domain `core:Document` and range `core:LinkKey`; the engine derives the join over `hasLinkKey`.
- SHACL: each page record has at most one commitsService; the key node id matches `linkkey:customer-commitment-link:service:[a-z0-9-]+`.
- UQL: match (s:CmdbBusinessService)-[:hasLinkKey]->(k:LinkKey)<-[:commitsService]-(p:ConfluencePage) return s.name, p.title, count(p)

### CQ-2 Which market series price against a service a page commits to?

Joins ConfluencePage records from atlassian-agent with MacroPanel records from bellwether-mcp over the same service key.

- Join keys: the shared service key `service:{name}`; the page's service label and the panel series are both references to the key.
- OWL: `core:coversService` is derived over the key for both reference classes; no second property is declared.
- SHACL: a key node holds a contract and a key property, both strings; both sides reference it with `commitsService`.
- UQL: match (p:ConfluencePage)-[:commitsService]->(k:LinkKey)<-[:commitsService]-(m:MacroPanel) return p.title, m.record_id, k.key

### CQ-3 Which contracts depend on a service a page commits to?

Joins ConfluencePage records from atlassian-agent with Contract records from salesforce-agent over the same service key.

- Join keys: the shared service key `service:{name}`; the contract's service field is a reference and the page's service label is the other reference.
- OWL: `core:coversService` links the contract and the page to the same key node; `atlassian:commitsService` stays a sub-property of it.
- SHACL: a page label that is no service name emits no key edge; a key edge always names the customer-commitment-link contract.
- UQL: match (c:Contract)-[:commitsService]->(k:LinkKey)<-[:commitsService]-(p:ConfluencePage) return c.name, p.title, k.key
