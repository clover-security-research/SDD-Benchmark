# Contract: Web UI pages, form actions and read API

**Requirements**: FR-001 – FR-011, FR-018, FR-039 – FR-041, FR-043 – FR-046

All URLs are below the protected root; anonymous access follows Overall/Read. Every state-changing endpoint is `@RequirePOST` / `@POST` and requires a valid crumb (FR-011). "M" = maintainer of the pool or Overall/Administer; "A" = Overall/Administer; "R" = Overall/Read.

## Pages

| URL | Object / view | Permission | Content |
|---|---|---|---|
| `/manage/agent-pools/` | `AgentPoolSet/index.jelly` | R | list: name, description, labels, `online/ceiling`; *New pool* button (A); link to *Settings* (A) |
| `/manage/agent-pools/new` | `AgentPoolSet/new.jelly` | A | creation form (all FR-002 fields) |
| `/manage/agent-pools/configure` | `AgentPoolsConfiguration` form | A | reserved labels, allowed hook destinations |
| `/manage/agent-pools/{pool}/` | `AgentPool/index.jelly` (Overview tab) | R | labels, online/ceiling, 24 h utilization (SVG sparkline from `utilization`), description |
| `/manage/agent-pools/{pool}/agents` | `agents.jelly` | R (actions M) | name, status, labels, executors, enrolled-at, token note, `image` fact, last build; actions *Disconnect*, *Remove*, *Keep/Unkeep* (M) |
| `/manage/agent-pools/{pool}/tokens` | `tokens.jelly` | **M** (else 403) | prefix, note, creator, created, expires, `uses/maxUses`, state, *Revoke*, *Revoke & remove agents*; *New token* form |
| `/manage/agent-pools/{pool}/bootstrap` | `bootstrap.jelly` | R | 4 snippets with `l:copyButton`; token for M, `<ENROLLMENT_TOKEN>` placeholder otherwise; warning if root URL unset |
| `/manage/agent-pools/{pool}/activity` | `activity.jelly` | R | newest first, paginated 100/page; hook response bodies only for M |
| `/manage/agent-pools/{pool}/configure` | `configure.jelly` (Settings tab) | M (admin fields read-only for non-A) | FR-002 fields, hook (URL, secret "set/not set" + replace, on-unreachable), *Test hook* (M), *Delete pool* (A) |
| `/manage/agent-pools/metrics/` | `AgentPoolMetrics` | Overall/SystemRead | metrics (API only) |

Navigation (FR-001): Manage Jenkins entry (`AgentPoolsLink`, category Configuration), Nodes page app-bar button "Agent Pools", dashboard side-panel `RootAction` "Agent Pools" (shown to R).

## Form/POST actions

| Endpoint (POST) | Permission | Parameters | Result |
|---|---|---|---|
| `/manage/agent-pools/createPool` | A | form JSON | redirect to pool; creates default token |
| `/manage/agent-pools/configure/configSubmit` | A | reserved labels, destinations | redirect |
| `/manage/agent-pools/{pool}/configSubmit` | M; admin fields require A | form JSON | `FormValidation` errors for protected labels (FR-030), non-allowed hook host for non-A (FR-035), ranges; non-A changes to admin fields → 403 |
| `/manage/agent-pools/{pool}/testHook` | M | none (uses saved or submitted URL/secret) | JSON per [admission-hook.md](./admission-hook.md#test-hook-response-ui--post-testhook) |
| `/manage/agent-pools/{pool}/doDelete` | A | — | FR-005, redirect to list |
| `/manage/agent-pools/{pool}/createToken` | M | `note`, `ttl ∈ {1h,24h,7d}`, `maxUses` | page/JSON showing full value **once** (`Cache-Control: no-store`) |
| `/manage/agent-pools/{pool}/token/{id}/revoke` | M | `removeAgents=true|false` | redirect to Tokens |
| `/manage/agent-pools/{pool}/agent/{name}/disconnect` | M | — | disconnect (pool membership checked) |
| `/manage/agent-pools/{pool}/agent/{name}/remove` | M | — | remove (membership checked; FR-010) |
| `/manage/agent-pools/{pool}/agent/{name}/keep` | M | `keep=true|false` | toggle |

Every `do*` method calls the same `AgentPool.checkMaintainerAccess()` / `Jenkins.checkPermission(ADMINISTER)` used by the CLI (FR-009).

## Read API (Stapler `api/json`, `api/xml`, `api/python`) — FR-043

`GET /manage/agent-pools/api/json` (R):

```json
{ "_class": "jenkins.agentpools.AgentPoolSet",
  "pools": [ { "name": "helix-gpu", "labels": "gpu", "online": 12, "agentCount": 14, "ceiling": 40 } ] }
```

`GET /manage/agent-pools/{pool}/api/json?depth=1`:

```json
{
  "_class": "jenkins.agentpools.AgentPool",
  "name": "helix-gpu",
  "description": "…",
  "labels": "gpu",
  "executorsPerAgent": 1,
  "maxExecutorsPerMachine": 8,
  "ceiling": 40,
  "retentionMinutes": 10,
  "online": 12,
  "agentCount": 14,
  "hookConfigured": true,
  "hookSecretSet": true,
  "utilization": [ { "t": 1765584000000, "busy": 9, "total": 14 } ],
  "agents": [ { "name": "ip-10-4-17-22", "online": true, "labels": "amd64 cuda12 docker gpu linux",
               "executors": 2, "enrolledAt": 1765584000000, "tokenNote": "asg", "image": "ami-0abc",
               "keep": false, "lastBuild": "job/foo/42/" } ],
  "bootstrap": { "rootUrlConfigured": true,
                 "snippets": { "cloudInit": "…", "kubernetes": "…", "systemd": "…", "windows": "…" },
                 "tokenIncluded": false },
  "activity": [ { "timestamp": 1765584000000, "type": "ENROLLED", "agent": "ip-10-4-17-22",
                  "actor": "token:Ab3dE9", "sourceAddress": "10.4.17.22", "details": { } } ],
  "tokens": null
}
```

Visibility rules:

| Field | R only | M / A |
|---|---|---|
| `tokens` | `null` (omitted) | list of `{id, prefix, note, creator, createdAt, expiresAt, maxUses, uses, state, isDefault}` — **never** a value or hash |
| `bootstrap.snippets` token | placeholder `<ENROLLMENT_TOKEN>` | current default token value |
| `activity[].hookResponseBody` | omitted | present when recorded |
| hook URL | shown | shown |
| hook secret | never (only `hookSecretSet`) | never (only `hookSecretSet`) |

## Disabled feature

With `-Djenkins.agentpools.enabled=false`: all URLs above return 404, links are absent, `PoolAgent` nodes remain visible under `/computer/` as ordinary nodes.
