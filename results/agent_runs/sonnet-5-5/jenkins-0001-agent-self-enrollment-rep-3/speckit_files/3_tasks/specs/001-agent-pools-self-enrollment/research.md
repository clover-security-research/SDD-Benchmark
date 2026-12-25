# Research: Agent Pools & Self-Enrollment

No `NEEDS CLARIFICATION` markers remained in the Technical Context. The items below are the design decisions the spec delegated to planning. Each was decided without outside input.

## R1. Where the code lives
- **Decision**: In `core/`, package `jenkins.agents.pools`, with CLI classes in `hudson.cli`.
- **Rationale**: The spec adds a Manage Jenkins page, Nodes integration, a root endpoint and CLI commands, none of which a plugin could add for a property-gated core feature. `jenkins.agents.WebSocketAgents` and `hudson.cli.*` set the precedent.
- **Alternatives**: A bundled plugin, rejected because the repository has no plugin module for this. A new Maven module, rejected as unneeded complexity.

## R2. Enrollment endpoint
- **Decision**: An `UnprotectedRootAction` with URL name `agent-pools` handling `POST /agent-pools/<pool>/enroll` through a `doDynamic`/`getDynamic` route. The endpoint reads the body with a hard 64 KB cap, parses with `net.sf.json`, and returns JSON. Errors use `{error, message}`.
- **Rationale**: `UnprotectedRootAction` is the existing way to avoid session and crumb requirements (see `WebSocketAgents`, `HealthCheckAction`). The action is only registered when `jenkins.agentpools.enabled` is not `false` (`@Extension` with an enablement check in `getUrlName()` returning null).
- **Alternatives**: A servlet filter, rejected as heavier and outside the Stapler security model.

## R3. Permissions and maintainers
- **Decision**: Reuse `Jenkins.ADMINISTER` for administrator-only operations. Maintainer rights are a per-pool check (`AgentPool.isMaintainer(Authentication)`: user id match, or a group in `Authentication.getAuthorities()`), evaluated on every request. No new global permission is added in v1.
- **Rationale**: FR-030 grants rights per pool, so a global `Permission` cannot express them without `ACL` per object. A custom `ACL` on `AgentPool` would add the pool-level checks in one place but needs a security-realm-agnostic way to match groups. `Authentication.getAuthorities()` is what core already uses for groups. Evaluating at request time satisfies "loses rights at the next request".
- **Alternatives**: New `Permission` in a new `PermissionGroup`. Rejected because it would show up in every authorization strategy matrix and does not carry the per-pool scope.

## R4. Concurrency model
- **Decision**: Two short critical sections per pool, with no network I/O inside either.
  1. *Reserve*: under the pool's lock, validate the token, check the ceiling (counting agents plus in-flight reservations), increment a **pending** use counter and record a reservation keyed by resolved name.
  2. Outside any lock: call the admission hook.
  3. *Commit*: under the lock, create/update the node, convert the pending use to a recorded use, and persist; on any failure, release the reservation.
- A per-name map serializes two enrollments resolving to the same name, so the second becomes a returning-machine update.
- **Rationale**: FR-019 forbids holding a pool-wide lock during the hook call and requires ceiling, token-use and name uniqueness never to be exceeded. Reservations make oversubscription impossible while hooks run.
- **Alternatives**: One lock around everything, rejected because a slow hook would block the pool (US7). Optimistic retry without reservations, rejected because it would let hooks run for requests that later lose the race.

## R5. Atomic persistence of node + token use (FR-022)
- **Decision**: Persist the token-use increment, the activity entry and the pool-membership property in one ordered sequence: (a) write the node with `Nodes.addNode` (which already rolls back in memory if saving fails), (b) save the pool store with the use count. The use count is stored *with* the agent's enrolled token id, so on startup a reconciliation step recomputes each token's uses as `max(stored, number of agents carrying that token id)`. A crash between (a) and (b) therefore never leaves an agent without its use.
- **Rationale**: Jenkins has no cross-file transaction. Deriving counts from the agents' own persisted property gives the "never a lost use while an agent exists" guarantee. The reverse case (use recorded, no agent) is prevented by saving the node first.
- **Alternatives**: A write-ahead journal, rejected as over-engineered for the guarantee needed.

## R6. Token storage
- **Decision**: Tokens are 32 random bytes from `SecureRandom`, URL-safe Base64 with a fixed prefix. Stored as a SHA-256 hash (high-entropy secret, so a slow hash is not needed) plus the 6-character visible prefix. Comparison uses `MessageDigest.isEqual`. The **default token** value is stored encrypted with `Secret` so the Bootstrap tab can show it (FR-012), and is shown only to maintainers/administrators.
- **Rationale**: Meets FR-010 (no recoverable plain values except where FR-012 requires) and SC-008.
- **Alternatives**: Plain storage, rejected. A signed (HMAC/JWT) token with no server state, rejected because revocation and use counts need server state.

## R7. Admission hook and SSRF protection
- **Decision**: `AdmissionHookClient` uses the controller's `ProxyConfiguration`, a 10 s total timeout, and **manual redirect handling** (max 5 hops). Every hop (initial URL and redirects) is resolved, and **all** resolved addresses must be routable. Loopback, link-local (including 169.254.169.254), site-local/ULA, multicast, unspecified and IPv4-mapped IPv6 equivalents are refused unless covered by an administrator-managed allow list (system property `jenkins.agentpools.hook.allowedNetworks`, a comma-separated CIDR list). The connection then goes to the validated address to avoid DNS rebinding. The secret header is dropped on any cross-host redirect. The same guard runs at configuration save, on Test hook, and at call time. Test hook output is truncated (2 KB), decoded as text and HTML-escaped; the secret is a `Secret` field that is never rendered.
- **Rationale**: FR-025, FR-027, SC-008. Maintainers are not administrators, so internal-address access has to be an admin decision.
- **Alternatives**: Validate only at configuration time, rejected because of DNS rebinding and redirects.

## R8. Label policy
- **Decision**: `LabelPolicy` computes pool + reported + hook + `os` + `arch`, validates each with `Label.parseExpression`-safe atom rules (`Jenkins.checkGoodName`-style, no whitespace/operators), and drops protected labels. The protected set is every label from `Jenkins.getNodes()` whose node lacks `PoolAgentProperty`, plus the built-in node's labels, evaluated at enrollment and when a maintainer saves pool labels (rejected for maintainers, allowed for administrators).
- **Rationale**: FR-017, with the cost bounded by node count and cached per enrollment batch (invalidated by `NodeListener`).

## R9. Metrics (FR-033)
- **Decision**: Core has no metrics library, so `PoolMetrics` keeps in-memory counters and timers (enrollments/min, refusals by reason, hook latency, agents per pool, time to first build via a `RunListener`/`ComputerListener`) exposed through the pool JSON API and a `jenkins.agents.pools.metrics` MBean-free accessor that the Metrics plugin can bridge.
- **Alternatives**: Add Dropwizard Metrics to core, rejected as a new dependency.

## R10. Throttling and refusal aggregation (FR-021, edge cases)
- **Decision**: Per-source (remote address, not `X-Forwarded-For` unless Jenkins' configured reverse proxy handling applies) sliding window: after 10 failures in 1 minute, respond 429 with `Retry-After` and record **one** aggregated Activity entry per source per window with a count. Body cap 64 KB. Throttle state is in memory with bounded size (LRU).
- **Rationale**: Prevents token guessing and Activity flooding while keeping the spec's status set (429 is added only for throttling; the spec's 401/403/409/503 are otherwise unchanged).

## R11. Activity log storage
- **Decision**: One bounded file per pool, rewritten via `AtomicFileWriter` on a coalesced schedule, plus an in-memory ring (5,000). Hook body capture is truncated to 2 KB. Source IP and facts are stored here only, and the section is gated to maintainers (FR-029).

## R12. Default token rotation and retention
- **Decision**: Two `AsyncPeriodicWork` classes (hourly rotation check; per-minute retention check using `Computer.getOfflineCause`/offline duration), following `hudson.model.AsyncPeriodicWork` usage in core.

## R13. Executors, names, remote root
- **Decision**: Executors 1..256 else refused (400). Name normalization via replacing characters outside the allowed node-name set with `-`; empty result gets a generated name; the built-in node name is reserved (409). Remote root defaults per the reported `os` (Windows detected case-insensitively by prefix).

## R14. Response shape
- **Decision**: `{name, secret, url, webSocket: true, workDir}`; `secret` is `JnlpAgentReceiver.DATABASE.getSecretOf(name)` (same as `SlaveComputer#getJnlpMac`); `url` is `Jenkins.getRootUrl()`; if the root URL is not configured the request fails with 503 `controller_url_not_configured`.
