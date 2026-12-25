# Contract: Pool data (JSON/XML) and UI endpoints

Base: `{rootUrl}/manage/agent-pools/` (list: `api/json`); pool pages live at `{rootUrl}/manage/agent-pools/{pool}/` with tabs `./`, `agents`, `tokens`, `bootstrap`, `activity`, `configure`. The enrollment endpoint is the separate root-level `{rootUrl}/agent-pool-enroll/{pool}/enroll` (see [enrollment-api.md](enrollment-api.md)).

`GET …/{pool}/api/json|xml` via `@ExportedBean`:
- Overall/Read: `name, description, labels, onlineAgents, ceiling, executorUtilization24h, agents[{name,status,labels,executors,enrolledAt,lastBuild}]`, redacted `activity[{type,agent,time}]`.
- `?depth=1` as maintainer/admin additionally: `tokens[{id,prefix,note,createdBy,createdAt,expiresAt,uses,maxUses,status}]`, `bootstrap{defaultTokenPrefix,defaultToken,snippets}`, full `activity`, `metrics`, `hook{url,failurePolicy}` (never the secret).
- Read users at any depth: no tokens, bootstrap, hook, or sensitive activity fields.

State-changing endpoints (`@POST`, crumb required, permission in parentheses): `createPool` (admin), `doConfigSubmit` (maintainer; ceiling/maintainers/moveSources admin only), `deletePool` (admin), `createToken` / `revokeToken` / `removeTokenAgents` (maintainer), `removeAgent` / `disconnectAgent` / `setKeep` (maintainer), `testHook` (maintainer), `saveReserved` and `saveHookDestinations` (admin).
