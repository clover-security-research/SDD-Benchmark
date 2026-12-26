# Phase 0 Research: Agent Pools & Self-Enrollment

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every open point was decided here. Items marked **⚠ Review** change or add to what the spec says, or rest on something that could not be verified from this repository, and should be confirmed by the engineering lead before or during implementation.

All "existing code" statements below were checked against this checkout (`core/`, `war/`, `test/`, `src/main/js`).

---

## R1. Where the feature lives

- **Decision**: Implement in Jenkins core, new package `jenkins.agents.pools` (Java in `core/src/main/java`, Jelly views and `Messages.properties` in `core/src/main/resources/jenkins/agents/pools`), with small edits to three existing classes (R6). Tests go in `core/src/test/java` (pure unit tests) and `test/src/test/java/jenkins/agents/pools` (tests needing a running Jenkins).
- **Rationale**: The request is to build it in this repository. `jenkins.agents` already holds the comparable `CloudSet`/`CloudsLink`/`WebSocketAgents` classes; new core code goes under `jenkins.*`, not `hudson.*`.
- **Alternatives considered**: A plugin (not this repository; also cannot change how the agent connection secret is derived, R6). `hudson.slaves` (legacy namespace).

## R2. Routing: one URL prefix that is both public (enroll) and read-protected (pages)

- **Finding**: `Jenkins.isSubjectToMandatoryReadPermissionCheck` exempts the *whole* `/<urlName>/…` prefix of any `UnprotectedRootAction`. The spec fixes the enrollment address at `POST /agent-pools/<pool>/enroll` and the pages live under the same prefix, so the root action must be unprotected and must then protect everything else itself.
- **Decision**: `AgentPoolsAction` (`@Extension`, `UnprotectedRootAction`, `StaplerProxy`, URL name `agent-pools`). Its `getTarget()` is the single gate and fails closed:
  - if the request method is `POST` and the remaining path matches exactly `/<segment>/enroll` → return an `EnrollmentRouter`, an object whose only route is `getDynamic(pool)` → `EnrollmentEndpoint` with a single `doEnroll` method. No page, `api`, or other pool object is reachable from it;
  - otherwise → `Jenkins.get().checkPermission(Jenkins.READ)` and return the action itself (pages, remote API).
  Every pool-level view and method additionally performs its own check (R4), so the gate is not the only control.
- **CSRF**: a `CrumbExclusion` that matches `pathInfo` against the exact pattern `^/agent-pools/[^/;]+/enroll$` and nothing else (FR-017 "that exemption MUST apply to this endpoint only"). All other state-changing methods use `@POST`/`@RequirePOST` and keep the crumb.
- **Rationale**: Same shape as `CLIAction` (`UnprotectedRootAction` + `StaplerProxy`) and `CliCrumbExclusion`. Separating the unauthenticated object graph from the authenticated one means a missed permission check on a page cannot be reached without `Jenkins.READ`.
- **Alternatives considered**: Two root actions (Stapler resolves one action per URL name). Adding the path to `ALWAYS_READABLE_PATHS` (same whole-prefix effect, less explicit). Moving enrollment to another URL (breaks the address the spec keeps for boot scripts).
- **Note**: `Authorization: Bearer` is not consumed by core (`BasicHeaderProcessor` only handles `Basic`). A security-realm plugin that claims Bearer headers could interfere; this is documented rather than worked around.

## R3. Feature switch (FR-055)

- **Decision**: `SystemProperties.getBoolean("jenkins.agents.pools.AgentPools.disabled")`, read once at start-up. When set: `AgentPoolsAction.getUrlName()` returns `null` (same technique as `WebSocketAgents`), the management link and side-panel/Nodes links are not rendered, and a `jenkins.ExtensionFilter` removes the feature's `CLICommand`s, `CrumbExclusion` and periodic work. The membership store (R5) and connection-secret lookup (R6) stay loaded so agents enrolled earlier keep working as ordinary agents and are not auto-removed.
- **Alternatives considered**: A runtime toggle in the UI (spec says "at start-up"). Not registering extensions at all (not possible with `@Extension` without a filter).

## R4. Permissions and the maintainer role

- **Decision**: No new global `Permission`. `AgentPool` exposes three explicit checks used by every view, `do*` method, exported getter and CLI command:
  - `checkRead()` — `Jenkins.READ`;
  - `checkMaintain()` — `Jenkins.ADMINISTER`, or `Jenkins.READ` **and** the caller matches a maintainer entry of *this* pool;
  - `checkAdminister()` — `Jenkins.ADMINISTER`.
  A maintainer entry is typed (`USER` or `GROUP`) plus a name. `USER` matches the authentication's principal using the security realm's `IdStrategy`; `GROUP` matches one of `Authentication.getAuthorities()` using the group `IdStrategy`. `anonymous` cannot be named; naming `authenticated` is allowed but shows a warning. `Jenkins.MANAGE` and `Jenkins.SYSTEM_READ` confer nothing beyond `Jenkins.READ` here.
- **Field-level enforcement (FR-003)**: the settings form is bound into two objects, `MaintainerSettings` and `AdminSettings`. A submission from a non-administrator binds only `MaintainerSettings`; admin-only keys present in the request are ignored *and* the request is refused with 403 if they differ from current values, so a hand-crafted request cannot change ceiling, maintainers, name or grants.
- **Maintainer actions on agents (FR-044)** go through pool URLs (`/agent-pools/<pool>/agents/<name>/…`) and are authorised by `checkMaintain()` + "is a member of this pool" (R5). The existing `Computer.*` permissions are untouched and continue to apply on the node's own pages.
- **Rationale**: Maintainership is per pool and named by an administrator; authorization strategies cannot express that with a global permission. Explicit checks keep one rule for pages, CLI and remote API (FR-047).
- **Alternatives considered**: A per-pool `ACL` with new `Permission` objects (would appear as grantable rows in matrix-style strategies and could be granted instance-wide, defeating per-pool ownership).

## R5. Pool membership is recorded by the pool, not on the node (FR-026)

- **Finding**: Anything stored on a node (`NodeProperty`, a `Slave` subclass field) can be written by anyone with `Computer.CONFIGURE`/`Computer.CREATE` through the node's config page, `POST config.xml`, `create-node`/`update-node`.
- **Decision**: Enrolled agents are plain `hudson.slaves.DumbSlave` with `JNLPLauncher` (WebSocket on), `RetentionStrategy.Always`, `Node.Mode.EXCLUSIVE` (US2-3: unlabelled jobs do not land on them). Membership lives only in the pool's own state file as `PoolMember` records keyed by node name (see [data-model.md](./data-model.md)). A `NodeListener` keeps it consistent:
  - `onDeleted` → membership removed, Activity entry;
  - `onUpdated` with a changed name → membership follows the new name (the agent still counts against the ceiling); a rename onto a name that fails the name rules (R9) is not prevented here (existing node behaviour) but the next enrollment recomputes;
  - `onUpdated` for a member → protected labels the pool has not been granted are stripped again (FR-029 "from any source"), guarded against re-entrancy.
- **Rationale**: Only enrollment, removal and pool deletion can then change membership, by construction.
- **Alternatives considered**: `NodeProperty` with a hidden descriptor (still writable through `config.xml`). A dedicated `Slave` subclass (same problem, and agents would not be "ordinary").

## R6. Connection secret for pool agents — ⚠ Review (deviates from a spec assumption)

- **Finding**: Today the secret of every inbound agent is `JnlpAgentReceiver.SLAVE_SECRET.mac(name)` — a pure function of the name (`SlaveComputer.getJnlpMac`, `JnlpAgentReceiver.JnlpAgentDatabase.getSecretOf`, `EncryptedSlaveAgentJnlpFile`). The spec's assumption keeps this for pool agents and leaves "whether pool agents need stronger separation" to planning.
- **Why it is not enough**: because the enrolling machine chooses the name, anyone who has ever enrolled a name holds that name's secret forever:
  1. A holder of a token for pool A enrolls `mac-sign-02` (not yet existing), lets it be removed by retention, and later an administrator creates a manual agent `mac-sign-02` — the token holder can connect as it.
  2. A holder of a staging-pool token enrolls the predictable names of production-pool machines first; when the real machines enroll, FR-025 moves the (offline) agent to production and the staging token holder still has a working secret for a production agent.
  Both cross the "token holder → pool" boundary in the spec's Overview.
- **Decision**: Pool agents get a per-enrollment secret. Each `PoolMember` holds a random 128-bit `secretNonce`. The agent's secret is `HMAC(key, "pool-agent\0" + name + "\0" + nonce)` using a new `HMACConfidentialKey` owned by the feature. The nonce is generated when the member is created and regenerated when the agent moves between pools; it is **kept** when a machine returns to the same pool (FR-023 "return its connection details"; a returning enrollment must not break the saved details of a still-running machine).
  Core seam (three small edits, no protocol change — the agent still presents an opaque secret string):
  - `SlaveComputer.getJnlpMac()` → asks `PoolAgentSecrets.secretFor(name)` first, falls back to the existing HMAC;
  - `JnlpAgentReceiver.JnlpAgentDatabase.getSecretOf(name)` → same lookup, so the TCP and WebSocket paths agree;
  - `EncryptedSlaveAgentJnlpFile` → uses the same lookup for the by-name branch.
  The lookup stays active when the feature is switched off (R3).
- **Consequences**: A name's secret can no longer be learned by enrolling that name earlier, in another pool, or before a manual agent of that name exists. Within one pool, token holders remain mutually trusting (any of them can re-enroll a pool-mate's name) — that is inside the boundary the spec draws. The node's own page shows the same per-enrollment secret, so FR-032 "the agent's usual connection secret" holds in the sense that there is one secret per agent, shown and checked consistently.
- **Alternatives considered**: Keep name-derived secret (attacks above). Rotate on every enrollment (lets one token holder invalidate the saved details of running pool-mates, and breaks single-use tokens across restarts). Prefix pool agents' names with the pool name (breaks FR-022 naming and FR-025 moves).

## R7. Token format, storage and lookup

- **Decision**:
  - Value: 32 bytes from `SecureRandom`, base64url without padding (43 characters). Display prefix = first 6 characters (FR-009).
  - Stored: SHA-256 of the value (hex) as the lookup key — sufficient for a 256-bit random value — plus metadata. The value itself is not stored, except for the **current and previous default tokens**, which additionally keep the value as `hudson.util.Secret` so the Bootstrap tab can show it to maintainers (FR-009/FR-011, spec D2).
  - Lookup: an instance-wide in-memory `ConcurrentHashMap<hash, (pool, tokenId)>`. Authentication of a request is: hash the presented value → look up → compare the entry's pool with the URL's pool → check revoked/expired. A miss at any of those points yields the same `401` body (FR-019); an unknown pool name takes the same code path as a wrong token. "Uses exhausted" is the only state reported differently (`409`), and only for a token that is otherwise valid for that pool, as the spec requires.
  - TTL is an enum `{1h, 24h, 7d}` in the model; there is no code path that constructs a token without expiry (FR-008). CLI `--ttl 0` fails argument validation with the message from US10-3.
  - Token values never reach logs or Activity: the request DTO has no token field, `toString()` of token objects prints the prefix only, and the `Authorization` header is read in exactly one place.
- **Alternatives considered**: `HMACConfidentialKey` digest instead of SHA-256 (no gain for high-entropy values; complicates migration of `secrets/`). Storing all values encrypted (contradicts FR-009).

## R8. Hard limits without a lock around enrollment (FR-020/FR-021, spec D6)

- **Decision**: Reserve-then-commit.
  1. **Reserve** — under the pool's `ReentrantLock`, memory only, no I/O: classify the resolved name (new / returning member of this pool / member of another pool / non-pool node), then atomically check and take (a) one pending use on the token (`used + pending < maxUses`, else `409 token_exhausted`), (b) one pending slot in the pool unless the request is a returning member (`members + pendingSlots < ceiling`, else `409 pool_full`), (c) the name in an instance-wide in-flight-name set (case-insensitive key); a second concurrent request for the same name gets `409 name_conflict` immediately.
  2. **Hook** — outside every lock (R10).
  3. **Commit** — under the pool lock again: re-check that the pool still exists and is not being deleted and that the name's classification has not changed (otherwise release and `409`/`401`), create or update the node (inside `ACL.as2(ACL.SYSTEM2)`), write the member record, convert pending → used.
  The token's remaining uses are also checked without reserving at the very start (so an exhausted token is reported as `409 token_exhausted` before body validation, matching the order in FR-018); the reservation here is what makes the limit hard.
  4. **Release** on any failure or exception (`finally`): pending use, pending slot and name reservation are returned, so a refused enrollment leaves counts unchanged (edge case "refused at any step").
- **Consequence for US2-8** (ceiling 40, 39 present, 20 at once): one request reserves the last slot; the other 19 are refused with `409 pool_full` straight away. If the winner later fails at the hook, the slot is free again for a retry.
- **Cross-pool move** takes both pool locks in a fixed order (by pool name) at commit; the source agent must not be connected (`Computer.isOffline()` and no channel) at that moment (FR-025).
- **Persistence** (R12): the pool's state is saved after commit and before the response is sent, through a coalescing writer, so a returned secret always refers to durable state.
- **Rationale**: Critical sections are a few map operations; nothing waits on a hook or on another pool. `Nodes.addNode` takes the `Queue` lock and writes `nodes/<name>/config.xml`; that is existing behaviour for every node creation and is short.
- **Alternatives considered**: Lock held across the hook (violates FR-021). Optimistic check then count afterwards, as the PRD reads literally (exceeds limits under load). `AtomicInteger` CAS only (cannot make token use, slot and name atomic together).

## R9. Agent names (FR-022, FR-024, FR-030) — ⚠ Review (one added rule)

- **Decision**: `name` → else `hostname` → else `<pool>-<8 hex>`. Characters outside `[A-Za-z0-9._-]` become `-`. After that the name is refused with `400 invalid_name` when it: is empty or only `-`/`.`; is `.`/`..` or ends with `.`; exceeds 64 characters; fails `Jenkins.checkGoodName`; equals (case-insensitively) `built-in`, `master`, or the built-in node's configured labels.
- **Added rule**: every node's name is also a label on that node (`Node.getSelfLabel`). A token holder who names their machine `release-signing` would therefore match jobs restricted to `release-signing`, bypassing FR-027–FR-029. So the resolved name is also refused when it equals a protected label (granted or not), or a label currently assigned to any node outside the pool, or a configured label of any pool. Refused as `400 invalid_name` with a generic message (FR-034: no disclosure of *which* rule matched).
- **Conflicts**: an existing node with the same name compared case-insensitively (node directories collide on case-insensitive file systems) that is not a pool member → `409 name_conflict` (FR-024), nothing modified, no secret in the response.
- **Residual**: a label used only in job configurations and carried by no node yet cannot be known; administrators cover it with a protected label. Documented (FR-056).

## R10. Admission hook transport and the destination rules (FR-037–FR-042, spec D5) — ⚠ Review

- **Requirement that drives the design**: FR-039 must hold "for whatever its host name resolves to at the time of each call". A check-then-connect with any stock client re-resolves the name at connect time, so a DNS answer that changes between check and connect (rebinding) defeats it. The destination must be resolved once, vetted, and then *that address* connected to.
- **Finding**: `java.net.http.HttpClient` (what `ProxyConfiguration.newHttpClientBuilder()` returns) has no resolver hook and forbids overriding `Host`; `HttpURLConnection` forbids `Host` too. Core has no other HTTP client dependency.
- **Decision**: a small purpose-built client, `HookTransport`, used only for hook and Test-hook calls:
  1. Parse the URL: scheme `http`/`https` only, no user-info, host required, port 1–65535.
  2. Resolve with `InetAddress.getAllByName`; **every** returned address must pass `HookDestinationPolicy`; pick the first.
  3. Connect a `Socket` to `InetAddress.getByAddress(host, bytes)` (carries the host name, performs no second lookup). For `https`, layer `SSLContext.getDefault()` with SNI and endpoint identification `HTTPS` against the configured host name.
  4. Send one HTTP/1.1 `POST` with `Connection: close`, `Content-Type: application/json`, `User-Agent: Jenkins-AgentPools`; read status line, headers (≤ 16 KB) and body (≤ 64 KB; `Content-Length`, `chunked`, or read-to-close). One overall deadline of 10 s covering resolve, connect, TLS, write and read (FR-037).
  5. Redirects (`301/302/303/307/308`) are handled by this code, never by a library: same scheme-or-upgrade (no `https`→`http`), same host (case-insensitive) and same effective port, at most 3 hops, and each hop repeats steps 2–4. Anything else is "unreachable" (FR-040). The shared secret and body are therefore never sent to another host.
  6. Proxy (FR-037): when `Jenkins.get().getProxy()` applies to the host (`ProxyConfiguration.createProxy(host)`), the vetting of step 2 still happens on the controller, then `https` uses `CONNECT <vetted-ip>:<port>` through the proxy and `http` uses an absolute-form request line to the vetted IP literal with `Host: <configured host>`; proxy Basic credentials from `ProxyConfiguration` are supported. The proxy's own address is administrator-configured and not subject to the policy.
- **`HookDestinationPolicy` refuses** (checked on the resolved `InetAddress`, after unwrapping IPv4-mapped/-compatible and NAT64 `64:ff9b::/96` forms): loopback; any-local (`0.0.0.0`, `::`); link-local (`169.254.0.0/16`, `fe80::/10` — this covers `169.254.169.254` and names such as `metadata.google.internal`); multicast; known metadata addresses outside link-local (`fd00:ec2::254`, `100.100.100.200`, `192.0.0.192`); and the controller itself — every address of every local `NetworkInterface`, plus every address the configured root URL's host resolves to. Private ranges (RFC 1918, ULA) are allowed, because that is where inventory services live (spec D5).
- **When it is applied**: on save (refuse the setting with an explanation), on Test hook, and on every call and redirect hop. A policy refusal at call time is "unreachable" for the enrolling machine; the reason shown to maintainers in Activity/Test hook names the rule, not the resolved address of anything else.
- **Shared secret**: sent as `Authorization: Bearer <secret>` — ⚠ the PRD's header name was not carried into the spec; this is a planning choice. Stored as `hudson.util.Secret`; the settings form uses `f:password` semantics (never rendered back; empty submission keeps the old value; explicit "clear" control). A warning is shown when a secret is set and the address is `http://` (FR-041).
- **Threading** — ⚠ Review: the servlet stack here has no async support configured (`web.xml` has no `async-supported`, core never calls `startAsync`), so a request waiting for its hook holds a container thread. No request ever waits on another request's hook, but 300 simultaneous 9-second hooks need 300 container threads. Plan: a global `Semaphore` bounds in-flight hook calls (`jenkins.agents.pools.HookTransport.maxConcurrent`, default 256); when it is exhausted the request is answered immediately with `503 hook_unavailable` and `Retry-After`, never queued. The default and the container's thread limit could not be verified from this repository and must be validated by the SC-002/SC-004 load test; if the container limit is lower than the scenario needs, the fallback is converting `doEnroll` to servlet async, which is a larger change to `web.xml` filter declarations.
- **Load check outcome (T099, recorded during implementation)** — ⚠ Review, **not yet run on the reference controller**: the harness `test/src/test/java/jenkins/agents/pools/EnrollmentLoadTest.java` exists and is enabled with `-Djenkins.agents.pools.loadTest=true` (`-Djenkins.agents.pools.loadTest.strict=true` additionally asserts the SC-002/SC-003/SC-004 time limits). No 8-vCPU reference controller was available to the implementation step, so the figures below come from one run on the implementation machine (192 hardware threads, the test harness's embedded Jetty, `JENKINS_HOME` on local disk) and decide nothing:
  - 300 simultaneous enrollments, no hook: all 300 enrolled, limits exact (301st request `409`), whole burst done in 3.3 s (SC-002 limit: 60 s). Per-request latency in that burst: p50 2.0 s, p95 3.1 s — **above the 500 ms of SC-003**. The time is spent waiting for the commit step: node creation is serial (existing `Nodes` behaviour, about 8 ms per node on that machine, including the write of `nodes/<name>/config.xml`), and this design creates the node under the pool lock (R8). A single enrollment outside a burst took about 45 ms with 300 members present, most of it the state write. Token and hook code paths are not the bottleneck.
  - 300 simultaneous enrollments with a 9-second hook: all 300 enrolled, none shed; at most 187 hook calls were in flight at once, so the default `maxConcurrent` of 256 was not reached in this run. 40 invalid-token probes sent meanwhile: p95 9 ms (SC-004 limit: 500 ms), but **one probe took 10.5 s**, which is the container-thread exhaustion this section warns about: every request waiting for its hook holds a container thread.
  - **Decision taken here**: `maxConcurrent` stays at 256 and the container thread limit is left untouched; neither can be settled without the reference controller. Open for the engineering lead after that run (tasks.md T102): (a) whether SC-003 is meant for a simultaneous burst of 300 — if so, node creation has to move out of the pool lock or be batched, which changes R8; (b) whether `maxConcurrent` must be set below the container's thread limit minus headroom so that invalid-token requests always find a free thread, or `doEnroll` converted to servlet async.
- **Alternatives considered**: `ProxyConfiguration.newHttpClient()` with a pre-check (rebinding gap; follows redirects itself). Adding a client library with a pluggable resolver (new core dependency, BOM and licence review). An administrator-managed allow-list of hook hosts (spec leaves it out of v1; can be layered on `HookDestinationPolicy` later).

## R11. Labels (FR-027–FR-031, spec D4)

- **Decision**:
  - A label is valid when it is 1–64 characters with no whitespace, control characters, quotes or label-expression operators (`! & | < > ( )`), and does not start with `-`. Invalid labels in a *request* make the request `400`; invalid labels from a *hook* are dropped and recorded.
  - Accepted-reported-label patterns: exact names or globs with `*` only, matched case-sensitively against whole labels. A bare `*` is allowed (the maintainer accepts everything) but still subject to the protected-label and node-name rules.
  - Recognised OS/arch set (always applied when reported): `linux`, `windows`, `macos`, `freebsd`; `amd64`, `arm64`, `s390x`, `ppc64le`, `riscv64`, with input aliases (`x86_64`→`amd64`, `aarch64`→`arm64`, `darwin`→`macos`). Other `os`/`arch` values are treated as reported labels (FR-028).
  - Computation order: pool labels ∪ recognised os/arch ∪ accepted(reported ∪ hook) → minus protected labels not granted → minus labels equal to another node's name or to the built-in node's name/labels (FR-030). Each removal is recorded in the Activity entry with its reason.
  - Protected labels: an instance-wide set on `AgentPools` (administrator only). A pool's own *labels* and *accepted patterns* are validated at save time: a label equal to an ungranted protected label is refused; a pattern that *could* match one is allowed but the protected label is still removed at computation time. Adding a protected label later triggers the sweep described in the spec's edge cases.
  - Executors: `clamp(request.executors ?? pool.executorsPerAgent, 1, pool.maxExecutorsPerAgent)`; a reduction is recorded.
- **Alternatives considered**: Regular expressions for patterns (ReDoS and readability). Failing enrollment on an unaccepted label (an image change would take a fleet offline — spec D4).

## R12. Persistence

- **Decision** (all via `XmlFile`/XStream, the repository's convention; no database):
  - `$JENKINS_HOME/jenkins.agents.pools.AgentPools.xml` — instance-wide: protected labels.
  - `$JENKINS_HOME/agent-pools/<pool>/config.xml` — settings (including hook secret as `Secret`).
  - `$JENKINS_HOME/agent-pools/<pool>/state.xml` — tokens (hash + metadata; default-token value as `Secret`) and members.
  - `$JENKINS_HOME/agent-pools/<pool>/activity.xml` — the bounded Activity history.
  - State and Activity are written through a per-pool coalescing writer (one writer thread serialises the latest snapshot; concurrent committers wait for a write that includes their change). Settings are written directly on save and fire `SaveableListener`.
  - Start-up reconciliation: members whose node no longer exists are dropped; nodes are never adopted into a pool by reconciliation.
  - Pool names: `[a-z0-9][a-z0-9-]{0,62}`, unique, immutable; they are safe as directory and URL segments.
- **Utilisation history** (FR-004) is sampled once a minute into an in-memory ring of 1,440 samples per pool and is not persisted; after a restart the chart starts empty. ⚠ Minor: accepted for v1.
- **Alternatives considered**: One file for everything (every enrollment would rewrite settings and secrets). Storing members under `nodes/<name>/` (R5).

## R13. Activity (FR-051–FR-053)

- **Decision**: `ActivityLog` is a bounded deque of 5,000 typed entries. Entries carry only bounded, plain-text fields (FR-035); the first 2 KB of a failed hook response is kept in a separate field that only `checkMaintain()` callers can read (page fragment and exported getter both gate on it). Refusals of requests without a valid token are not individual entries: they update a single rolling "unauthorised requests" summary entry per pool per 5-minute window (count, first/last time), and requests naming a pool that does not exist are only counted in an instance-wide counter — so no volume can evict real entries (FR-053). Source address comes from `StaplerRequest2.getRemoteAddr()` (existing reverse-proxy handling applies).

## R14. Remote API and CLI (FR-049, FR-050)

- **Decision**: `AgentPool` and its parts are `@ExportedBean`s served by `hudson.model.Api` at `/agent-pools/<pool>/api/{json,xml}`. Visibility is enforced **inside the exported getters** (they return `null`/empty for callers who fail the relevant check), so `depth=`, `tree=` and `xpath=` cannot widen it. Non-default token values and the hook secret have no getter at all.
  CLI commands are `CLICommand` subclasses following the existing naming rule (class `ListAgentPoolsCommand` → `list-agent-pools`), located in `jenkins.agents.pools.cli` with descriptions in that package's `Messages.properties`; each calls the same service methods and checks as the pages.
- **Alternatives considered**: Hand-written JSON for the API (loses XML and the conventions users know).

## R15. Measurements (FR-054)

- **Finding**: Core has no metrics facility.
- **Decision**: per the spec's assumption, `PoolMetrics` keeps in-memory counters/histograms (enrollments per minute, refusals by reason, hook duration, agents per pool, enrollment-to-first-build measured with a `RunListener`), shown on Overview and exported under `metrics` in the pool's remote API.

## R16. UI

- **Decision**: Jelly views with existing layout components (`l:layout`, `l:app-bar`, `l:tabBar`, `l:copyButton`, `l:dialog`-style confirmation via `data-post`/confirmation link patterns already in core), a small page script in `src/main/js/pages/agent-pools/` registered in `webpack.config.js`, and SCSS under `src/main/scss/pages/`. No inline scripts (CSP). All machine- or hook-supplied text is rendered through Jelly's default escaping (`escape-by-default='true'` in every view), never with `<j:out>` (FR-035). Each tab is its own view (`overview`, `agents`, `tokens`, `bootstrap`, `activity`, `settings`) so that the permission check sits at the top of the view that needs it. The newly created token is rendered once in the response to the `POST` that created it and is not kept in the session.
  Links: a `ManagementLink` (required permission `Jenkins.READ`), a link on the Nodes page (`ComputerSet/index.jelly` app bar) and a dashboard side-panel entry via the root action's icon/display name (hidden without `Jenkins.READ` and when the feature is off).
- **Bootstrap snippets** (FR-014–FR-016): four `.txt`-style Jelly/Groovy templates filled server-side with root URL, pool name and — only for `checkMaintain()` callers — the default token; other viewers get the literal `<ENROLLMENT_TOKEN>` placeholder and the token value is not present anywhere in their response. Snippets write the token and the returned secret to files with mode `0600` (ACL-restricted on Windows) owned by the agent account, pass the secret to `agent.jar` with `-secret @file`, and reuse saved details on restart. When `JenkinsLocationConfiguration.getUrl()` is unset the tab shows a warning instead (US4-5) and enrollment answers `503` (FR-033); the request's `Host` header is never used.

## R17. Documentation (FR-056)

- **Decision**: This repository has no user-documentation tree (user docs live on jenkins.io). Deliver in-product help in the repository's convention — `help-*.html` fragments beside the views and a "Migrating from the Swarm plugin" help page linked from the Bootstrap and Settings tabs — covering the Swarm option mapping, accepted reported labels, protected labels, and the statement that an enrollment token lets its holder run the pool's jobs. The jenkins.io handbook page is a follow-up outside this repository.

## R18. Testing approach

- **Decision**: JUnit 5 with `@WithJenkins`/`JenkinsRule` in `test/` (as in `test/src/test/java/jenkins/agents/WebSocketAgentsTest.java`) for end-to-end behaviour including a real inbound WebSocket agent; plain JUnit 5 in `core/src/test` for pure logic (name normalisation, label computation, destination policy, token model, redirect rules); Vitest for the page script if it carries logic. Security scenarios from the spec (SC-009–SC-011) get dedicated tests, including: a local HTTP server as hook target to prove loopback is refused; a redirecting hook; a resolver seam in `HookTransport` to simulate a name whose address changes between calls; concurrency tests for US2-7/US2-8 with a start latch.

---

## Summary of ⚠ Review items

| # | Item | Why it needs a human look |
|---|------|---------------------------|
| R6 | Per-enrollment connection secret for pool agents; three core classes touched | Departs from the spec assumption that the secret equals a manual agent's; fixes a cross-pool/pre-registration takeover |
| R9 | Agent name may not equal a protected label, another node's label, or any pool label | New rule not in the spec; closes label matching via the node's self-label |
| R10 | Purpose-built hook HTTP transport; `Authorization: Bearer` for the hook secret; hook concurrency cap and container thread limit | Hand-written client is the only way found to pin the vetted address; header name is a planning choice; thread limit unverified here |
| R12 | Utilisation history not persisted across restarts | Simplification |
| R17 | Docs delivered as in-product help; jenkins.io page out of repository | Scope |
