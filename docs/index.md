# Atlassian Cloud

Connects to Atlassian Cloud administration: list users and groups, assign roles, create policies, suspend access, and invite new accounts.

**Ask your agent**

- Which users belong to the design team group?
- Who holds the administrator role in this organization?
- How many accounts are suspended right now?

**Use it through Arbora.** Connect your assistant once with `arbora plugin install --harness <your harness>`,
then ask in plain words, or look for its tools with `find(intent="Atlassian Cloud tools")`. [How to use Arbora](/use/).

**Install it on its own**

```
pip install atlassian-agent
```

**What needs your approval.** Anything that changes data asks first, for example `admin_cloud_add_resource_to_policy`, `admin_cloud_assign_role`, `admin_cloud_assign_role_to_group`, `admin_cloud_create_policy`.

## Overview

`atlassian-agent` wraps the Atlassian REST surface — Jira and Confluence, for both
Cloud and Server / Data Center — with typed, deterministic MCP tools, and ships a
Pydantic-AI A2A agent that drives those tools conversationally. It provides:

- **A broad Atlassian tool surface** — Jira projects, issues, comments, fields,
  screens, workflows, and users, alongside Confluence pages, spaces, and users, plus
  Cloud organization administration (org, admin, API access, DLP, user management,
  user provisioning, control).
- **Two console scripts** — `atlassian-mcp` (the MCP server) and `atlassian-agent`
  (the A2A agent server with an optional web UI).
- **Tolerant REST clients** — every call returns a structured `Response` rather than
  raising, so the surface remains usable without a reachable instance and **remains
  inactive when credentials are absent**.

## Explore the documentation

<div class="grid cards" markdown>

- :material-rocket-start: **[Installation](installation.md)** — pip, source, extras, and the prebuilt Docker image.
- :material-server-network: **[Deployment](deployment.md)** — run the MCP server, the agent server, Docker Compose, Caddy + Technitium.
- :material-console: **[Usage](usage.md)** — the MCP tools, the Atlassian Python clients, and the CLI.
- :material-sitemap: **[Architecture](overview.md)** — the layered tool / API / agent design.
- :material-tag-multiple: **[Concepts](concepts.md)** — the `CONCEPT:ATL-*` registry.

</div>

## Quick start

```bash
pip install "atlassian-agent[mcp]"
atlassian-mcp                       # stdio MCP server (default transport)
```

Connect it to an Atlassian instance:

```bash
export ATLASSIAN_AGENT_URL=https://your-company.atlassian.net
export ATLASSIAN_AGENT_USER=your-email@example.com
export ATLASSIAN_AGENT_TOKEN=your_api_token
atlassian-mcp --transport streamable-http --host 0.0.0.0 --port 8000
```

See **[Installation](installation.md)** and **[Deployment](deployment.md)** for the
full matrix (PyPI extras, Docker image, all transports, the agent server, reverse
proxy, DNS).
