# Research: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pool-enrollment` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question for the plan. Each entry is recorded as
Decision / Rationale / Alternatives considered. Nobody was available for clarification; all
choices below were made from the specification, the existing Jenkins core code and its conventions.

---

## R1. Where the feature lives (core vs plugin, package layout)

- **Decision**: Implement in Jenkins core (`core` module), new package `jenkins.agents.pools`, next
  to the existing `jenkins.agents` package (`WebSocketAgents`, `CloudSet`, `CloudsLink`). Views go in
  `core/src/main/resources/jenkins/agents/pools/<Class>/*.jelly` with `Messages.properties`; page
  JavaScript goes in `src/main/js/pages/agent-pools/` (bundled by the existing `webpack.config.js`).
  Every new class is `@Restricted(NoExternalUse.class)` except a deliberately small `@Restricted(Beta.class)`
  surface (`AgentPool`, `AgentPoolMembership`, `AgentPoolStatistics`) so plugins (Metrics, OpenTelemetry) can read state.
- **Rationale**: The spec states "no new plugin dependencies" and the PRD target is core (replacing Swarm
  and admin-token scripts). The `jenkins.agents` package already owns inbound WebSocket agents and the
  cloud management page, which is the closest analog to a pool list.
- **Alternatives considered**: A detached plugin (rejected: spec places the feature in core and needs
  `JnlpAgentReceiver`/`Nodes` internals); putting classes in `hudson.slaves` (rejected: new core code
  goes in `jenkins.*`).

## R2. Connection secret and the "residual name risk"

- **Finding**: `SlaveComputer.getJnlpMac()` and `JnlpAgentReceiver.SLAVE_SECRET.mac(name)` derive the
  inbound secret only from the node name using one global `HMACConfidentialKey`. It cannot be rotated
  per node without breaking every existing inbound agent.
- **Decision**:
  1. Do not change the remoting secret scheme (spec: no remoting protocol changes). Return
     `JnlpAgentReceiver.SLAVE_SECRET.mac(name)` as `secret`.
  2. Strictly apply the name-protection rules (FR-024/025/026) before any secret is computed.
  3. Keep a global, persisted **issued-name registry** (`IssuedAgentNames`, SHA-256 of node name +
     first-issued time + pool) of every name that enrollment ever returned a secret for.
  4. A `NodeListener.onCreated` hook (and the same check in `Nodes.addNode` path via listener) raises an
     `AdministrativeMonitor` ("A node was created with a name previously issued by agent pool enrollment; anyone
     who held that agent's secret can connect it") when a node that is **not** a pool agent is created
     with a name in the registry. The node creation form shows a validation warning
     (`doCheckName` on `DumbSlave` descriptor is not changed; the warning is surfaced by the monitor
     and by the `ComputerSet` new-node `FormValidation` via a `NodeListener`-independent helper).
  5. Entries expire from the registry after 1 year (kept small; one line per name).
- **Rationale**: Meets the spec's request to "address" the residual risk without changing remoting.
- **Alternatives considered**: Per-node random secret stored on the node (requires changes to
  `JnlpAgentDatabase`/`JnlpAgentReceiver` and every launcher; out of scope); refusing to create nodes
  with issued names (too disruptive to admins who intend to reuse names).

## R3. Agent node type and connection

- **Decision**: Pool agents are `hudson.slaves.DumbSlave` instances with:
  - `JNLPLauncher` with `setWebSocket(true)` and `RemotingWorkDirSettings` default enabled;
  - `Node.Mode.EXCLUSIVE` (FR-007);
  - `RetentionStrategy.Always` (cleanup is done by a pool-level periodic task, see R9);
  - an `AgentPoolMembership extends NodeProperty<Node>` that marks membership.
  Response `url` is `JenkinsLocationConfiguration.get().getUrl()` (FR-032); if no root URL is configured,
  enrollment returns 503 `root_url_not_configured` and an administrative monitor already exists for that.
  `workDir` is the node's remote root directory.
- **Rationale**: Pool agents stay "ordinary agents" (FR-041) visible on `/computer/` and usable by
  Freestyle and Pipeline; existing Computer permissions apply unchanged.
- **Alternatives considered**: A new `Slave` subclass `PoolAgent` (rejected: plugins and admins treat
  `DumbSlave` specially, and a disabled feature must leave "ordinary nodes" behind, FR-047 edge case);
  `RetentionStrategy` subclass for cleanup (rejected: an admin edit of the node would silently drop it).

## R4. Atomic ceiling / token-use reservation without a pool-wide lock across the hook call

- **Decision**: Each `AgentPool` has a small `EnrollmentGate` object. Reservation and release are short
  `synchronized` sections on that gate (microseconds); the hook call, node save and activity write run
  outside it. The gate tracks:
  - `inFlightNew` — number of reserved new-agent slots; ceiling check is
    `memberCount() + inFlightNew < ceiling` where `memberCount()` counts nodes with this pool's membership;
  - per-token `usesReserved` on the `EnrollmentToken` (`usesCommitted + usesReserved < maxUses`);
  - a `ConcurrentHashMap<String,Reservation>` of **names in flight** (global, across pools) so that two
    concurrent enrollments for the same name cannot both proceed: the loser gets 409 `name_in_use`.
  The candidate name is computed (pure function of the request, R7) **before** reservation so the gate can
  decide "new agent vs returning/moving agent". After the hook, the name rules are re-checked against
  current `Nodes` state while the name is still held; creation uses `Nodes.addNodeIfAbsent`, and moves/updates
  use `Nodes.replaceNode`/`updateNode`. On any failure after reservation, `Reservation.close()` (try-with-resources)
  releases slot, token use and name.
- **Rationale**: Exact limits under 300 concurrent requests (FR-022, SC-002) while a 10 s hook call for one machine
  never blocks the others (SC-004).
- **Alternatives considered**: Pool-wide lock across the whole enrollment (violates NFR-1 / SC-004);
  optimistic create-then-delete when over ceiling (observable over-ceiling nodes, races with retention).

## R5. Token format, storage and comparison

- **Decision**:
  - Value: `jpe_` prefix + Base64URL (no padding) of 32 bytes from `SecureRandom` (256 bits) + 6-char CRC32-based
    checksum, e.g. `jpe_<43 chars><6 chars>`. The `jpe_` prefix ("Jenkins Pool Enrollment") is distinctive enough for
    GitHub secret scanning custom patterns. "First 6 characters" shown in the UI are the 6 characters after the prefix.
  - Storage: SHA-256 of the full value (as `ApiTokenStore` does) in `tokens.xml`; lookup by hash in a map,
    final comparison with `MessageDigest.isEqual` (constant-time) — same pattern as `ApiTokenStore.HashedToken.match`.
  - Default token: additionally stored as `hudson.util.Secret` (encrypted with the instance key) so it can be rendered
    in Bootstrap for maintainers (FR-013/FR-015).
  - Bearer extraction: `Authorization: Bearer <token>`; anything else → 401.
- **Rationale**: Reuses proven core patterns; hash-only storage makes leaked `JENKINS_HOME` backups unusable except for
  the current default token, which the spec explicitly allows.
- **Alternatives considered**: PBKDF2/bcrypt (unnecessary for 256-bit random secrets and too slow for 300 req/s bursts);
  storing tokens via `Secret` everywhere (violates "not recoverable").

## R6. Enrollment endpoint routing, authentication and CSRF

- **Decision**:
  - New `UnprotectedRootAction` `AgentPoolEnrollmentAction` with URL name `agent-pool-enroll`; route
    `POST /agent-pool-enroll/{pool}`. Being unprotected, it does not require Overall/Read (machines have no Jenkins user).
  - A `CrumbExclusion` (`AgentPoolEnrollmentCrumbExclusion`) exempts exactly that path prefix (FR-046).
  - The handler never calls `Jenkins.getAuthentication2()` for authorization decisions; it does all node
    mutations inside `ACL.as2(ACL.SYSTEM2)` **after** token validation, so a session cookie or Basic header sent
    with the request has no effect (FR-020). Activity entries record the token (note + creator), not the HTTP user.
  - Methods other than POST → 405. Feature disabled → the action's `getUrlName()` returns `null` and the crumb
    exclusion is inactive, so Jenkins answers 404 (FR-047).
  - Body read with a hard 64 KiB cap (`BoundedInputStream`), parsed with `net.sf.json` (already used by core).
- **Rationale**: Same pattern as `WebSocketAgents` (also an `UnprotectedRootAction`) and `CliCrumbExclusion`.
- **Alternatives considered**: `/agent-pools/{pool}/enroll` under the protected pool pages (rejected: Jenkins checks
  Overall/Read on protected root actions, which anonymous machines lack); API-token authentication (rejected by spec).

## R7. Name resolution and normalization

- **Decision**: Candidate = `name` ?: `hostname` ?: `<pool>-<8 hex>`. Normalize: trim; replace every character that
  `Jenkins.checkGoodName` rejects (and whitespace) with `-`; collapse repeats; strip leading/trailing `-` and `.`;
  truncate to 64. If empty, `.`/`..`, equal (case-insensitive) to `built-in`, `master`, `(built-in)` or any reserved
  Stapler segment (`api`, `new`, `createItem`), fall back to the next source and finally to `<pool>-<8 hex>`.
  Comparison with existing nodes uses `Jenkins.get().getNode(name)` (case semantics identical to `Nodes`).
  **Spec tension resolved**: US5 scenario 3 says a request for the built-in node's name gets 409 `name_conflict`,
  while the edge case says a reserved result falls back to the hostname. Decision: an explicit `name` that is reserved
  after normalization is refused with 409 `name_conflict` (an explicit claim on a protected node is refused, not quietly
  renamed). A reserved or empty name that comes from `hostname`, or an explicit `name` that normalizes to empty, falls
  back to the next source as the edge case describes.
- **Rationale**: Matches FR-023, US5 scenario 3 and edge case "requested name empty/too long/invalid".

## R8. Labels

- **Decision**: Pure function `LabelComputer.compute(pool, reported, hookLabels, os, arch)` returning
  `(applied, dropped)`:
  - Pool labels always applied (they were validated on save).
  - Reported/hook labels: each must be a single valid label atom (`Label.parseExpression` yields a `LabelAtom`
    with no operators, ≤64 chars) **and** match at least one permitted pattern.
  - Permitted patterns are glob-style (`*` and `?` only, matched against the whole label, case-sensitive),
    compiled once per save to `java.util.regex.Pattern` with `Pattern.quote` on literal parts.
  - `os`/`arch` lower-cased and applied only from the fixed set
    `{linux, windows, macos, freebsd}` / `{amd64, arm64, aarch64, x86, ppc64le, s390x}`; aliases (`darwin`→`macos`,
    `x86_64`→`amd64`) are mapped first. Os/arch labels are not subject to permitted patterns.
  - Result replaces the node's label string; the machine/hook contribution is stored in the membership.
  - New pools default their permitted patterns to the exact initial labels (spec assumption).
- **Rationale**: FR-006, FR-027, US4 acceptance scenarios.
- **Alternatives considered**: Regex patterns (harder for admins, ReDoS risk).

## R9. Retention (offline cleanup)

- **Decision**: `AgentPoolRetentionWork extends PeriodicWork`, recurrence 30 s (min of all retentions is 1 minute).
  For each pool member that is offline and not `keep`, compute `offlineSince`:
  - kept in memory per computer by `AgentPoolComputerListener` (`ComputerListener.onOffline` / `onOnline`);
  - for nodes never connected since startup, the later of controller start time and `enrolledAt`.
  Remove if `now - offlineSince > retention`. Removal runs as SYSTEM, re-checks membership + offline state under the
  name-in-flight map (R4) so an in-flight re-enrollment of the same name is never deleted (edge case "retention timer
  and re-enrollment at the same moment"). Activity records "retention".
- **Rationale**: Independent of node configuration; avoids `RetentionStrategy` being overwritten by admins.

## R10. Admission hook HTTP client and SSRF guard

- **Decision**:
  - Client: `ProxyConfiguration.newHttpClientBuilder()` (core's JDK `HttpClient` factory, honours the Jenkins proxy),
    `followRedirects(NEVER)`, connect + request timeout so the **total** call including redirects is ≤ 10 s.
  - Executor: a dedicated bounded thread pool (`jenkins.util.ErrorLoggingExecutorService` around a cached pool capped at
    64 threads, `NamingThreadFactory("AgentPoolHook")`), so slow hooks cannot starve Jetty threads; the request thread
    waits on the future with the 10 s deadline. If the pool queue is full → treated as unreachable.
  - `HookUrlGuard.check(URI)`: scheme `http|https`; no userinfo; host (case-insensitive, IDN-normalized) must match an
    entry of the global **permitted hook hosts** list (exact host or `*.suffix`, optional `:port`); resolve all
    addresses with `InetAddress.getAllByName` and refuse if any is loopback, link-local (incl. `169.254.169.254`,
    `fe80::/10`), any-local/unspecified, multicast, or IPv4-mapped forms of those. Run on save, on *Test hook*, and before
    every hop. Redirects (301/302/303/307/308) followed manually up to 5 hops, each re-checked; a failing hop = unreachable.
  - Secret header `X-Jenkins-Pool-Secret` only when the hop URL is `https`.
  - Response: read at most 64 KiB; parse `{allow, reason, labels}`; keep first 2 KiB for diagnostics.
  - Residual risk: JDK `HttpClient` resolves DNS again when connecting (DNS rebinding TOCTOU). Accepted and documented:
    an attacker would need control of DNS for an administrator-permitted host. Documented in the admin help text.
- **Alternatives considered**: Apache HttpClient with a custom `DnsResolver` to pin addresses (not a core dependency);
  connecting by IP with a `Host` header (breaks TLS hostname verification).

## R11. Throttling of failed token attempts

- **Decision**: `EnrollmentThrottle`: in-memory `ConcurrentHashMap<String source, Window>` counting **failed token
  validations only** (401). Defaults: 20 failures per source per 5 minutes → 429 for the remainder of the window;
  tunable by system properties `jenkins.agents.pools.EnrollmentThrottle.maxFailures` / `.windowSeconds`. Successful
  enrollments never consult or increment the counter beyond the check (FR-031). Source = `request.getRemoteAddr()`
  (Jenkins does not trust `X-Forwarded-For` by default; documented). Stale entries purged by the retention work.
  Throttled attempts logged at `INFO` once per window per source and counted in statistics.
- **Rationale**: Protects against brute force of 256-bit tokens (mostly against token-note/pool probing) without
  hurting scale-outs behind one NAT.

## R12. Permission model (maintainers)

- **Decision**:
  - "Administrator" = `Jenkins.ADMINISTER`. Reader = `Jenkins.READ`.
  - `AgentPool implements AccessControlled` but maintainership is **not** a registered `Permission`
    (to avoid matrix-auth showing a globally grantable permission that would bypass per-pool scoping). Instead
    `AgentPool.isMaintainer(Authentication)` / `checkMaintainOrAdmin()` / `checkAdmin()` helpers, used by every
    web method, CLI command and export getter.
  - Maintainers stored as two lists: user IDs and group names. Matching uses the security realm's
    `getUserIdStrategy()` / `getGroupIdStrategy()` against `Authentication.getName()` and `getAuthorities()`,
    evaluated on every request (immediate effect when a maintainer is removed).
  - Server-side "admin-only field" enforcement: `doConfigSubmit` binds the full form into a `PoolSettings` DTO and, for
    non-admins, **rejects** (400 with message, nothing saved) any admin-only field whose submitted value differs from the
    stored one, rather than silently ignoring it (US2 scenario 2: "refused and nothing is saved").
  - Removing agents: maintainers act as SYSTEM after verifying membership in **their** pool (so they need no
    Computer/Delete permission) — FR-039/FR-041; any non-member node → refusal.
- **Alternatives considered**: Registered `Permission` with a custom `ACL` (exposed in matrix UI, confusing scoping);
  folder-based ownership (out of scope).

## R13. Persistence layout

- **Decision**: `$JENKINS_HOME/agent-pools/` (new directory):
  - `agent-pools.xml` — `AgentPoolsConfiguration` (`GlobalConfiguration`): permitted hook hosts.
  - `<pool>/config.xml` — `AgentPool` settings (XStream, `XmlFile`), hook secret as `Secret`.
  - `<pool>/tokens.xml` — `EnrollmentTokenStore` (hashes, metadata, encrypted current default token).
  - `<pool>/activity.xml` — last 5,000 `ActivityEntry` (ring buffer), saved asynchronously and debounced (≤1 save / 2 s)
    via `jenkins.util.Timer` so a 300-request burst does not cause 300 rewrites; flushed on shutdown (`@Terminator`).
  - `issued-agent-names.xml` — R2 registry.
  - Membership lives on the node's own `config.xml` as a `NodeProperty`.
  Loaded with `@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)` (after nodes are loaded). Saves go through
  `BulkChange`/`SaveableListener` like other core configuration. Deleting a pool keeps `activity.xml` in
  `agent-pools/.deleted/<pool>-<timestamp>/` until an administrator deletes it (edge case "pool deleted").
- **Rationale**: Mirrors how `Nodes` and `GlobalConfiguration` persist; no database in Jenkins.

## R14. Activity visibility and markup safety

- **Decision**: Activity rendered with Jelly `${...}` (escaped by default because core Jelly views use
  `<?jelly escape-by-default='true'?>`); never use `<j:out>`. Hook body excerpts stored in a separate field returned
  only when `canMaintain()`. Exported API uses getters that return `null` for non-maintainers. Token values/secrets are
  never placed in `ActivityEntry` (type has no field for them).

## R15. Metrics (FR-043) and 24 h utilization (FR-008)

- **Finding**: Core has no Dropwizard dependency; the Metrics and OpenTelemetry plugins read core state through
  public APIs. Core already has `MultiStageTimeSeries` / `LoadStatistics` (sec10/min/hour series, used for load graphs).
- **Decision**:
  - `AgentPoolStatistics` (`@Restricted(Beta.class)`, one per pool) with monotonically increasing counters
    (`enrollments`, `refusals` by `RefusalReason`), `MultiStageTimeSeries` for enrollments/min and hook latency, a
    latency histogram (fixed buckets) and `timeToFirstBuild` samples (from `RunListener.onStarted` on a member whose
    membership has `firstBuildRecorded == false`).
  - `AgentPoolLoadStatistics extends LoadStatistics` per pool computing busy/total executors of member computers,
    updated by `AgentPoolLoadStatisticsUpdater extends PeriodicWork` on `LoadStatistics.CLOCK`; the `hour` series gives
    24 h utilization for Overview.
  - Exposed in the pool's `api/json` (`statistics` object, readers allowed) so the Metrics/OpenTelemetry plugins and
    dashboards can consume them; plugin-side gauges are a follow-up outside core.
- **Alternatives considered**: Adding Dropwizard to core (new dependency, rejected by spec).

## R16. UI structure

- **Decision**:
  - Root action `AgentPoolSet` at `/agent-pools/` (`RootAction`, sidepanel link for Overall/Read, FR-001), plus
    `AgentPoolsLink extends ManagementLink` (category `CLOUDS`/agents section, `getRequiredPermission() = Jenkins.READ`
    so readers also see it) pointing to the same URL, and a link on `ComputerSet` (`computer/index.jelly` sidepanel via
    a `TransientActionFactory<ComputerSet>`-style `Action`).
  - Pool page `/agent-pools/{pool}/` with tabs rendered by `l:tabBar`/`l:tab` (existing layout tags):
    `index.jelly` (Overview), `agents.jelly`, `tokens.jelly`, `bootstrap.jelly`, `activity.jelly`, `configure.jelly`
    (Settings). Tabs for Tokens/Settings are omitted for non-maintainers **and** their Stapler views check permission.
  - Copy buttons use `l:copyButton`. Snippets are Jelly-rendered templates (`bootstrap/cloud-init.jelly`, etc.) with the
    token substituted server-side only for maintainers; others get `<ENROLLMENT_TOKEN>` placeholder.
  - Token "show once": `doCreateToken` (POST) renders `tokenCreated.jelly` directly in the response (no redirect, no
    storage of plaintext in the session).
  - Small JS (`src/main/js/pages/agent-pools/index.js`) for confirm dialogs and *Test hook* result rendering via
    `fetch` with crumb (existing `crumb` helper in `src/main/js/util`).
- **Alternatives considered**: A new SPA (not the core convention).

## R17. CLI

- **Decision**: `CLICommand` subclasses `ListAgentPoolsCommand`, `CreateEnrollmentTokenCommand`,
  `RevokeEnrollmentTokenCommand`, `RemovePoolAgentCommand` (args4j), `@Extension`, each delegating to the same
  `AgentPool` service methods as the UI so permission checks are shared. Commands return exit code 3 (`IllegalArgumentException`)
  for bad arguments and 6 (`AccessDeniedException`) for refusals, per `CLICommand` conventions. When the feature is disabled
  the extensions are filtered out by an `ExtensionFilter`, so `help` does not list them.
- `--ttl` accepts exactly `1h`, `24h`, `7d`; anything else (including `0`) → error mentioning the 7-day maximum.

## R18. Feature flag

- **Decision**: `AgentPools.isEnabled()` = `SystemProperties.getBoolean("jenkins.agentpools.enabled", true)`, read once at
  startup (restart to change). When false: root actions return `null` URL names, the management link and computer-set link
  are hidden, the crumb exclusion is inert, CLI commands are filtered, periodic works do nothing, and the `NodeProperty`
  remains loadable so existing pool agents stay ordinary nodes.

## R19. Rotation of the default token

- **Decision**: `DefaultTokenRotationWork extends AsyncPeriodicWork` every hour: for each pool whose current default token
  expires within 24 h (or is revoked/missing) create a new default token (7 days, unlimited up to ceiling), keep the old
  one valid until its own expiry, record Activity as "rotation". Revoking the default token via UI/CLI triggers an
  immediate rotation in the same call (FR-015).

## R20. Testing approach

- **Decision**:
  - Unit tests (JUnit 5, `core/src/test/java/jenkins/agents/pools/`): name normalization, label computation, glob
    patterns, token generation/hash/match, TTL parsing, `HookUrlGuard` (loopback/link-local/IPv6/mapped forms),
    `EnrollmentGate` concurrency (300 threads, ceiling/uses never exceeded, release on failure), throttle.
  - Functional tests (`test/src/test/java/jenkins/agents/pools/`, `JenkinsRule` / `RealJenkinsRule` where restart matters):
    end-to-end enrollment with `JenkinsRule.createWebClient()` + a real inbound agent via `InboundAgentRule`;
    Freestyle builds on the enrolled agent (the `test` module does not ship `workflow-job`/`workflow-cps`, and adding
    Pipeline plugins to core's test classpath is avoided; Pipeline coverage goes to an Acceptance Test Harness test and
    to the manual quickstart, as CONTRIBUTING.md recommends for larger UI/integration changes); permission
    matrix tests with `MockAuthorizationStrategy` for UI, crafted POSTs, CLI (`CLICommandInvoker`) and `api/json?depth=1`;
    hook tests with an embedded HTTP server (`com.sun.net.httpserver.HttpServer`) on a host added to the allowlist;
    retention with a 1-minute setting and a controllable clock; feature-flag test with `RealJenkinsRule` `javaOptions`.
  - Frontend: `vitest` for any non-trivial JS (copy/test-hook rendering); `yarn lint`.
  - Formatting: `mvn spotless:apply`; new public API annotated `@since TODO`.
