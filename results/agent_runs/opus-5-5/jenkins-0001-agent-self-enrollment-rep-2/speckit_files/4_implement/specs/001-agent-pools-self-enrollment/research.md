# Research: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pools-self-enrollment` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the plan's Technical Context. Each entry follows the format *Decision / Rationale / Alternatives considered*. Nobody was available for clarification, so every choice below is a decision made on the evidence of the existing Jenkins core code base (paths given relative to the repository root).

---

## R-01 Where the feature lives (core vs. plugin), package naming

- **Decision**: Implement in Jenkins core, Java package `jenkins.agentpools` (`core/src/main/java/jenkins/agentpools/`), Jelly/properties under `core/src/main/resources/jenkins/agentpools/`, integration tests under `test/src/test/java/jenkins/agentpools/`, unit tests under `core/src/test/java/jenkins/agentpools/`.
- **Rationale**: The spec states "No new plugin dependencies; the feature ships in Jenkins core" and names the kill switch `jenkins.agentpools.enabled`; the package name matches the property prefix, following the `jenkins.<area>` convention used by `jenkins.agents`, `jenkins.health`, `jenkins.security.apitoken`.
- **Alternatives considered**: `jenkins.agents.pools` (sub-package of the cloud/agent UI package) — rejected because the system property in the spec is `jenkins.agentpools.*` and the feature has many classes; a separate plugin — rejected by the spec.

## R-02 Language level and toolchain

- **Decision**: Java 21 (the `Jenkinsfile` matrix builds with JDK 21 and 25; the parent POM `org.jenkins-ci:jenkins:2.1413.*` targets 21). Records, `sealed` types and pattern matching may be used in `@Restricted(NoExternalUse.class)` internals; public/`@Exported` model types stay classic beans because XStream and Stapler `@DataBoundConstructor` binding are used.
- **Rationale**: Matches the build; XStream persistence of records is not used anywhere in core.
- **Alternatives considered**: Records for persisted entities — rejected (XStream/`XmlFile` compatibility, `readResolve` conventions).

## R-03 What a "pool agent" is in the node model

- **Decision**: A new `PoolAgent extends hudson.model.Slave` node type with:
  - launcher `hudson.slaves.JNLPLauncher` with `setWebSocket(true)` and `RemotingWorkDirSettings` enabled;
  - `Node.Mode.EXCLUSIVE` (satisfies FR-003: only jobs whose label expression matches);
  - `AgentPoolRetentionStrategy extends RetentionStrategy<SlaveComputer>` (R-12);
  - a `PoolMembership` field (pool name, token id, enrolled-at, facts, keep flag, first-build flag).
  - Its `NodeDescriptor` returns `isInstantiable() == false` so it does not appear in *New Node*.
- **Rationale**: `Computer.updateByXml` (`core/src/main/java/hudson/model/Computer.java:1593`) already refuses to change a node's class, so a node created manually can never be turned into a `PoolAgent` via `config.xml` and vice versa. A distinct type makes "is this a pool agent?" a cheap type check, and everything else (Nodes page, label matching, `Computer` permissions — FR-011) is inherited unchanged. "Connects exactly like a manually created inbound agent" (FR-023) holds because the launcher *is* `JNLPLauncher`.
- **Alternatives considered**: `DumbSlave` + a `NodeProperty` marker — rejected: any user with Computer/Configure could add the marker to a manual node via `config.xml`, making that node claimable by token holders (violates FR-028/SC-005). Also rejected: an `EphemeralNode` (not persisted; agents must survive restarts).

## R-04 Authoritative pool membership (defence against forged `PoolAgent`s)

- **Decision**: Membership is authoritative in the pool's own **member registry** (`members.xml`, see data-model), not only on the node. Enrollment treats node *N* as an agent of pool *P* only if `N instanceof PoolAgent` **and** `P`'s registry lists `N`'s name **and** `N.membership.pool == P`. Any mismatch is handled as a collision with a non-pool node (FR-028: generated name, Activity entry).
- **Rationale**: A user with Computer/Create could create a `PoolAgent` via `create-node`/`createItem` XML even though the UI hides the type. The registry is only written by the enrollment service and pool administration code, so forged nodes are not claimable.
- **Alternatives considered**: Rejecting `PoolAgent` creation in `Nodes.addNode` unless the caller is the enrollment service (thread-local flag) — fragile and invasive in `Nodes`; kept as an optional hardening (`PoolAgent.readResolve`/`onLoad` logs a warning when no registry lists it).

## R-05 Connection secret and the name-reuse risk

- **Decision**: The connection secret returned is `JnlpAgentReceiver.SLAVE_SECRET.mac(name)` (same value `SlaveComputer.getJnlpMac()` returns, `core/src/main/java/hudson/slaves/SlaveComputer.java:187`). Because it is a deterministic HMAC of the node name and changing that is out of scope (non-goal: no protocol changes), the plan adds an **issued-names ledger**: every name whose secret was ever returned by enrollment is recorded globally (`issued-names.xml`). A `NodeListener` raises an `AdministrativeMonitor` (`AgentPoolIssuedNameMonitor`) and writes Activity when a *non-pool* node is created or renamed to a ledger name, and the *New Node* name check (`ComputerSet.doCheckName` path via a `NodeListener`-independent validator) shows a warning.
- **Rationale**: FR-028 forbids revealing the secret of a non-pool node. Without the ledger, a token holder could enroll `release-signer-2` *before* an administrator creates that node manually, keep the secret, and later connect as the manual node. We cannot salt the secret without changing the agent protocol, so we detect and warn instead. This is recorded as a residual risk in plan.md.
- **Alternatives considered**: Forcing a pool prefix on all names (breaks FR-026/US-5 acceptance names); per-node random secrets (protocol change, non-goal); blocking creation of ledger names (surprising for administrators; a warning + explicit acknowledgement is proportionate).

## R-06 Enrollment endpoint: URL, authentication, CSRF

- **Decision**: An `UnprotectedRootAction` `AgentPoolEnrollmentAction` at `/agent-pools-enroll/` exposing `POST /agent-pools-enroll/<pool>` (Stapler `doDynamic` with `@POST`, modelled on `jenkins.security.csp.impl.ReportingAction`). A nested `CrumbExclusion` exempts exactly that path prefix. Authentication is `Authorization: Bearer <token>` only; the action runs as `ACL.as2(ACL.SYSTEM2)` after the token check. The browsable pool pages live under the protected root action `/manage/agent-pools/…` (R-07).
- **Rationale**: Anonymous users typically lack Overall/Read, so the enrollment address cannot sit below a protected object in the URL tree. `UnprotectedRootAction` + `CrumbExclusion` is the established core pattern (`ReportingAction`, `HealthCheckAction`, `WebSocketAgents`). Keeping the unauthenticated surface on a separate, POST-only action keeps all other state-changing actions under standard CSRF protection (FR-011).
- **Alternatives considered**: Token in query string (leaks to logs/proxies); API-token-style Basic auth (requires a Jenkins user, violates FR-020); putting `enroll` under `/manage/agent-pools/<pool>/` with a permission bypass (mixes protected and unprotected surface).

## R-07 UI placement and navigation

- **Decision**: `AgentPoolSet` (the pool list, `RootAction` + `StaplerProxy` + `ModelObjectWithChildren`, modelled on `jenkins.agents.CloudSet`) is mounted at `/manage/agent-pools/` through `AgentPoolsLink extends ManagementLink` (category `CONFIGURATION`, required permission `Jenkins.READ`, icon `symbol-agent-pools` or an existing `symbol-computer` variant). An *Agent Pools* button is added to the Nodes page app bar (`core/src/main/resources/hudson/model/ComputerSet/index.jelly`, next to *New Node*) and to the dashboard side panel via a `RootAction` icon visible to Overall/Read users. Each pool is `/manage/agent-pools/<pool>/` with tabs rendered via `l:tabBar`/`l:tab` (`core/src/main/resources/lib/layout/tabBar.jelly`), each tab a Stapler view (`index.jelly` = Overview, `agents.jelly`, `tokens.jelly`, `bootstrap.jelly`, `activity.jelly`, `configure.jelly` = Settings). Copy buttons use `l:copyButton`. All JavaScript goes into adjunct files (no inline script) to stay compatible with the core Content-Security-Policy work.
- **Rationale**: Mirrors the *Clouds* page (`/manage/cloud`) which is the closest existing feature; reuses core taglibs, so styling/theming and i18n work for free.
- **Alternatives considered**: A React/webpack page in `war/src/main/js` — rejected: comparable management pages are Jelly; webpack is reserved for shared components.

## R-08 Permissions model for maintainers

- **Decision**: No new global `Permission`. A pool-local check `AgentPool.hasMaintainerAccess()` returns true if the current `Authentication` has `Jenkins.ADMINISTER`, or its name matches a maintainer user id (`IdStrategy` of the security realm), or one of its granted authorities matches a maintainer group (`IdStrategy` for groups). `checkMaintainerAccess()` throws `AccessDeniedException3`. All UI `do*` methods, CLI commands and API getters call the same methods (FR-009 "identically"). Admin-only fields (ceiling, maintainers, accepted source pools, reserved-label exceptions) call `Jenkins.get().checkPermission(Jenkins.ADMINISTER)`; the Settings form renders them read-only for maintainers and the server ignores/rejects changes to them from non-admins. Pool agent removal from the pool UI/CLI uses maintainer access (FR-009); node pages keep checking `Computer.DELETE` etc. (FR-011).
- **Rationale**: A new permission would appear in every authorization strategy (matrix etc.) and invite configurations where it is granted globally, which defeats per-pool scoping (FR-010). Group membership via authorities is how core's `SidACL` and the matrix plugin resolve groups.
- **Alternatives considered**: `AgentPool.MAINTAIN` permission in a new `PermissionGroup` with a pool-scoped `ACL` (`AccessControlled.getACL()`) — keeps the door open; we *do* implement `AccessControlled` on `AgentPool` with an ACL that grants a private, non-registered permission so `l:hasPermission` and Stapler `checkPermission` idioms work, but the permission is not shown in authorization strategy UIs.

## R-09 Token format, storage, comparison

- **Decision**:
  - Value: 32 bytes from `SecureRandom` → base64url without padding (43 characters, 256 bits; FR-015 ≥ 128 bits). No fixed prefix, so the first 6 characters are a meaningful display prefix.
  - Identifier: random UUID (used in URLs, Activity, membership).
  - Non-default tokens: only `SHA-256(value)` stored (hex), as `jenkins.security.apitoken.ApiTokenStore` does (`HASH_ALGORITHM = "SHA-256"`, `MessageDigest.isEqual`). Unsalted SHA-256 is adequate because the input has 256 bits of entropy. The 6-character prefix is stored separately in clear for display and revoke-by-prefix.
  - Default token: hash **and** `hudson.util.Secret`-encrypted value (re-displayable, FR-016/assumption "Default token visibility").
  - Verification: hash presented token, compare with every non-revoked token of the addressed pool using `MessageDigest.isEqual`, iterating over **all** entries (no early exit) so timing does not reveal which/whether a token matched. Wrong-pool, unknown, expired and revoked produce the same 401 body (FR-024).
- **Rationale**: Reuses a reviewed core pattern; meets "not recoverable from stored files" for non-default tokens.
- **Alternatives considered**: PBKDF2/bcrypt (unnecessary for 256-bit random secrets; would hurt the 500 ms p95 at 300 concurrent requests); global token lookup across pools (would let a wrong-pool token be distinguishable by timing).

## R-10 Concurrency: ceiling, token uses, names

- **Decision**: Three-phase enrollment in `EnrollmentService`:
  1. **Reserve** (under a single short global `ReentrantLock enrollmentLock`): validate token; resolve name; classify existing node (none / own offline agent / own online agent / other-pool agent / non-pool node); check ceiling as `members + pendingNew < ceiling` (returning agents exempt) and token uses as `used + pendingUses < maxUses`; create an in-memory `Reservation` (pool, token, name, isNew) registered in `pendingByName`, increment pending counters.
  2. **Admit** (no lock): call the admission hook, compute labels (R-14), validate executors.
  3. **Commit** (under `enrollmentLock`): re-check pool not deleted, token not revoked/expired, returning agent still offline; create or update the `PoolAgent` via `Jenkins.get().getNodesObject().addNode/replaceNode` (persists node XML), add to member registry, increment `token.uses`, persist `tokens.xml` and `members.xml` with `AtomicFileWriter` **before** releasing the lock and responding; drop the reservation. On any failure in 2 or 3 the reservation is released and nothing is persisted (no use consumed).
  A second reservation for a name already in `pendingByName` gets 409 (or, if the first fails and releases, the retry proceeds) — this is the "loser" behaviour in the spec's Edge Cases.
- **Rationale**: FR-025 permits mutual exclusion only for the short reserve/commit steps; the hook (up to 10 s) runs unlocked. A single global lock (not per pool) is needed because node names and pool moves span pools; commit is a few milliseconds (node XML write + two small files), so 300 enrollments serialize to well under 60 s (SC-002). Persisting counts before responding guarantees "no enrollment counted twice or lost" across restarts.
- **Alternatives considered**: Per-pool locks (cannot protect cross-pool names/moves without lock ordering complexity); optimistic CAS counters (persistence ordering harder to prove; SC-003 requires 0 violations).

## R-11 Admission hook HTTP client

- **Decision**: `AdmissionHookClient` uses `hudson.ProxyConfiguration.newHttpClientBuilder()` (honours controller proxy settings, FR-036) with `followRedirects(HttpClient.Redirect.NEVER)` and follows redirects manually (max 3), checking each hop's host against `AgentPoolsConfiguration.allowedHookDestinations` and sending the `X-Jenkins-Enrollment-Signature` header (HMAC-SHA256 of the body keyed with the shared secret, see [contracts/admission-hook.md](./contracts/admission-hook.md)) only when the hop's scheme+host+port equal the configured URL's. A single `Instant deadline = now + 10s` bounds the whole exchange (per-request `timeout(remaining)`), response bodies read through a bounded stream (64 KB for parsing, first 2 KB retained for display). Calls use `HttpClient.sendAsync` on a dedicated bounded executor (`jenkins.util.ErrorLoggingExecutorService` wrapper, default 64 threads, `jenkins.agentpools.hookThreads`) so 300 slow hooks run in parallel (US-6 #6), the servlet thread waits on the future.
- **Rationale**: Core already standardised on `java.net.http` via `ProxyConfiguration` (`core/src/main/java/hudson/ProxyConfiguration.java:367-422`). Manual redirects are the only way to enforce per-hop allow-listing and secret stripping.
- **Alternatives considered**: `HttpURLConnection`/`ProxyConfiguration.open` (deprecated in core); automatic redirects (`Redirect.NORMAL`) — cannot enforce FR-035/FR-036.
- **Note on DNS**: Allow-list entries are host or host:port patterns matched against the URL host (case-insensitive, `*.` suffix wildcard). IP-literal hosts only match IP-literal entries. DNS rebinding remains a residual risk the allow-list owner accepts; documented in the admin help text.

## R-12 Retention / automatic cleanup

- **Decision**: `AgentPoolRetentionStrategy extends RetentionStrategy<SlaveComputer>`; `check(c)` is invoked every minute by the existing `hudson.slaves.ComputerRetentionWork`. It removes the node when `c.isOffline() && !c.isConnecting() && offlineSince + pool.retention < now && !membership.keep && c.countBusy() == 0 && no queue item is pinned to it`, writes Activity "removed (retention)", and removes the registry entry. `offlineSince` is tracked by a `ComputerListener` (`onOffline`/`onOnline`) into the membership's transient field, initialised at load to "controller start time" so agents offline across a restart are still collected.
- **Rationale**: Reuses the existing retention scheduling instead of adding a new timer; same pattern as `CloudRetentionStrategy`.
- **Alternatives considered**: A separate `PeriodicWork` scanning all pools (duplicates `ComputerRetentionWork`).

## R-13 Default token rotation and other periodic work

- **Decision**: `DefaultTokenRotation extends AsyncPeriodicWork` (period 1 h, initial delay 1 min) rotates any pool whose current default token expires within 24 h (FR-016, US-3 #4), and purges tokens expired for more than 7 days from `tokens.xml` (Activity keeps their history). `PoolUtilizationSampler extends PeriodicWork` (period 1 min) samples busy/total executors of each pool's agents into a 1,440-slot ring buffer for the Overview 24 h chart.
- **Rationale**: `AsyncPeriodicWork` is the core idiom for background maintenance with logging.
- **Alternatives considered**: Rotation on demand when the Bootstrap tab is rendered — would leave pools with nobody visiting without a valid default token.

## R-14 Label composition and reserved labels

- **Decision**: `labels(agent) = pool.labels ∪ machine.labels ∪ hook.labels ∪ {os, arch}` (FR-030), each atom validated with `Jenkins.checkGoodName`-equivalent label rules (`LabelAtom` escaping not allowed: atoms must match `[A-Za-z0-9_.+-]{1,256}` after trimming; invalid atoms are a 400 for machine labels, dropped+Activity for hook labels). Protected set = `AgentPoolsConfiguration.reservedLabels` ∪ {atoms carried by any node that is not a `PoolAgent`, including the built-in node, computed from `Jenkins.get().getNodes()` + `Jenkins.get()` at enrollment time} minus `pool.permittedProtectedLabels` (admin-only per-pool exception). Machine/hook labels in the protected set are dropped and the drop is written to Activity; maintainer-entered pool labels in the protected set are rejected with a `FormValidation.error` on save. The composed string is stored on the node (`Slave.setLabelString`) because `Slave` caches `labelAtomSet`; on a pool label change, every member is updated via `setLabelString` + `Nodes.updateNode` so the change applies immediately (FR-006), then `Jenkins.trimLabels()`.
- **Rationale**: Matches spec assumptions; stored-label approach plays well with `Slave`'s caching (`core/src/main/java/hudson/model/Slave.java:369-383`).
- **Alternatives considered**: Override `getLabelString()` dynamically (would bypass `Slave`'s cache and the `trimLabels` bookkeeping).

## R-15 Name resolution and normalisation

- **Decision**: `requested name → hostname → "<pool>-<8 lowercase hex>"`. Normalise: trim, replace every character not in `[A-Za-z0-9_.-]` with `-`, strip leading `.`, truncate to 64 characters; if empty, fall through to the next source; finally verify with `Jenkins.checkGoodName` (`core/src/main/java/jenkins/model/Jenkins.java:4317`). The built-in node names (`""`, `built-in`, `master`) are treated as non-pool nodes. Generated names retry on collision (max 5 attempts, then 409).
- **Rationale**: FR-026/edge cases; `checkGoodName` is what `Nodes.addNode` enforces anyway (`ENFORCE_NAME_RESTRICTIONS`).

## R-16 Throttling

- **Decision**: `EnrollmentThrottle` — an in-memory map `remoteAddr → sliding 60 s window of auth-failure timestamps` (bounded to 10,000 sources, LRU eviction), checked *before* token verification; > 20 failures/min (`jenkins.agentpools.EnrollmentThrottle.maxFailuresPerMinute`) → 429 with `Retry-After`. Source address is `HttpServletRequest.getRemoteAddr()`, which reflects `X-Forwarded-For` only when the administrator has enabled Jetty's forwarded-request customizer (documented).
- **Rationale**: No reusable throttling exists in core; a tiny in-memory structure is sufficient for a per-controller limit.
- **Alternatives considered**: Global (not per-source) throttle — would let one attacker deny enrollment to everyone.

## R-17 Persistence layout

- **Decision**: Everything under `$JENKINS_HOME/agent-pools/`:
  - `../jenkins.agentpools.AgentPoolsConfiguration.xml` — `GlobalConfiguration` (reserved labels, allowed hook destinations); JCasC-compatible for free via `@DataBoundSetter`.
  - `agent-pools/issued-names.xml` — ledger (R-05).
  - `agent-pools/<pool>/config.xml` — `AgentPool` settings (XStream via `XmlFile`, `Saveable`, `SaveableListener.fireOnChange`); hook secret as `hudson.util.Secret`.
  - `agent-pools/<pool>/tokens.xml` — tokens (hashes, encrypted default value, counts).
  - `agent-pools/<pool>/members.xml` — member registry.
  - `agent-pools/<pool>/activity.log` — JSON Lines, appended and flushed per entry; compacted to the newest 5,000 entries when it exceeds 10,000 lines; the newest 5,000 are held in memory.
  Pool deletion moves the directory away and deletes it. Pool load happens in an `@Initializer(after = InitMilestone.SYSTEM_CONFIG_LOADED, before = InitMilestone.JOB_LOADED)` (nodes are loaded before; registry reconciliation logs orphans).
- **Rationale**: Splitting admin-edited settings from high-frequency state (tokens/members/activity) keeps config diffs clean for config-as-code users and keeps commit writes small. Same `XmlFile` + `AtomicFileWriter` primitives as every other core configuration.
- **Alternatives considered**: Storing pools inside `config.xml` of Jenkins (huge file rewritten on every enrollment).

## R-18 Metrics (FR-045) without new dependencies

- **Decision**: `AgentPoolMetrics` keeps in-memory counters and simple histograms (enrollments per minute — 60-slot ring; refusals by reason — `LongAdder` per error code; hook latency — fixed buckets; agents per pool — gauge computed on read; enrollment-to-first-build — fixed buckets fed by a `RunListener.onStarted` that checks `membership.firstBuildRecorded`). Exposed as `@ExportedBean` at `/manage/agent-pools/metrics/api/json` (requires `Jenkins.SYSTEM_READ`), and logged at `FINE` on logger `jenkins.agentpools.metrics`. The metrics plugin (or Prometheus plugin) can read these through the public `AgentPoolMetrics.get()` accessor (marked `@Restricted(Beta.class)`).
- **Rationale**: Core has no metrics library; the spec forbids new plugin dependencies.
- **Alternatives considered**: Adding Dropwizard Metrics to core (new dependency, rejected).

## R-19 Feature flag (FR-046)

- **Decision**: `AgentPools.ENABLED = SystemProperties.getBoolean("jenkins.agentpools.enabled", true)`. An `ExtensionFilter` (`AgentPoolsExtensionFilter`) removes every `@Extension` in package `jenkins.agentpools` (root actions, management link, CLI commands, periodic work, crumb exclusion, listeners) when disabled; `PoolAgent` nodes still load (their classes are not extensions — only their `NodeDescriptor`, which is kept so XStream can read them) and behave as ordinary inbound agents; `AgentPoolRetentionStrategy` degrades to "always keep" when disabled.
- **Rationale**: `jenkins.ExtensionFilter` (`core/src/main/java/jenkins/ExtensionFilter.java`) is the single core mechanism that hides extensions including CLI commands (`CLICommand.all()` is an `ExtensionList`).
- **Alternatives considered**: Checking the flag in each extension (easy to miss one).

## R-20 Bootstrap snippets

- **Decision**: Four Jelly-rendered templates (`snippet-cloud-init.jelly`, `snippet-k8s-daemonset.jelly`, `snippet-systemd.jelly`, `snippet-windows.jelly`) that (1) POST the enrollment JSON with `curl` / `Invoke-RestMethod`, (2) download `${rootUrl}jnlpJars/agent.jar`, (3) run `java -jar agent.jar -url <url> -name <name> -secret <secret> -webSocket -workDir <workDir>` (the DaemonSet uses the `jenkins/inbound-agent` image and passes `JENKINS_URL`, `JENKINS_AGENT_NAME`, `JENKINS_SECRET`, `JENKINS_WEB_SOCKET=true`, `JENKINS_AGENT_WORKDIR` after an enrollment step in the container entrypoint). The token is substituted only when `hasMaintainerAccess()`, otherwise `<ENROLLMENT_TOKEN>`. If `Jenkins.get().getRootUrl()` is null, the tab shows an `l:notice` warning linking to *Configure System* and snippets use a `<JENKINS_URL>` placeholder.
- **Rationale**: Uses only existing agent launch options (spec: until remoting ships `-enroll`). Jelly escaping handles token/URL injection safely; snippets are rendered in `<pre>` with `l:copyButton`.
- **Alternatives considered**: Ansible snippet — out of scope per spec.

## R-21 Testing approach

- **Decision**:
  - Unit tests (JUnit 5, `core/src/test/java/jenkins/agentpools/`): name normalisation, label composition/protection, token hashing/verification/expiry, throttle window, allow-list matching, hook response parsing, activity log compaction.
  - Integration tests (`test/src/test/java/jenkins/agentpools/`, JUnit 5 `@WithJenkins` / `JenkinsRule` from `jenkins-test-harness` 2587.*, which is the style most `test/` classes use): REST enrollment via `JenkinsRule.WebClient`/`java.net.http`, permission matrix with `MockAuthorizationStrategy` + `JenkinsRule.DummySecurityRealm` groups, CLI via `CLICommandInvoker`, real agent connection with `InboundAgentExtension` (WebSocket) and Freestyle builds routed by label expression (`workflow-job` is not on the `test/` module's classpath, so routing for Pipeline jobs is covered by the manual quickstart and the acceptance test harness, not by core tests), restart persistence via `JenkinsSessionExtension`, concurrency (300 / 1,000 parallel enrollments with a `CountDownLatch` start gate), hook tests with an embedded `com.sun.net.httpserver.HttpServer` (JDK) as fake inventory service, retention with a 1-minute retention and `ComputerRetentionWork` triggered directly.
  - Frontend: no new webpack code ⇒ no new Vitest tests; Jelly views covered by `JenkinsRule` HtmlUnit page assertions.
  - Quality gates: `mvn spotless:apply`, SpotBugs (core runs it in `-Pquick-build`-less builds), `yarn lint` unaffected.
- **Rationale**: Matches existing test layout (`test/src/test/java/jenkins/agents`, `.../security`) and harness version in `test/pom.xml`.

## R-22 Remote root default per OS

- **Decision**: If the pool's remote root is the untouched default and the machine reports `os` matching `windows` (case-insensitive prefix), use `C:\jenkins\agent`; otherwise `/home/jenkins/agent`. An explicitly configured pool remote root is used for all OSes.
- **Rationale**: FR-002 default wording.

## R-23 Activity visibility and escaping

- **Decision**: Activity entries are exported with `@Exported` fields; the hook response body field is exported via a getter that returns `null` unless `hasMaintainerAccess()`. Facts and all machine-supplied strings are rendered with Jelly's default escaping (`${…}` in escape-by-default Jelly) and never with `<j:out>`; the JSON API escapes via Stapler.
- **Rationale**: FR-033, FR-043, FR-044.

---

All Technical Context items are resolved; no `NEEDS CLARIFICATION` remains.
