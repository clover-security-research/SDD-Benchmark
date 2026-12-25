# Contract: Pool pages and API

| URL | Who | Notes |
|---|---|---|
| `/manage/agent-pools` | Overall/Read | list: name, labels, online/ceiling, 24 h utilization |
| `/manage/agent-pools/<pool>/` | Overall/Read | tabs Overview, Agents |
| `…/tokens`, `…/bootstrap`, `…/activity`, `…/configure` | maintainer or Administer | 403 otherwise |
| `…/api/json`, `…/api/xml` | per section | `?depth=1` adds Agents, Tokens, Bootstrap, Activity |

Per-section filtering (FR-029) is applied inside the exported-bean getters, so every depth and format is filtered identically. Token objects expose `note, prefix, creator, created, expires, uses, maxUses, revoked`, never the hash or value. The default token value appears only in Bootstrap for maintainers/administrators. Mutations (`createToken`, `revokeToken`, `removeAgent`, `keepAgent`, `testHook`, `configSubmit`, `delete`) are `@POST` with crumb and permission checks. Ceiling, maintainers and delete need Administer.

When `jenkins.agentpools.enabled=false`, none of these URLs, the enrollment endpoint or the CLI commands are registered.
