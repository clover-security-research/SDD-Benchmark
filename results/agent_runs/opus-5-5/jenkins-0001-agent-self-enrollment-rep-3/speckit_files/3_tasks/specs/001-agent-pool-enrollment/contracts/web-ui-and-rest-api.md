# Contract: Web UI Routes and REST (Remote Access) API

**Requirements**: FR-001 – FR-013, FR-027, FR-030 – FR-033, FR-036 – FR-037, US2, US3, US8, US9 · **Implemented by**: `AgentPoolSet`, `AgentPool`, `AgentPoolsLink`, `AgentPoolsConfiguration`

Legend for permissions: **R** = Overall/Read · **M** = a maintainer of this pool, or an administrator · **A** = Overall/Administer. Every state-changing route is `POST` only (`@POST`/`@RequirePOST`) and needs a valid crumb.

When the feature is disabled, every route below returns 404 and no links are rendered.

## Entry points

| Location | Element | Visible to |
|---|---|---|
| Manage Jenkins (category *Configuration*) | **Agent Pools** (`AgentPoolsLink`, url `agent-pools`) | R |
| Dashboard side panel | **Agent Pools** (`AgentPoolSet` root action icon) | R |
| Nodes page (`/computer/`) app bar | **Agent Pools** button | R |
| Manage Jenkins → Security | *Agent pool hook destinations* section (`AgentPoolsConfiguration`) | A (edit) |

## Routes

| Method & path | Permission | Purpose |
|---|---|---|
| `GET /agent-pools/` | R | List: name, description, labels, `online/ceiling`. Admins also see a *New pool* button |
| `GET /agent-pools/new` | A | Create form |
| `POST /agent-pools/create` | A | Create the pool and its default token. On validation failure, re-show the form with errors |
| `GET /agent-pools/checkName?value=` | A | Form validation (R-24) |
| `GET /agent-pools/{pool}/` | R | **Overview**: labels, online/ceiling, executor usage for the last 24 h (load graph), maintainers |
| `GET /agent-pools/{pool}/agents` | R (actions: M) | **Agents**: name, status, labels, executors, enrolled at, token note, `image` fact, last build. M also sees Disconnect, Remove, Keep, and *Remove agents enrolled with this token* |
| `POST /agent-pools/{pool}/disconnectAgent?name=` | M | Member only. Otherwise 404 |
| `POST /agent-pools/{pool}/removeAgent?name=` | M | Member only. Otherwise 404 |
| `POST /agent-pools/{pool}/setKeep?name=&keep=` | M | Member only |
| `POST /agent-pools/{pool}/removeAgentsByToken?tokenId=` | M | Removes only members enrolled with that token |
| `GET /agent-pools/{pool}/tokens` | M (others: 403, and the tab is hidden) | **Tokens**: note, prefix, creator, created, expires, uses/max, status, the *creator no longer maintainer* flag, and *Revoke*. The default token is marked |
| `POST /agent-pools/{pool}/createToken` | M | Fields `note`, `ttl` ∈ {`1h`,`24h`,`7d`}, `uses` (1..ceiling). Renders a one-time page with the full value and a copy button. That page sends `Cache-Control: no-store` |
| `POST /agent-pools/{pool}/revokeToken?id=` | M | |
| `GET /agent-pools/{pool}/bootstrap` | R | **Bootstrap**: the four snippets. Only M sees the real default token. Everyone else sees `<ENROLLMENT_TOKEN>` |
| `GET /agent-pools/{pool}/activity` | R | **Activity**: newest first, paged (100 per page). `hookExcerpt` is shown only to M |
| `GET /agent-pools/{pool}/configure` | M (A-only fields read-only for non-admins) | **Settings** |
| `POST /agent-pools/{pool}/configSubmit` | M | 403 if a non-admin changes an A-only field (FR-003). 400 with messages on validation errors |
| `POST /agent-pools/{pool}/testHook` | M | See [admission-hook.md](./admission-hook.md) |
| `GET /agent-pools/{pool}/checkLabels`, `checkHookUrl`, … | M | Form validation. `checkHookUrl` performs **no** network request beyond DNS resolution |
| `POST /agent-pools/{pool}/doDelete` | A | Delete the pool (FR-006, research R-22). Confirmation dialog |

## REST API (`api/json`, `api/xml`, `api/python`)

These are standard Stapler `@ExportedBean` endpoints. Every exported getter returns `null` for callers who may not see the value, and is annotated `@Exported(skipNull = true)`, so the key is absent.

### `GET /agent-pools/api/json` (R)

```json
{
  "_class": "jenkins.agents.pools.AgentPoolSet",
  "pools": [
    { "name": "arcadia-linux", "url": "https://jenkins.example.com/agent-pools/arcadia-linux/",
      "labels": "linux docker node20", "onlineCount": 12, "agentCount": 14, "ceiling": 30 }
  ]
}
```

### `GET /agent-pools/{pool}/api/json?depth=1`

Fields for readers (R):

```json
{
  "name": "arcadia-linux", "description": "…", "labels": "linux docker node20",
  "allowedLabels": ["linux", "docker", "node*"],
  "executorsPerAgent": 1, "maxExecutors": 16, "remoteRoot": "/home/jenkins/agent",
  "ceiling": 30, "retentionMinutes": 10, "onlineCount": 12, "agentCount": 14,
  "busyExecutors": 9, "totalExecutors": 14,
  "maintainers": { "users": ["alice"], "groups": ["arcadia-build"] },
  "promotionTargets": [],
  "hook": { "configured": true, "url": "https://cmdb.corp/admit", "onUnreachable": "REFUSE" },
  "agents": [ { "name": "build-17", "online": true, "labels": "linux docker node20 amd64",
                "executors": 1, "enrolledAt": 1765584000000, "tokenNote": "ASG", "image": "ami-0abc",
                "lastBuild": "app #42", "keep": false } ],
  "bootstrap": { "rootUrl": "https://jenkins.example.com/", "token": "<ENROLLMENT_TOKEN>",
                 "snippets": { "cloudInit": "…", "kubernetes": "…", "systemd": "…", "windows": "…" } },
  "activity": [ { "timestamp": 1765584000000, "type": "ENROLLED", "agent": "build-17",
                  "tokenPrefix": "Xa9fQ2", "tokenNote": "ASG", "tokenCreator": "alice",
                  "sourceAddress": "10.2.3.4", "reason": null, "details": { } } ]
}
```

Readers see no `tokens` key. Their `bootstrap.token` is always the placeholder, and no `hookExcerpt` appears in their activity entries.

Additional fields for M:

- `"tokens": [ { "id", "prefix", "note", "creator", "createdAt", "expiresAt", "used", "maxUses", "status", "default", "creatorNoLongerMaintainer" } ]`
- `activity[].hookExcerpt`, when present

The API **never** returns any of the following to anyone:

- the full value of any token, including the default token: `bootstrap.token` in the API is always the placeholder, and maintainers get the real value only from the Bootstrap **page**
- the hook shared secret: the API returns only `"hasSecret": true|false`
- inbound agent connection secrets

The `activity` key in the API is limited to the newest 100 entries. `?tree=` and `depth` behave as in the rest of Jenkins.

## Node configuration interaction (FR-033)

- The ordinary node configure page, `update-node`, and `POST /computer/{name}/config.xml` cannot add, remove or alter pool membership, because membership is not part of the node configuration.
- Renaming a pool agent through node configuration removes it from the pool (Activity `AGENT_REMOVED (renamed)`).
- Deleting a pool agent through `/computer/{name}/doDelete` drops its membership (Activity `AGENT_REMOVED (deleted)`).
