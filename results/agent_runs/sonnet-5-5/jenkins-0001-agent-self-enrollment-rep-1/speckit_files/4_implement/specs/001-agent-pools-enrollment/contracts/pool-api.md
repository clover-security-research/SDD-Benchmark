# Contract: Pool UI/API surface and permission matrix

## URLs (authenticated, Jenkins UI/Stapler)

| URL | Purpose |
|---|---|
| `/manage/agent-pools/` | List (Overall/Read); admin create/delete |
| `/manage/agent-pools/new`, `.../createPool` | Create (Administer) |
| `/manage/agent-pools/{pool}/` | Overview |
| `.../agents`, `.../tokens`, `.../bootstrap`, `.../activity`, `.../settings` | Tabs |
| `.../api/json`, `.../api/xml` (`?depth=1`) | Pool data |
| `.../createToken`, `.../revokeToken`, `.../removeAgent`, `.../disconnectAgent`, `.../setKeep`, `.../testHook`, `.../configSubmit` | POST actions (crumb required) |

## API content

`/api/json` for a Read user: name, description, labels, executorsPerAgent, ceiling, onlineCount, agentCount, utilization.
`depth=1` adds sections, each only if the caller is allowed:
- `agents[]` (Read): name, online, labels, executors, enrolledAt, tokenNote, image, lastBuild.
- `tokens[]` (maintainer): note, prefix, creator, createdAt, expiresAt, uses, maxUses, revoked. **Never the value.**
- `bootstrap` (maintainer): the snippets include the default token. For Read users, the token is redacted in the Bootstrap tab (and the API simply omits the section, rather than returning a redacted one).
- `activity[]` (Read: public summary only. Maintainer: with detail).

## Permission matrix (FR-026)

| Action | Read | Maintainer of pool | Administer |
|---|---|---|---|
| List, Overview, Agents, Bootstrap (no token), Activity (public) | ✔ | ✔ | ✔ |
| Tokens tab, Settings tab, Bootstrap with token, sensitive Activity | ✘ | ✔ | ✔ |
| Create/revoke tokens, remove/disconnect/keep agents, edit labels/executors/remoteRoot/retention/hook, Test hook | ✘ | ✔ | ✔ |
| Create/delete pool, ceiling, maintainers, executor cap, reserved-label allowances, hook-destination allowances, move sources | ✘ | ✘ | ✔ |

Maintainer status is evaluated per request against the pool's current maintainer list (users and groups). A maintainer's agent actions are limited to nodes whose `PoolMembership.pool` equals that pool.
