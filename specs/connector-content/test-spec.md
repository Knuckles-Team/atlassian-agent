# CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Proving test | Expected observation |
|---|---|---|---|
| T-001 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001` | `tests/test_default_content_surfaces.py` | The listings include the packaged skills, ontology and prompts. |
| T-002 | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004` | `tests/test_ontology_extends_core.py::test_pack_declares_no_core_term` | The served Turtle declares none of the listed core terms. |

## Rows awaiting bound tests
- `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002`: planned proof `tests/test_access_contracts.py::test_competency_contracts_certified`. Expected: Certification passes and the issue recording validates against key and the status, assignee, blockedBy and pullRequestUrl columns.. Refusal: A contract naming a missing tool or a recording missing a declared column fails certification..

## Row test entries

- `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R005`: `tests/test_scion_0_16.py::test_the_scion_sdk_0_16_line_is_served` — parses pyproject.toml, asserts every scion-sdk requirement holds >=0.16.0,<0.17, reads uv.lock for a resolved 0.16.x scion-sdk, and imports the SDK RefusalError the served refusals ride on.
- `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R006`: `tests/test_surface_aggregator.py::test_the_served_surface_is_byte_identical` (planned): the served surface reads byte-identical through the declaration module alone and through the aggregator's reachable modules.
- `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007`: `tests/test_tool_effects.py::test_config_reads_serve_closed_named_models` (planned): the served output schema of every configuration read is closed and names its model, the model field sets equal the documented upstream fields, and a run-time-minted extra secret-like key in an upstream body is dropped before the reply leaves the connector.
- `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008`: `tests/test_tool_effects.py::test_every_served_tool_matches_the_effect_table` (planned): the enumeration table covers every served tool, the served annotations equal the table, every write-verb Api method carries the explicit declaration, and removing one declaration or serving one raw upstream dict fails the bound tests.


## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R005` | n/a: the row reads a manifest and a lock, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: the manifest and the lock resolve whole or not at all | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R005` (the bound test fails when a pin leaves the 0.16 line or the lock resolves another line) |
| `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R006` | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R006` (a malformed aggregator re-export refuses at the reader, naming the module and the line). | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R006` (the reader follows the aggregator's in-package imports; without the reachable modules it reads nothing rather than a partial surface). | n/a: the audit reads the package offline and holds no shared state. | n/a: the audit reads every reachable module in one run and reports all gaps at once. | n/a: the read is deterministic over the package content. | n/a: the read sets no limit and walks the package only. | n/a: the audit reads the package and holds no credentials. | n/a: the re-export is a module shape inside the package; a rollback restores the single-module declaration file. |
| `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007` | n/a: the row changes no tool input, it narrows the returned body. | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R005` (the mechanism rides the annotation and declaration API of the pinned scion-sdk line). | n/a: the filter is a pure function of the response body, no shared state. | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007` (a non-object upstream body passes through the envelope unchanged and the message carries the cause). | n/a: the row changes no write; a read repeats safely. | n/a: the connector timeout applies upstream; the filter adds none. | n/a: the row holds no credential; it narrows what a read may return. | n/a: the models are additive; a rollback restores the open response and the check reports the open schemas again. |
| `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008` | n/a: the declaration loop keys on the declared HTTP verb and takes no input. | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R005` (the declaration and verb helpers ship in the pinned scion-sdk line). | n/a: the loop runs once at import, before any registration. | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008` (an import-time failure stops the server before any tool serves). | n/a: applying the declaration twice sets the same flag; the loop is idempotent. | n/a: the loop is in-process work over the client classes, no I/O. | `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008` (the declaration arms the runtime confirmation gate for every write; a read is never armed). | n/a: the mechanism is additive; removing it restores the SDK default annotations and the check reports the misses again. |
