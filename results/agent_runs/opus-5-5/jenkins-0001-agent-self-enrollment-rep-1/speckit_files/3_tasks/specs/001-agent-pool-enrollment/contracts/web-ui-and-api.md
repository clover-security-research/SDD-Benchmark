# Contract: Web UI Routes and Remote API

**Implemented by**: `AgentPoolSet` (`RootAction`, URL `agent-pools`), `AgentPool`, `AgentPoolsLink` (`ManagementLink`),
`AgentPoolsConfiguration` (`GlobalConfiguration`). Views under `core/src/main/resources/jenkins/agents/pools/`.
**Requirements**: FR-001 – FR-019, FR-034, FR-037 – FR-039, FR-045 – FR-047

Legend: **R** = Overall/Read, **M** = pool maintainer, **A** = Overall/Administer. All POSTs require a crumb.
Users without Overall/Read get the normal Jenkins refusal for every route (US7 scenario 3).

## Pages (GET)

| Route | Access | Content |
|---|---|---|
| `/agent-pools/` | R | List: name, description, labels, online/ceiling. "New pool" button for A. |
| `/agent-pools/{pool}/` (Overview) | R | labels, online/ceiling, 24 h executor utilization graph |
| `/agent-pools/{pool}/agents` | R (actions M/A) | name, status, labels, executors, enrolled-at, token note, `image` fact, last build; Disconnect/Remove/Keep for M/A |
| `/agent-pools/{pool}/tokens` | M/A | note, 6-char prefix, creator, created, expires, uses/max, Revoke |
| `/agent-pools/{pool}/bootstrap` | R | four snippets (cloud-init, Kubernetes DaemonSet, systemd, Windows service) + Copy; token pre-filled for M/A, `<ENROLLMENT_TOKEN>` placeholder for others |
| `/agent-pools/{pool}/activity` | R | entries; hook body excerpts only for M/A |
| `/agent-pools/{pool}/configure` (Settings) | M/A | form; admin-only fields read-only for M |
| `/agent-pools/new` | A | create form |
| `/manage/` link "Agent Pools" | R | → `/agent-pools/` |
| `/computer/` side panel link | R | → `/agent-pools/` |

Tokens and Settings tabs are hidden for non-M/A and their views return 403 if requested directly.

## Actions (POST, crumb required — FR-046)

| Route | Access | Effect |
|---|---|---|
| `/agent-pools/createPool` | A | create pool (+ default token) |
| `/agent-pools/{pool}/configSubmit` | M/A | save settings; non-admin change to admin-only field → 400 with message, nothing saved; label not matching permitted patterns → 400 naming the label |
| `/agent-pools/{pool}/doDelete` | A | delete pool (confirmation dialog) |
| `/agent-pools/{pool}/createToken` (`note`, `ttl`, `uses`) | M/A | renders token once in response |
| `/agent-pools/{pool}/revokeToken?id=` | M/A | revoke (+ rotate default if needed) |
| `/agent-pools/{pool}/removeAgentsOfToken?id=` | M/A | remove members whose `tokenId` matches |
| `/agent-pools/{pool}/testHook` | M/A | see [admission-hook.md](./admission-hook.md) |
| `/agent-pools/{pool}/agent/{name}/disconnect` | M/A | disconnect member |
| `/agent-pools/{pool}/agent/{name}/remove` | M/A | remove member |
| `/agent-pools/{pool}/agent/{name}/keep?value=true|false` | M/A | toggle Keep |
| `/manage/configureSecurity` section "Agent pools" | A | permitted hook hosts |

Every `{name}` action verifies the node is a member of `{pool}`; otherwise 404 and nothing changes.

## Remote API (`/agent-pools/api/json|xml`, `/agent-pools/{pool}/api/json|xml`)

Exported via `@ExportedBean`; sensitive getters return `null` (omitted) unless the caller is M/A.

```json
{
  "_class": "jenkins.agents.pools.AgentPool",
  "name": "helix-gpu",
  "description": "…",
  "labels": "gpu linux-gpu",
  "ceiling": 40,
  "online": 12,
  "total": 14,
  "executorsPerAgent": 1,
  "retentionMinutes": 10,
  "permittedLabelPatterns": ["gpu", "cuda*"],
  "allowedMoveDestinations": [],
  "hook": { "url": "https://cmdb.example.com/admit", "secretSet": true, "unreachablePolicy": "REFUSE" },
  "maintainers": { "users": ["lena"], "groups": ["mobile-team"] },
  "statistics": { "enrollmentsTotal": 120, "refusals": {"pool_full": 3}, "utilization24h": 0.62 },
  "agents":    [ { "name": "gpu-07", "online": true, "labels": "...", "executors": 1, "enrolledAt": 0, "tokenNote": "…", "image": "…", "keep": false } ],
  "bootstrap": { "snippets": { "cloudInit": "…<ENROLLMENT_TOKEN>…" } },
  "activity":  [ { "timestamp": 0, "type": "ENROLLED", "agent": "gpu-07", "hookBodyExcerpt": null } ],
  "tokens":    [ { "prefix": "a1b2c3", "note": "…", "creator": "lena", "expires": 0, "uses": 3, "maxUses": 50, "default": false, "revoked": false } ]
}
```
- depth 0: pool scalar fields + statistics. depth 1: `agents`, `bootstrap`, `activity` (+ `tokens` for M/A).
- `maintainers` is visible to R (so developers know whom to ask). The whole `hook` object is M/A only, because hook
  URLs may carry credentials in their query string and reveal internal hosts; even for M/A only `secretSet` is exported,
  never the secret.
- Bootstrap in the API **always** uses the placeholder (token values never appear in API output, FR-045).
- Never exported: token values or hashes, `encryptedValue`, hook secret, agent connection secrets; `hookBodyExcerpt`
  and `tokens` only for M/A.
