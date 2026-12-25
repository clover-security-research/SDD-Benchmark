# Phase 0 Research: Agent Pools & Self-Enrollment

All Technical Context unknowns are resolved below. Decisions were made autonomously (no one was available to ask).

## R1 — Where and how to build it
- **Decision**: New package `jenkins.agents.pools` in `core`, using Stapler actions, Jelly, `ManagementLink`, `CLICommand`, `AsyncPeriodicWork`, `XmlFile`.
- **Rationale**: Mirrors `CloudSet`, `NodesLink`, `WebSocketAgents`, `DeleteNodeCommand`. The spec says pages appear under Manage Jenkins and in core CLI/Nodes page, which are core surfaces.
- **Alternatives**: A bundled plugin (rejected: repo is core; Nodes page/CLI integration points are in core); new Maven module (rejected: no isolation benefit).

## R2 — Enrollment endpoint without session/crumb
- **Decision**: `UnprotectedRootAction` with URL `agent-pools` and dynamic `getDynamic(pool)`; method `doEnroll` annotated `@POST`, plus a `CrumbExclusion` for paths `/agent-pools/*/enroll`. Authentication is only the `Authorization: Bearer` token; the request runs with `ACL.SYSTEM2` only inside the service after token validation.
- **Rationale**: Same pattern as `WebSocketAgents`/`CliCrumbExclusion`. The endpoint is under the configured root URL so reverse-proxy handling is existing behaviour.
- **Alternatives**: Reusing API tokens/user accounts (violates US1.6).

## R3 — Token format and storage
- **Decision**: 32 random bytes (`SecureRandom`) → `jpt_` + base32/hex string; stored as SHA-256 hash + first 6 chars + id; lookups by hash with `MessageDigest.isEqual`. The **default** token's value is additionally stored encrypted (`Secret`) because FR-013 requires redisplay to maintainers.
- **Rationale**: High-entropy tokens need no slow KDF; hashing satisfies FR-011 and SC-007. `Secret` uses the instance master key like other credentials.
- **Alternatives**: Plain storage (rejected); `ApiTokenProperty`-style salted per-user store (not user-scoped).

## R4 — Atomic limits under concurrency (FR-019, US10)
- **Decision**: In-memory `PoolState` per pool with `reservedAgents` and per-token `reservedUses`. A reservation is a short `synchronized` check-and-increment on the pool/token object (never held during hook or node creation), yielding a `Reservation` that is `commit()`ed (persist token use, write activity) or `release()`d in `finally`. Persisted counts are rebuilt at startup from nodes/tokens. Returning agents already counting toward the ceiling reserve no slot.
- **Rationale**: Claims capacity before the slow step without serializing enrollments; exact limits; failure releases.
- **Alternatives**: Global lock (rejected, slow hook); post-hoc check (overshoots).

## R5 — Creating and updating agents
- **Decision**: New agents are `DumbSlave` with `Node.Mode.EXCLUSIVE`, `JNLPLauncher` (WebSocket enabled), `RetentionStrategy.Always`, a `PoolMembership` `NodeProperty`, via `Jenkins.addNode`. Re-enrollment uses `Nodes.updateNode`/`replaceNode` preserving the node object's history (`Computer` stays). Name conflicts: check `Jenkins.getNode(name)`; membership absent ⇒ 409; membership of another pool ⇒ check `AgentPool.allowedMoveSources`. Add under a per-name lock (striped locks) so two enrollments for one name cannot both create.
- **Rationale**: Exclusive mode satisfies FR-003/US1.3 with no scheduler changes. Node property is persisted with the node and survives restarts.
- **Alternatives**: Custom `Node` subclass (breaks existing tooling/CLI `get-node`); in-memory map only (lost on restart).
- **Connection secret**: `SlaveComputer.getJnlpMac()`; transport reported as `WEBSOCKET`; remote root = pool value, else Windows default when OS reports Windows.

## R6 — Name/label/executor rules
- **Decision**: Pure classes `NameResolver` (requested → hostname → `<pool>-<8hex>`; replace chars outside `[A-Za-z0-9._-]` with `-`; apply `Jenkins.checkGoodName`; length cap) and `LabelResolver` (union of pool, machine, hook, OS, arch; tokenise on whitespace; drop invalid/control chars; remove reserved labels; sorted-stable de-dup; return ignored set for Activity). Executor upper bound 64.
- **Rationale**: Isolated, unit-testable; one choke point for reserved labels (FR-007/022).

## R7 — Throttling (FR-026)
- **Decision**: In-memory `FailureThrottle` keyed by source address (honouring the standard Stapler/servlet remote address; `X-Forwarded-For` is **not** trusted unless the instance already resolves it via the servlet container), 20 failures per 10 minutes then respond 429 with `Retry-After` (a 4xx per FR-025). Successful enrollments don't count. Bounded map with expiry.
- **Rationale**: Token entropy makes brute force infeasible anyway; throttle is defence in depth. Conservative defaults set here per the spec's Assumptions. Tunable by system properties `jenkins.agents.pools.throttle.*`.

## R8 — Admission hook and SSRF (FR-030–033)
- **Decision**: `AdmissionHookClient` uses `ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)` and follows ≤ 3 redirects manually; before every hop `HookDestinationPolicy` resolves the host (`InetAddress.getAllByName`) and rejects loopback, any-local, link-local (incl. 169.254.169.254 and `fd00:ec2::254`), site-local/ULA, CGNAT, multicast, and the controller's own host/root-URL host, unless the destination (`host[:port]` or CIDR) is in the administrator-managed allow-list. Where no proxy is used the connection is made to the validated address (pinned via a custom `InetAddress` resolver `HttpClient` selector is unavailable, so the check is repeated immediately before connect and the URL host is replaced by the IP with `Host`/SNI kept — implementation task decides between this and a custom `DnsResolver` wrapper). When a proxy is used, the proxy's resolution cannot be pinned; non-administrators' hooks to hostnames resolving to restricted ranges are still rejected at call time (documented residual risk).
  Save-time validation (maintainers) and Test hook use the same policy; administrators bypass save-time checks but call-time policy still honours the allow-list only for non-admin-configured hooks (admin-saved hook URLs are flagged `adminApproved`). Timeout 10 s; response body read capped at 64 KiB, captured text 2 KB; Test hook returns status + truncated body + allow-listed headers (`Content-Type`, `Content-Length`) only.
  Secret sent as `X-Jenkins-Pool-Secret`; stored as `Secret`, never exported.
- **Rationale**: Meets FR-031 per-hop and call-time requirements with only JDK + existing proxy helper.
- **Alternatives**: Blocking at save time only (DNS rebinding bypass); no redirects (spec allows bounded redirects).

## R9 — Slow hooks must not delay others (US7.5)
- **Decision**: Hook call runs on the request thread (Jetty pool), outside any lock, after reservation. Cap concurrent hook calls per pool with a `Semaphore` (default 64) and fail fast with 503 when exhausted. No shared single-thread executor.

## R10 — Default token rotation and retention
- **Decision**: One `AsyncPeriodicWork` (period 1 minute; `DefaultTokenRotation`) rotates default tokens at `expiry − 24h` and removes pool agents offline longer than retention unless `keep`. Previous default stays valid (it is just a token with `defaultToken=false` after rotation). Offline duration from `Computer.getOfflineCause`/`getIdleStartMilliseconds`-style tracking using last-online timestamp stored in `PoolMembership` updated by a `ComputerListener`.
- **Alternatives**: Custom `RetentionStrategy` (rejected: interacts with launcher/inbound behaviour).

## R11 — Activity log
- **Decision**: Per-pool bounded `ArrayDeque` of 5,000 `ActivityEntry`, persisted to `activity.xml` by a debounced async writer (≤ every 5 s and on shutdown); sensitive fields (source IP, hook body, facts) flagged and redacted at view time for non-maintainers.
- **Rationale**: Avoids rewriting a large file per enrollment at 300 concurrent.

## R12 — Permissions model
- **Decision**: `PoolAccess.canManage(pool)` = `Jenkins.ADMINISTER` or user/group in `pool.maintainers` (checked against `Jenkins.getAuthentication2()` username and authorities); `isAdmin` for ceiling, maintainers, reserved labels, move sources, pool create/delete. Pool-agent removal permitted if maintainer of the pool **or** holds `Computer.DELETE`. UI actions are `@POST` with `@RequirePOST`; no new global `Permission` is introduced.
- **Alternatives**: New `Permission` per pool (rejected: Permission infrastructure is global and not per-pool).

## R13 — Metrics (FR-036)
- **Decision**: Core has no metrics library; add `PoolMetrics` (atomic counters, simple latency histogram) exposed via the pool's deep JSON (`metrics` section, maintainers only) and a public Java accessor so the Metrics/Prometheus plugins can bind. No new dependency.
- **Alternatives**: Add Micrometer (rejected: new dependency; only `micrometer-observation` is excluded today).

## R14 — Bootstrap snippets and Remoting `-enroll`
- **Decision**: Four string templates rendered server-side (`BootstrapSnippets`) using `curl`+`jq`-free shell (`sed` extraction) where possible, PowerShell `Invoke-RestMethod`, then `java -jar agent.jar -url … -webSocket -name … -secret … -workDir …`. Not relying on Remoting `-enroll`. Copy button uses existing `copyButton` Jelly/JS component. Warn when root URL unset; enrollment response omits `controllerUrl` then.

## R15 — Feature flag and administrator settings
- **Decision**: `SystemProperties.getBoolean("jenkins.agents.pools.enabled", true)`; `PoolFeature.enabled()` consulted by every extension (`getIconFileName`/`getUrlName` returning null, `CLICommand` hidden/refusing, enrollment 404). Reserved labels, allowed hook destinations and per-pool move sources live in `pools.xml`, editable only by administrators from the Agent Pools page.

## R16 — Documentation/i18n/release hygiene
- **Decision**: English `Messages.properties` and Jelly `.properties` only (translations are handled by the translation tool); `@since TODO`; help `.html` files per field under `AgentPool/help-*.html`; a short Javadoc-level note, no separate docs tree change.

## R17 — URL namespace
- **Decision**: UI is served only under `/manage/agent-pools/` (`ManagementLink.getUrlName()` = `agent-pools`); the unauthenticated enrollment `UnprotectedRootAction` uses root URL name `agent-pools` and handles only `<pool>/enroll`. Implementation must verify there is no routing clash between the two (Stapler resolves root actions before `/manage` links); if there is, fall back to root action URL name `agent-pool-enroll` and update contracts/snippets in one place (`EnrollmentAction.URL_NAME`).

## R17 outcome (implementation)
`/manage/<urlName>` is served by `ManageJenkinsAction`, a `StaplerFallback` to the root, so `/manage/agent-pools/` resolves to the root action named `agent-pools`. Because that name is needed by the management UI (`AgentPoolSet`, like `CloudSet` for `/manage/cloud`), the enrollment `UnprotectedRootAction` uses the fallback name `agent-pool-enroll` (`EnrollmentAction.URL_NAME`). Contracts, quickstart and plan were updated accordingly; the UI is available at `/agent-pools/` and `/manage/agent-pools/`.
