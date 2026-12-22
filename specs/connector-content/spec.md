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
- If `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007` is not met, its proving test fails: a configuration read serves an open or unnamed output model or leaks a key outside its allowlist.
- If `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008` is not met, its proving test fails: a served annotation deviates from the effect table or a write tool lacks its explicit declaration.
- If `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011` is not met, its proving test fails: a client refuses a reply, an error or a refusal of a closed tool.
- If `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R012` is not met, its proving test fails: a webhook read or the backup download does not ask for confirmation.
- If `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R013` is not met, its proving test fails: a destructive tool has no declared served function or no `confirm` argument.

## Requirements

- **FR-001**: Default content. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001`.
- **FR-002**: Declare access contracts for the competency reads of atlassian-agent. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002`.
- **FR-003**: The pack extends only the core ontology. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004`.
- **FR-004**: A configuration read is served as a closed named model. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007`.
- **FR-005**: Every write tool is explicitly declared destructive and every served tool carries the fleet effect annotation. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008`.
- **FR-006**: A closed tool delivers its replies, errors and refusals. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011`.
- **FR-007**: The webhook reads and the backup download need confirmation. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R012`.
- **FR-008**: The served function carries the write declaration. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R013`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001`.
- **SC-002**: Declare access contracts for the competency reads of atlassian-agent. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002`.
- **SC-003**: The served Turtle declares none of the listed core terms. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004`.
- **SC-004**: Every served configuration read serves a closed named output model and drops every key outside its allowlist. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007`.
- **SC-005**: The effect check over the whole served surface reports 0 violations: every write declared, every annotation matched. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008`.
- **SC-006**: The tests call each closed tool through a schema-checking client with a filled reply, an error and a refusal. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011`.
- **SC-007**: The test shows a refusal without a request and the whole reply after confirmation. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R012`.
- **SC-008**: The test covers every destructive tool of the Cloud and the Data Center surface. Rows: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R013`.

## Assumptions

- The external system is reachable with operator-supplied credentials.
- The SDK and engine contracts the rows cite are at the floors declared in `pyproject.toml`.

## Cross-connector use cases

The Atlassian classes join with the classes other fleet connectors serve through the identities the ingestion already emits: the account of a reporter, the id of a sprint, and the URL of a pull request. Each competency question joins them with the classes of the fleet connectors that carry the same identity.

### CQ-1 Which people reported Jira issues that the user-provisioning directory and the helpdesk connectors also carry?

- Join keys: the reporter account id the issue ingestion emits, matched to the SCIM account id the user-provisioning reads serve
- OWL: :reportedBy has range core:Person; :Issue is declared a subclass of core:JiraIssue, so the hub reads every reported issue as Jira work
- SHACL: every ingested :Issue carries exactly one :reportedBy node typed core:Person
- UQL: SELECT ?i ?p WHERE { ?i a :Issue ; :reportedBy ?p }

### CQ-2 Which Jira issues of an Atlassian sprint are also iterations another planning connector schedules?

- Join keys: the sprint id of the Jira board, matched to the iteration id another planning connector serves
- OWL: :Sprint is declared a subclass of core:Iteration and :inSprint links :Issue to :Sprint, so the hub reads the sprint as an iteration of its class
- SHACL: every :inSprint edge ends at a node that is a core:Iteration
- UQL: SELECT ?i ?s WHERE { ?i :inSprint ?s . ?s a core:Iteration }

### CQ-3 Which Jira issues carry a pull-request URL that the code-host connectors also serve?

- Join keys: the pull-request URL an issue carries, matched to the canonical pull-request URL a code-host connector serves
- OWL: :pullRequestUrl is a datatype property of :Issue; the URL string is the join key, so no new edge is declared
- SHACL: every :pullRequestUrl value is an https URL of the repository the issue names
- UQL: SELECT ?i ?u WHERE { ?i a :Issue ; :pullRequestUrl ?u }

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001` | [plan.md](plan.md) | T-001 | [test-spec.md](test-spec.md) |
| FR-002 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002` | [plan.md](plan.md) | T-002 | [test-spec.md](test-spec.md) |
| FR-003 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004` | plan.md Production caller chain | T-002 | tests/test_ontology_extends_core.py::test_pack_declares_no_core_term |
| FR-004 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007` | [plan.md](plan.md) | T-007 | [test-spec.md](test-spec.md) |
| FR-005 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008` | [plan.md](plan.md) | T-008 | [test-spec.md](test-spec.md) |
| FR-006 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R011` | [plan.md](plan.md) | T-011 | [test-spec.md](test-spec.md) |
| FR-007 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R012` | [plan.md](plan.md) | T-012 | [test-spec.md](test-spec.md) |
| FR-008 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R013` | [plan.md](plan.md) | T-013 | [test-spec.md](test-spec.md) |

## Overlap check

The fleet's connectors were compared before this connector was extended. `plane-agent`, `github-agent` and `gitlab-api` also serve issues, but each talks to its own system with its own endpoints, permission model and record ids. None of them reaches the issue, page, organization or directory endpoints this connector serves, and none serves wiki pages of this system. They share the core issue and document classes, not a client, so no existing connector fits.
