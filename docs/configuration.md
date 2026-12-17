# Configuration, trust, and privacy

This page is the operator contract for `atlassian-agent`. Package-specific endpoint,
authentication, tool-toggle, and model settings are documented below, in
`.env.example`, and in the installed command's `--help` output. Runtime values
must be injected by the launcher; they do not belong in source, packaged skill
content, traces, or generated reports.

## Capability configuration

The current capability surface is defined by three versioned artifacts:

- the action-routed MCP tools described in the README and `docs/usage.md`;
- the compact canonical skill plus any specialist `WORKFLOW.md` procedures;
- `connector_manifest.yml` and its ontology, mappings, shapes, fixtures,
  migrations, tool-schema fingerprints, and certification metadata.

Treat those artifacts as a unit during release and deployment. Do not enable a
skill whose certification or tool-schema fingerprint does not match the
installed package. Use the compact/intent-oriented tool surface for delegated
agents; expose verbose per-operation tools only for compatibility or debugging.

## Connections and authentication

### Shared and per-suite connection settings

Every suite reads its own settings first and falls back to the shared
`ATLASSIAN_AGENT_*` values (`ATLASSIAN_AGENT_URL`, `ATLASSIAN_AGENT_USER`,
`ATLASSIAN_AGENT_TOKEN`). `ATLASSIAN_TLS_PROFILE` is the shared TLS profile
selector; TLS verification is always on.

A suite override is `ATLASSIAN_<SUITE>_URL`, `_USER`, `_TOKEN`, `_TLS_PROFILE`
and `_BEARER_TOKEN`, where `<SUITE>` is one of:

| Suite | `<SUITE>` |
|---|---|
| Jira Cloud / Server or Data Center | `JIRA_CLOUD` / `JIRA_SERVER` |
| Confluence Cloud / Server or Data Center | `CONFLUENCE_CLOUD` / `CONFLUENCE_SERVER` |
| Cloud administration suites | `ADMIN_CLOUD`, `API_ACCESS_CLOUD`, `CONTROL_CLOUD`, `DLP_CLOUD`, `ORG_CLOUD`, `USER_MGMT_CLOUD`, `USER_PROVISIONING_CLOUD` |

### Cloud or Server/Data Center

Jira and Confluence each have a Cloud client (REST v3) and a Server/Data Center
client (REST v2). `ATLASSIAN_JIRA_DEPLOYMENT` and `ATLASSIAN_CONFLUENCE_DEPLOYMENT`
(`cloud` or `server`, default `cloud`) choose the client. Each tool reads the
setting when it is called, and the tools served are that deployment's
operations, typed from the client's signatures. The two APIs share few
operations, so the tool list changes with the setting.

Since 2.4.0 the tools are named `jira_<operation>` and `confluence_<operation>`.
The earlier `jira_cloud_*` / `jira_server_*` (and Confluence) tools and the 20
action-routed tools (`atlassian_jira_*`, `atlassian_confluence_*`,
`atlassian_atlassian_*`) no longer exist; each former action is its own tool
(`action="jira_cloud_add_comment"` became `jira_add_comment`). The Cloud-only
suites and the two ingest tools keep their names.

### Authentication order

The first mode that applies is used.

| Priority | Mode | Settings | Notes |
|---|---|---|---|
| 1 | OIDC delegation (RFC 8693 token exchange) | `ENABLE_DELEGATION`, `OIDC_TOKEN_URL`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET_REF`, `AUDIENCE`, `DELEGATED_SCOPES` | The caller's token is exchanged for an Atlassian bearer token. `AUDIENCE` defaults to the resolved site URL and `DELEGATED_SCOPES` to `read:jira-work write:jira-work`. If the exchange fails, the next mode is tried. |
| 2 | 3-legged OAuth | `ATLASSIAN_OAUTH_TOKEN` | Bearer token from the 3LO consent flow. |
| 3 | Bearer token or personal access token | `ATLASSIAN_<SUITE>_BEARER_TOKEN`, else `ATLASSIAN_BEARER_TOKEN` | Sent as `Authorization: Bearer <token>`; intended for Server/Data Center personal access tokens. |
| 4 | Basic authentication | `ATLASSIAN_AGENT_USER` and `ATLASSIAN_AGENT_TOKEN` (or the suite's `_USER` / `_TOKEN`) | Email plus API token; the fallback. |

A suite is denied before any credential is resolved when the caller's identity
is not entitled to it.

## Runtime values and secrets

- Supply service endpoints, tenant identifiers, credentials, and model keys
  through environment variables or a mounted secret provider.
- Use non-personal agent aliases and opaque tenant/correlation identifiers.
- Keep developer directories, workstation names, and deployment hostnames out
  of checked-in configuration.
- Bind network transports to an explicitly chosen interface and require the
  deployment's MCP authentication policy before accepting remote traffic.
- Enable optional agent, embedding, evolution, or observability features only
  when their dependencies and backends are configured and healthy.

The checked-in examples use `localhost` for loopback-only development and
`example.invalid` for replaceable network endpoints. Neither value is a
production default.

## TLS trust

Certificate verification is required. For a private certificate authority,
mount a PEM bundle containing the required intermediate and root certificates,
then configure the client environment with `SSL_CERT_FILE` and, for
Requests-compatible clients, `REQUESTS_CA_BUNDLE`. When `uvx` must use the
native platform trust store while resolving packages, set `UV_NATIVE_TLS=true`.

Do not disable verification to work around an incomplete server chain. Keep CA
bundle locations environment-configured and stable for the runtime; never embed
a workstation path or certificate material in MCP configuration.

## Privacy and data governance

The default observability posture is metadata-only. Do not persist prompts,
message bodies, tool inputs/results, document content, raw traces, credentials,
local paths, hostnames, or personal identity unless an approved data contract
explicitly requires it. Keep Langfuse or OTLP content capture disabled unless a
reviewed retention and access policy authorizes it.

When connector ingestion is enabled, each change must carry tenant, ACL,
classification, retention, provenance, and checkpoint/delta metadata. Reject or
quarantine records that cannot satisfy that contract; never silently widen a
tenant scope. Logs and reports should contain counts, status, and opaque
references only.

## Deployment verification

1. Validate the capability bundle and skill metadata against the installed tool
   schemas.
2. Confirm required secrets are present without printing their values.
3. Check the complete TLS chain with certificate verification enabled.
4. Exercise health/readiness and one least-privilege read operation.
5. Confirm traces arrive under the expected opaque tenant/run identifiers and
   contain no captured content.
6. Record only sanitized pass/fail evidence and version identifiers.
