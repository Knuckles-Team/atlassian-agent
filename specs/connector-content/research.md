# CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT — Research

Findings that support the design decisions of [plan.md](plan.md), stated in this
platform's terms. Rows: [requirements.md](requirements.md).

## Grounding

- `atlassian_agent/api/api_client_confluence_cloud.py:1575` and `atlassian_agent/api/api_client_confluence_server.py:796`: the page-labels read already exists in both API clients and matches the upstream operation one to one — the cloud method sends GET `/pages/{id}/labels` (query params prefix, sort, cursor, limit), the server method GET `/rest/api/content/{id}/label`; upstream is the Atlassian Cloud platform REST API v2, label group, https://developer.atlassian.com/cloud/confluence/rest/v2/api-group-label/, operationId `getPageLabels`, whose machine-readable OpenAPI confirms a 200 reply is `MultiEntityResult<Label>` with `results` items holding the string fields `id`, `name` and `prefix`; no API-client change is needed.
- `atlassian_agent/connector_sources.py:13`: the pages source reads the page listing, and the listing's page bulk schema carries no labels field — labels are a separate per-page endpoint in the same upstream OpenAPI, so an edge keyed on a label cannot sit on the pages source's records.
- `atlassian_agent/mcp_server.py:198`: the deployment facade names one served tool per API operation, so the cloud client method is served as `confluence_get_page_labels`; `atlassian_agent/connector_contracts.py:11475` shows the tool is already named by a served link, so declaring a source over it adds no surface gap.
- `SCION-SOURCE-INGEST-R926.8`: the link contract `customer-commitment-link` ships with the SDK from the 0.17 line — its reference classes include `ConfluencePage`, its reference relationship is `commitsService`, its derived property is `coversService`, and its normalizer keys a service label as `service:{name}`; `SCION-SOURCE-INGEST-R926.3`: a value the contract cannot turn into a key refuses that one edge with `LINK_KEY_INVALID` and the run still completes.
- `SCION-SOURCE-INGEST-R004.28`: the fan-out over another source is the SDK's declared pattern — `for_each` is `{source, argument, field}`; the runner sweeps the parent source and runs the child once per distinct parent value with the value passed as the named tool argument; an undeclared parent and a cycle are typed refusals.

## Assumptions

- A-1: The served tool result nests the label list where the records path reads it — the response wrapper's `data` field holds the parsed body, so the labels list reads at `data.results`. Status: resolved-by-fact `atlassian_agent/models.py:18` Decision: declare the records path `data.results` on the new source, as the pages source does.
- A-2: The page id the fan-out passes is the pages source's record id — the pages source declares id field `id` and the labels tool takes the page id as its `id_` argument. Status: resolved-by-fact `atlassian_agent/connector_sources.py:15` Decision: fan out over the parent field `id` into the tool argument `id_`.
- A-3: The label name is the value the commitment key reads — the packet for this repository reads the service label on the commitment or runbook page, and the contract normalizer turns a label name into `service:{name}`. Status: decided D-1 Decision: declare the edge's target field `name` and add no key function of this repository's own; the SDK owns the normalizer.

## Gap sweep

- crud: n/a: the source is read-only; the fan-out reads the existing labels operation and writes nothing back.
- consumers: `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008` (the edge row consumes the source's records) and the engine derivation over the shared key.
- config: n/a: no new setting; the deployment choice already exists (ATLASSIAN_CONFLUENCE_DEPLOYMENT) and the source names no credential.
- docs: n/a: the served declaration and the ontology pack carry the new source and property; no published page changes shape.
- observability: n/a: the run report counts what the rows emit; the refusal counter the edge row rides is the SDK's.
- security-privacy: n/a: the read rides the existing client credential path; label names are page metadata the reader already sees.
- performance: n/a: the fan-out is bounded by the SDK runner's parent bound; one extra read per page, no polling.
- deploy: n/a: no new artifact or entry point; the source ships inside the connector pack.
- non-goals: n/a: the rows do not emit the anchor side of the contract; the anchor emitters and the engine own the derivation.

## Contradictions

- same-repo: none found — the pages listing and the labels read are separate upstream operations and no existing row declares a labels source or a link edge.
- cross-repo-index: none found — the contract row SCION-SOURCE-INGEST-R926.8 names `ConfluencePage` and `commitsService`, matching this pack's declarations.
- constitution: none found — the change extends the owning spec, adds no ratchet and adds no suppression.
- ecosystem-boundaries: none found — the connector owns the vendor call and the declaration; the SDK owns the contract and the key normalizer; the engine owns the derivation.

## Alternatives

- Declare the edge on the existing pages source: Rejected: the page listing records carry no labels, so the edge would have no value to key on.
- Read one page by id with its labels included: Rejected: the single-object reply cannot be decoded as a record list, because the records path must resolve to a list.
- Declare the labels source under a record type outside the contract's reference classes: Rejected: the declaration loader refuses a role or class mismatch at load time, before any sync starts.
- Add a combined tool that merges the listing and the labels read: Rejected: the served surface is one tool per API operation and the upstream reads are already separate operations.

## Review

- Author: opencode lane agent (wave-3, branch oc/w3-atlassian)
- Reviewer: pending
