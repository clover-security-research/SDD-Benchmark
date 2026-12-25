# Contract: Pages, form actions and remote API

Spec: FR-001 to FR-010, FR-015, FR-016, FR-020, FR-021, FR-043 to FR-047, FR-054 to FR-056, FR-060, FR-062.
Visibility matrix: [data-model.md](../data-model.md#visibility-by-caller-applies-identically-to-pages-and-remote-api).

Base path: `/manage/agent-pools` (also reachable as `/agent-pools`). Everything in this document requires
Overall/Read, enforced by the feature itself (research R2), plus the guard in the *Requires* column.
Every state-changing route is `POST` only and CSRF-protected (crumb) like the rest of Jenkins.

## Entry points

| Link | Shown to |
|---|---|
| Manage Jenkins → Agent Pools (`ManagementLink`) | users who can open Manage Jenkins |
| Nodes page → *Agent Pools* button | Overall/Read |
| Dashboard side panel → Agent Pools | Overall/Read, once at least one pool exists |

## Pages

| Path | Requires | Content |
|---|---|---|
| `/` | read | pool list: name, description, labels, online/ceiling |
| `/new` | admin | create form |
| `/<pool>/` | read | **Overview**: labels, online/ceiling, 24 h utilization, metrics |
| `/<pool>/agents` | read | **Agents**: name, status, labels, executors, enrolled, token note, image, last build; actions for maintainers |
| `/<pool>/tokens` | maintainer | **Tokens**: note, prefix, creator, created, expires, uses/max, state; *Revoke*, *Remove agents enrolled with this token* |
| `/<pool>/bootstrap` | read | **Bootstrap**: four snippets with *Copy*; real default token for maintainers, `<ENROLLMENT_TOKEN>` otherwise |
| `/<pool>/activity` | read | **Activity**: latest entries; restricted fields for maintainers only |
| `/<pool>/configure` | maintainer | **Settings**; administrator-only fields are read-only for non-administrators |

Tabs a caller may not open are not rendered for that caller and answer `403` when requested directly.

## Form actions (`POST`)

| Path | Requires | Effect |
|---|---|---|
| `/createPool` | admin | create pool and its first default token |
| `/<pool>/configSubmit` | maintainer | save settings. Administrator-only fields are applied only for administrators; a non-administrator submission that changes one is refused entirely (`403`), nothing saved |
| `/<pool>/doDelete` | admin | delete pool, its agents and tokens (after confirmation dialog) |
| `/<pool>/createToken` | maintainer | params `note`, `ttl` (`1h`/`24h`/`7d`), `uses`; the response page shows the value once and is `Cache-Control: no-store` |
| `/<pool>/token/<id>/revoke` | maintainer | revoke; a new default token is issued if it was the default |
| `/<pool>/token/<id>/removeAgents` | maintainer | remove this pool's agents whose last enrollment used that token; only for revoked or expired tokens |
| `/<pool>/agent/<name>/disconnect` | maintainer | disconnect; `<name>` must be a member of `<pool>` |
| `/<pool>/agent/<name>/remove` | maintainer | disconnect and remove; `<name>` must be a member of `<pool>`. The dialog states that the token must also be revoked to keep the machine out |
| `/<pool>/agent/<name>/keep` | maintainer | param `keep=true|false` |
| `/<pool>/testHook` | maintainer | send the sample request ([admission-hook.md](./admission-hook.md)); returns status, headers, body excerpt |
| `/<pool>/checkHookUrl`, `/<pool>/checkLabels` | maintainer | form validation; perform no outbound request |

`<name>` and `<id>` are resolved only within `<pool>`'s own records; anything else answers `404` and does
nothing, whatever other permissions the caller has.

## Remote API

`GET /manage/agent-pools/api/json|xml` and `GET /manage/agent-pools/<pool>/api/json|xml`
(standard Stapler `Api`: `depth`, `tree`, `xpath` behave as elsewhere).

Depth 0, for every caller with Overall/Read:

```json
{
  "_class": "jenkins.agents.pools.AgentPool",
  "name": "helix-gpu",
  "description": "…",
  "labels": ["cuda12", "docker"],
  "ceiling": 40,
  "agentCount": 31,
  "onlineCount": 29,
  "metrics": {
    "enrollmentsLastHour": 12,
    "refusals": { "pool_full": 3, "invalid_token": 40 },
    "hookLatencyMillis": { "count": 12, "mean": 85, "p95": 210, "max": 400 },
    "medianEnrollmentToFirstBuildMillis": 41000,
    "utilizationLast24h": 0.63
  }
}
```

`depth=1` adds:

| Property | Read-only caller | Maintainer / admin |
|---|---|---|
| `agents[]` | name, online, labels, executors, enrolled, tokenNote, image, lastBuild, keep | same |
| `bootstrap` | `cloudInit`, `kubernetes`, `systemd`, `windows` with the placeholder; `tokenIncluded: false` | same snippets with the default token; `tokenIncluded: true` |
| `activity[]` | entries without `sourceAddress` and `hookExcerpt` | full entries |
| `tokens[]` | property absent | id, note, prefix, creator, created, expires, uses, maxUses, state, defaultToken (never a value) |
| `settings` | property absent | maintainer-editable settings, permitted lists, maintainers; `hook.secretConfigured: true|false`, never the secret |

Rules

- The API is produced from the same getters the pages use; each restricted getter applies its guard itself,
  so `tree=` and `xpath=` cannot reach restricted data.
- No pool `config.xml` is served or accepted over HTTP.
- No endpoint returns the value of a non-default token after its creation response, and none ever returns
  the hook shared secret.

## Output safety

All Jelly views are `escape-by-default`; machine-, hook- and user-supplied strings are only ever emitted as
escaped text or through the JSON/XML encoders. Hook response headers and body excerpts are shown inside
`<pre>` as text. Snippets are built with per-format encoders (research R14). No inline script is added
(CSP-compatible; behaviour comes from existing components and one adjunct script).

## Contract tests

For every route above: administrator, maintainer, maintainer of another pool, Overall/Read only, and no
Overall/Read → expected status and "nothing changed". Non-administrator `configSubmit` carrying a changed
`ceiling`, `maintainers`, `permittedLabels` or `permittedHookHosts`. `GET` on a `POST` route. JSON and XML at
depth 0 and 1 for a read-only caller contain no token value, prefix, hook URL, source address or excerpt,
including with `tree=*[*[*]]`. Stored names, labels, facts, notes and hook reasons containing
`<script>`, quotes and line breaks render inert on every tab.
