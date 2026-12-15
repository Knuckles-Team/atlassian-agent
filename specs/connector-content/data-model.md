# CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT — Data model

Entities, classes and tables this spec adds, one section per row.

## CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002

Row title: Declare access contracts for the competency reads of atlassian-agent.

Definition from the row: Entities: entity `issue` (class work item, key `key`, columns status, assignee, blockedBy, pullRequestUrl).

## CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007

Row title: The connector declares the page-labels read as an ingest source.

Definition from the row: the label record is the upstream label shape — `id`, `name` and `prefix`, all strings — read per page through the existing page-labels read tool. The record enters the sync with the page record type `ConfluencePage`, the record id is the label's `id` and the title field is the label's `name`. No new entity: the pages source and the labels source share the record type, and the record-type map stays the shared one.

## CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008

Row title: A page record links to the service its commitment names.

New ontology term: `commitsService` — an `owl:ObjectProperty`, a sub-property of `core:coversService`, domain `core:Document` and range `core:LinkKey`, declared in `atlassian_agent/ontology/atlassian.ttl`. The edge targets the shared key node `linkkey:customer-commitment-link:service:<label>`, whose properties are `contract` and `key`, both strings. The SDK mints the key node and normalizes the key; this repository declares the property and the edge only.
