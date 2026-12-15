# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Declare the page-labels read as an ingest source: one source reads each page's labels through the existing labels operation, fanned out over the pages source.
- Emit the customer-commitment-link reference edge for the page records: each label record links to the shared service key of the service its commitment names, as a reference; a value the contract cannot turn into a key refuses that one edge and the run still completes.

### Changed
- Require scion-sdk 0.17.1: the connector's link rows ride the SDK's typed refusals and the link contracts the SDK ships from that line.

## [2.4.10] - 2026-12-03

### Changed
- Require scion-sdk 0.14.1. The server starts under the SDK's served-security profile and its owner-approval check.

## [2.4.9] - 2026-11-12

### Changed
- Declare tool-use contracts for all served tools, links, data locations, business roles, role prompts and per-domain skills.
- Rename the `action` query parameter of the audit-event and project-search operations to `event_action` / `permission_action` (the upstream query key is unchanged).
- `Epic` extends `Issue` in the ontology.
- Require `scion-sdk>=0.10.1,<1.0.0`.

## [2.4.8] - 2026-11-06

### Security
- Relock `oauthlib` 4.0.0 to 4.0.1 (CVE-2026-49272) so the release-gate dependency audit passes.

## [2.4.7] - 2026-11-06

### Fixed
- A non-success HTML reply (a removed site, a login redirect) is reduced to its text in the response message instead of being returned whole as data; JSON error bodies surface their `errorMessage`.

## [2.4.6] - 2026-10-30

### Changed
- Require `scion-sdk>=0.6.4,<0.7.0`; `uv.lock` relocked.

## [2.4.0] - 2026-10-18

### Changed
- Jira and Confluence: one `jira_<operation>` / `confluence_<operation>` tool per
  operation; Cloud or Server/DC comes from `ATLASSIAN_JIRA_DEPLOYMENT` /
  `ATLASSIAN_CONFLUENCE_DEPLOYMENT` when the tool is called. Replaces the
  per-deployment `jira_cloud_*` / `jira_server_*` (and Confluence) tools.

### Removed
- The 20 action-routed tools (`atlassian_jira_*`, `atlassian_confluence_*`,
  `atlassian_atlassian_*`); every action is its own tool.

## [0.13.0] - 2026-05-22

### Added
- Created complete programmatic registration test coverage ensuring all refactored FastMCP tools are verified dynamically.
- Implemented robust error boundary handling and edge-case validation for dynamic routing client invocations.

### Changed
- **Architectural Consolidation**: Refactored 8 monolithic, static if-else parameterless Atlassian Admin/Org/Control/DLP/User Management MCP tool functions into dynamic, highly maintainable wrappers using `params_json` and `execute_client_method`.
  - Consolidated over 1,400 lines of boilerplate into less than 300 lines of extremely clean, readable code.
  - Reduced Cyclomatic Complexity of MCP server registration layer by thousands of units.
- **Improved Test Isolation**: Refactored eager module import pattern in `atlassian_agent/__init__.py` to safely expose package members dynamically, preventing global pollution.

### Fixed
- **Security Vulnerability Resolution (CWE-94)**: Removed high-severity code injection vulnerability in `tests/test_startup_coverage.py` by replacing unsafe dynamic execution (`compile()` / `exec()`) with isolated process execution (`subprocess.run`).
- **Resolved Mocking Order Dependencies**: Corrected internal mocking interaction order of `importlib.import_module` in test suite setup to ensure perfect unit testing reliability.
