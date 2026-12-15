# CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT — Quickstart

The shortest path that shows the served behaviour working.

- `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002`: run `pytest tests/test_access_contracts.py::test_competency_contracts_certified`.
- `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007`: run `pytest tests/test_page_labels_source.py`.
- `CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008`: run `pytest tests/test_commitment_link_edge.py::test_the_served_resources_declare_the_edge` — it reads the declaration back from the served `connector://resources` and asserts the edge.
