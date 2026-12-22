# Research: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pool-enrollment` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Nobody was available for clarification. Every decision below was taken from the spec, its Assumptions section, and the existing Jenkins core code in this checkout. Each one is recorded as Decision / Rationale / Alternatives considered.

---

## R-00 Constitution gates

- **Decision**: `.specify/memory/constitution.md` is an unfilled template. The Constitution Check in plan.md uses the repository's own rules instead: existing layout and stack, no new dependencies, `@Restricted` API hygiene, Jenkins security practices, `JenkinsRule` tests, backwards compatibility, localisation, simplicity.
- **Rationale**: The template contains no enforceable principles. The repo's CONTRIBUTING rules and build checks (SpotBugs, access-modifier-checker, Spotless) are the real gates a core change must pass.
- **Alternatives considered**: Writing a constitution now. Rejected because that is the separate `/speckit-constitution` step and outside this step's scope.

## R-01 Where the feature lives

- **Decision**: Put the feature in Jenkins **core** (`core/src/main/java/jenkins/agents/pools`). Do not make it a plugin.
- **Rationale**: The user asked for it to be built in this repository. FR-001 also requires links from Manage Jenkins, the Nodes page and the dashboard, and FR-039 makes it "on by default". The package sits next to `jenkins.agents.CloudSet` and `WebSocketAgents`.
- **Alternatives considered**: A separate plugin module, which conflicts with "use the repository's existing structure". Spreading the classes across `hudson.slaves`/`hudson.model`, which conflicts with the convention that new code goes under `jenkins.*`.

## R-02 Pool agents are ordinary inbound WebSocket agents

- **Decision**: An enrolled agent is a `hudson.slaves.DumbSlave` with these settings:
  - launcher: `JNLPLauncher` with `setWebSocket(true)` and `RemotingWorkDirSettings` enabled
  - `Node.Mode.EXCLUSIVE` (FR-004)
  - `RetentionStrategy.Always`
  - `numExecutors` and `labelString` computed per FR-022 and FR-023
  - `remoteFS` = the pool's remote root, or `C:\jenkins\agent` when the request has `os=windows` and the pool keeps the default

  The connection secret returned is `JnlpAgentReceiver.SLAVE_SECRET.mac(name)`, the same value `SlaveComputer.getJnlpMac()` gives. Agents connect through the existing `/wsagents` endpoint (`WebSocketAgents`).
- **Rationale**: FR-034 says pool agents are ordinary agents with no remoting changes. The inbound secret is an HMAC of the node name, so the name alone determines the secret. That is why name protection (R-07) is the main security boundary.
- **Alternatives considered**:
  - A new `Slave` subclass `PoolAgent`. Rejected: it adds serialisation and compatibility burden, and nodes would break if the feature were disabled.
  - The TCP inbound port. Rejected: the spec requires the WebSocket transport, which also works behind HTTP-only proxies.

## R-03 Membership is authoritative on the pool side

- **Decision**: Each pool persists a `MembershipStore` (`agents.xml`) that maps node name to a `PoolMembership` record (token id, enrolledAt, facts, keep, lastBuild, firstBuildSeen). A node is a pool agent if and only if this record exists. Nothing stored on the node itself (properties, description, labels) is ever trusted as proof of membership. A `NodeListener` keeps the records honest:
  - `onDeleted` drops the record.
  - `onUpdated` that renames a node drops the record (rename = leave pool) and writes Activity.
  - At startup (`@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)`), records whose node no longer exists are dropped.
- **Rationale**: This meets FR-033 (membership cannot be changed through node configuration) and FR-020 (hand-made nodes are never pool agents). A hand-made node can never have a record, because records are only created by `EnrollmentService` at the moment `Nodes.addNodeIfAbsent` succeeds.
- **Alternatives considered**: A `NodeProperty` marker. Rejected because `update-node`, `config.xml` POST and the node configure form can all add or remove properties (see Complexity Tracking in plan.md).

## R-04 Enrollment endpoint, authentication and CSRF

- **Decision**:
  - The endpoint is `POST {rootUrl}agent-enrollment/{pool}`, served by `EnrollmentAction`, an `UnprotectedRootAction` with `getUrlName()` returning `"agent-enrollment"` (or `null` when the feature is disabled). Its nested `CrumbExclusion` covers exactly the `/agent-enrollment/` prefix.
  - The token is read only from `Authorization: Bearer <token>`. If the query string has `token`, `access_token` or `secret`, the request is rejected with `400 token_in_url` and the value is not evaluated.
  - The handler never looks at `Jenkins.getAuthentication2()`, so session cookies and Basic auth are ignored (FR-015). Privileged work runs inside `ACL.as2(ACL.SYSTEM2)`. Activity attributes the work to the token and its creator, not to a user.
  - Unknown pool, unknown/expired/revoked/wrong-pool token and missing header all return the same `401 {"error":"unauthorized"}`. The token is still hashed on the unknown-pool path so timing is the same.
- **Rationale**: Jenkins' `BasicHeaderProcessor` only handles `Basic`, so a `Bearer` header passes through the filter chain untouched. The same `UnprotectedRootAction` + `CrumbExclusion` pattern already exists in `jenkins.security.csp.impl.ReportingAction`.
- **Alternatives considered**: Nesting the endpoint under `/agent-pools/<pool>/enroll`. Rejected because `/agent-pools` is a protected `RootAction` that requires Overall/Read. Reusing API tokens of a service user. Rejected because that is the admin-token pattern the feature replaces.

## R-05 Token format, storage and display

- **Decision**:
  - **Value**: 24 bytes from `SecureRandom` (192 bits), base64url without padding. That is 32 characters from `[A-Za-z0-9_-]`. The display prefix is the first 6 characters.
  - **Stored form**: the SHA-256 hex hash, as `ApiTokenStore` does. Lookup is by hash in a per-pool `ConcurrentHashMap<String, EnrollmentToken>`, and the final comparison uses `MessageDigest.isEqual`.
  - **Default token**: also stores its value as a `hudson.util.Secret`, encrypted at rest by Jenkins. Only `AgentPool.getDefaultTokenValueForBootstrap()` reads it, and only after a maintainer/admin check. On rotation, the old default keeps its hash, so it stays valid until expiry, but its `Secret` is cleared and it can no longer be viewed.
  - **TTL**: an enum `TokenTtl {ONE_HOUR, ONE_DAY, SEVEN_DAYS}`, default `ONE_DAY`. The CLI accepts `1h|24h|7d`. Any other value, including `0`, is rejected with a message listing the allowed values (FR-008, US3-4).
  - **Max uses**: 1 to the pool ceiling. A larger value is **rejected** with a message giving the ceiling. The spec allows rejecting or capping; rejecting is explicit and predictable.
- **Rationale**: Hashing means a copy of `$JENKINS_HOME` does not leak working tokens. 192 bits is well above the 128-bit minimum in FR-009.
- **Alternatives considered**: A constant `jpe_` prefix for secret scanners. Rejected because the "first 6 characters" display would then be the same for every token. A pattern for scanners can be added later without format changes, since the length and alphabet are fixed. Storing all tokens encrypted. Rejected because it makes every token recoverable, which contradicts "shown once".

## R-06 Default-token use limit

- **Decision**: The default token has **no cumulative use cap**. It is limited only by the pool ceiling (live members plus in-flight reservations). Ordinary tokens have a cumulative use cap of 1 to the ceiling.
- **Rationale**: The spec says the default token "allows enrollments up to the pool ceiling". Read as a cumulative cap, an autoscaling group with churn would use it up within the 7 days, which defeats User Story 4. Reading it as "bounded by the ceiling" keeps the safety property: the pool can never exceed its ceiling.
- **Alternatives considered**: A cumulative cap equal to the ceiling at creation. Rejected because ASGs would stall mid-week.

## R-07 Agent name resolution and protection

- **Decision**:
  - **Normalisation** (FR-018): take `name`, else `hostname`, else nothing. Lower-case it. Replace every character outside `[a-z0-9.-]` with `-`. Trim leading/trailing `-` and `.`.
  - **Fallback**: if the result is empty, longer than 64 characters, equal to `built-in`/`master`/`.`/`..`, or fails `Jenkins.checkGoodName`, use `<pool>-<8 lowercase hex>` from `SecureRandom`. If that name is taken, generate another (at most 5 tries, then `409 name_conflict`).
  - **Same name, two machines**: enrollments that resolve to the same name are serialised with a per-name lock (`ConcurrentHashMap<String, ReentrantLock>` with reference counting, or a 256-way striped lock). No pool-wide lock is involved.
  - **Decision table** (evaluated under the name lock):

    | Existing node with that name | Result |
    |---|---|
    | none | create with `Nodes.addNodeIfAbsent`; `false` ⇒ treat as conflict and re-evaluate once |
    | member of **this** pool, computer offline and not connecting | reuse: rebuild the node with the same name, `Nodes.replaceNode`, refresh membership; no new ceiling slot |
    | member of this pool, online or connecting | `409 agent_already_connected`; node untouched |
    | member of pool X, offline, X allows promotion to this pool | move: replace node, move record X→this, Activity in both; takes a ceiling slot in this pool |
    | member of pool X, otherwise | `409 name_conflict`; nothing disclosed |
    | not a pool member (hand-made, cloud, built-in) | `409 name_conflict`; nothing disclosed |

  - The response for `name_conflict` is the same whether the node is hand-made or in another pool.
- **Rationale**: This covers FR-018 to FR-021 and the related edge cases. Lower-casing makes `Build-17` and `build-17` the same machine, which matches the "same machine" intent, and hostnames are case-insensitive. Since the secret is derived from the name (R-02), returning a secret for any node outside the decision table's "reuse" and "move" rows would leak it. Those are the only rows that return a secret.
- **Alternatives considered**: Keeping the original case. Rejected because it can create near-duplicate nodes. A pool-wide lock. Rejected by FR-017.
- **Known pre-existing behaviour**: if a node is deleted and later re-created with the same name, the inbound secret is identical, because it is an HMAC of the name. A machine that still holds the old secret could connect to the new node. This is existing Jenkins behaviour for all inbound agents, and changing remoting/secret derivation is out of scope. It is documented in the quickstart's security notes.

## R-08 Atomic reservations without a pool-wide lock

- **Decision**:
  - `EnrollmentToken` holds `used` (confirmed) and `inFlight` counters, changed inside `synchronized (token)` blocks that do no I/O. `tryReserve()` succeeds iff the token is not revoked, not expired, and `used + inFlight < maxUses` (no cap for the default token).
  - `AgentPool` holds `reservedSlots` inside a short `synchronized (slotsLock)`. `tryReserveSlot()` succeeds iff `members.size() + reservedSlots < ceiling`, and it is skipped for reuse of an existing member.
  - A reservation is an `AutoCloseable Reservation` released in `finally` unless `confirm()` was called. `confirm()` moves token `inFlight→used` and turns the slot into membership.
  - Because the final name is not known until after the hook, the ceiling slot is reserved optimistically at step 2 and released if step 4 resolves to "reuse".
  - Pool deletion sets `closed=true` under `slotsLock`, which makes later reservations fail. An enrollment that created a node after `closed` became true removes that node before responding with `401` (edge case "pool deleted during enrollment").
- **Rationale**: These critical sections are microseconds long, so the work stays parallel (SC-002). The hook runs between reservation and confirmation with no lock held (FR-017, SC-004). Order of errors: if the token is used up, the response is `409 token_used_up`; if the pool is full, `409 pool_full`. The token is reserved first, so a valid token at a full pool reports `pool_full`.
- **Alternatives considered**: `AtomicInteger` CAS loops. They are equivalent but harder to keep consistent across two counters plus the revoked/expired state. Incrementing at the end, as the PRD had it. Rejected because concurrent requests overshoot (spec Assumptions).

## R-09 Persistence and write amplification

- **Decision**:
  - `config.xml` is saved synchronously on settings changes.
  - `tokens.xml`, `agents.xml` and `activity.xml` are each saved through a per-pool `jenkins.util.AtmostOneTaskExecutor`, which coalesces bursts into one write.
  - **Exception**: when the confirmed token has `maxUses == 1`, the enrollment waits for the `tokens.xml` save before responding, so a crash cannot make a single-use token reusable.
  - Nodes are saved by `Nodes` as today.
  - All files use `XmlFile` with `Jenkins.XSTREAM2`, with aliases for the new types. `AgentPool` gets a `readResolve` to initialise transient counters.
- **Rationale**: 300 concurrent enrollments would otherwise cause 300 full rewrites of each file. The single-use exception protects the strongest guarantee. For multi-use tokens, a lost increment after a crash is bounded by the coalescing interval and is acceptable.
- **Alternatives considered**: A database. Rejected because Jenkins core has none. Saving everything synchronously. Rejected because it does not meet SC-002/003.

## R-10 Admission hook: transport and SSRF controls

- **Decision**:
  - **Client**: `ProxyConfiguration.newHttpClientBuilder().followRedirects(HttpClient.Redirect.NEVER).connectTimeout(10s)`, so the instance proxy is honoured (FR-029). Each request has `timeout(10s)` and an overall deadline of 10 s that covers redirects.
  - **Redirects**: handled manually, at most 3 hops, and only to the same scheme, host and port. Any other redirect counts as a hook failure (US7-5).
  - **Response body**: read through a 64 KB bounded subscriber. Anything larger is a failure.
  - **Destination checks** (`DestinationPolicy`) run on save, on Test and before every hop:
    1. The scheme is `http` or `https`.
    2. The host matches an entry in `AgentPoolsConfiguration.approvedDestinations`: an exact host or `*.suffix`, with an optional `:port`.
    3. **Every** address returned by `InetAddress.getAllByName(host)` is rejected if it is loopback, any-local, link-local (169.254/16, fe80::/10), multicast, `100.100.100.200`, `fd00:ec2::254`, or `metadata.google.internal`/`metadata` by name. A literal-IP host is checked directly.
    4. The shared secret is sent only when the scheme is `https`. An `http` hook URL with a secret is rejected on save.
  - **Authentication of hook calls**: header `X-Jenkins-Pool-Signature: sha256=<hex HMAC of body with the shared secret>` plus `X-Jenkins-Pool-Timestamp`. The secret itself is never sent.
  - **Test hook**: `@POST doTestHook` with a maintainer check. It returns status, latency, parsed decision and, for invalid answers, a body excerpt of at most 2 KB, escaped and with no headers.
- **Rationale**: FR-027 to FR-030, US7-4/5/6. With the instance proxy, DNS is resolved by the proxy and the address check covers only the direct connection. The admin allow-list still applies by host name, and that is the main control.
- **Alternatives considered**: Sending the secret as a bearer header. Rejected: an HMAC signature proves integrity and freshness and does not reveal the secret to a compromised intermediary. Pinning the resolved IP to stop DNS rebinding. Not possible with JDK `HttpClient` without a custom resolver. The residual risk is bounded by the admin allow-list and documented.
- **Test seam**: `DestinationPolicy` reads the `@Restricted(NoExternalUse.class)` system property `jenkins.agents.pools.DestinationPolicy.allowLoopbackForTesting` (default `false`), so integration tests can run a hook server on localhost. A controller administrator must set it explicitly on the JVM command line, which is the same trust level as the many existing `SystemProperties` escape hatches.

## R-11 Hook concurrency and thread usage

- **Decision**: The Jetty request thread waits on `HttpClient.sendAsync(...).get(deadline)` with no lock held. A per-pool `Semaphore` (default 64 permits, system property `jenkins.agents.pools.EnrollmentService.maxConcurrentHookCalls`) limits outstanding hook calls. Waiting for a permit is part of the 10 s deadline, and running out of time is a hook failure handled by the *if unreachable* setting.
- **Rationale**: SC-004 is about other machines not being delayed. Without locks, the only shared resource is Jetty's thread pool (200 threads by default), and the semaphore stops one slow hook from using all of it.
- **Alternatives considered**: Servlet async (`startAsync`) for the endpoint. Rejected for v1 because Stapler web methods are synchronous by convention and the gain is marginal at the target scale. It can be revisited later.

## R-12 Labels and allowed labels

- **Decision**:
  - **Valid label** (reported, hook-returned, pool, allowed): matches `^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$` and, as a cross-check, `Label.parseExpression(s) instanceof LabelAtom`. Requests with invalid reported labels get `400 invalid_request` (edge case "Oversized or malformed requests").
  - **Allowed-label patterns**: a label name, or a pattern containing `*` as "any run of characters". A pattern is compiled as quoted segments joined by `.*`, anchored, case-sensitive.
  - **Final labels**: `poolLabels ∪ filter(reported) ∪ filter(hookLabels) ∪ filter({os, arch})`. Duplicates are removed, the order is stable, and the result is joined with spaces as the node's `labelString`. Each dropped label creates one Activity entry `LABELS_DROPPED` listing all dropped labels. Labels are fully recomputed on every enrollment (US5-1).
  - **Changes to pool labels**: pool labels must all match the allowed patterns (US5-3). Saving pool labels rewrites `labelString` on every current member and calls `Jenkins.trimLabels`, so the change applies immediately without reconnecting (FR-007). Executor and remote-root changes are written to the node too, but take effect on the next connection or enrollment, as `numExecutors` changes do for any agent today.
- **Rationale**: Single label atoms only, with no operators, as the spec's edge cases require.
- **Alternatives considered**: Full glob/regex in allowed labels. Rejected because simple `*` is what the spec asks for and avoids ReDoS.

## R-13 Permissions model

- **Decision**:
  - **Readers**: everything under `/agent-pools/` requires `Jenkins.READ` (the `RootAction` default).
  - **Administrators**: `Jenkins.ADMINISTER` is required to create or delete a pool and to change ceiling, maintainers, allowed labels, maximum executors and promotion targets. `Jenkins.MANAGE` is not enough, because these settings govern security boundaries.
  - **Maintainers**: a user qualifies if `IdStrategy.equals(user.id, auth.getName())` for a listed user, using the security realm's user `IdStrategy`, or if one of `auth.getAuthorities()` matches a listed group under the group `IdStrategy`. Anonymous and SYSTEM are never maintainers. Administrators pass every maintainer check.
  - **Settings form**: a single page for everyone. Admin-only fields are shown read-only to maintainers. On submit, `AgentPool.doConfigSubmit` rejects the request with 403 if a non-admin changed any admin-only field (US2-2), instead of silently ignoring it.
  - **Enforcement**: all checks are in `PoolPermissions` and used by Stapler methods, CLI commands and `@Exported` getters alike (FR-035 "same permissions as the UI").
  - **No new `Permission` objects**: maintainership is per pool and stored on the pool, which matches the spec. Matrix-based permissions cannot express "maintainer of pool X" without folder-like scoping, which is out of scope.
- **Alternatives considered**: A new permission group `AgentPool.MAINTAIN` granted through the authorization strategy. Rejected because it cannot be scoped per pool in core.
- **Former maintainers' tokens**: the Tokens tab flags a token "creator no longer a maintainer" when `PoolPermissions.isMaintainer(User.getById(creator).impersonate2())` is false. Failures such as an unknown user, or a realm that cannot impersonate, also set the flag.

## R-14 Retention and removal

- **Decision**:
  - `PoolRetentionWork` is an `AsyncPeriodicWork` that runs every 60 s. For each member whose computer is offline, it keeps the time the agent was first seen offline (in memory, and also derived from `Computer.getOfflineCauseReason`/connect time). When `now − offlineSince > retention` and `!keep`, it calls `Nodes.removeNode` as `SYSTEM2` and writes Activity `AGENT_REMOVED (retention)`.
  - Offline timers reset on restart, so a restart gives agents a fresh retention window. That is the safe direction.
  - Removal by a maintainer (UI or `remove-pool-agent`) first checks that the node is a member of *this* pool (US9-2). It disconnects (`Computer.disconnect`) and then removes.
  - *Remove agents enrolled with this token* iterates the members whose `tokenId` matches.
- **Rationale**: Using periodic work instead of a custom `RetentionStrategy` on the node keeps working even if an admin edits the node's retention strategy, and avoids storing pool-specific types inside node XML (consistent with R-03).
- **Alternatives considered**: `CloudRetentionStrategy`. Rejected because it removes idle *online* agents, which is a different semantic.

## R-15 Default token rotation

- **Decision**: `DefaultTokenRotationWork` is an `AsyncPeriodicWork` that runs every hour. A pool whose current default token expires within 24 hours gets a new default token: 7-day TTL, no cumulative cap (R-06), `Secret` stored. The previous one is demoted (`isDefault=false`, `Secret` cleared) and stays valid until it expires. Activity records `TOKEN_ROTATED`. A pool created without a default token, for example after a restore, gets one at the next run.
- **Rationale**: FR-010, US4-3. Hourly checks with a one-day lead leave plenty of margin.
- **Testability**: every time-dependent class (token expiry, rotation, retention, rate limiter, activity timestamps) reads time from a single package-private `java.time.Clock` held by `AgentPoolSet`. Tests replace it with a fixed or advancing clock instead of sleeping.

## R-16 Feature switch

- **Decision**: `AgentPoolsFeature.isEnabled()` reads `SystemProperties.getBoolean("jenkins.agentpools.enabled", true)` once at startup. An `@Extension ExtensionFilter` (`AgentPoolsFeature.Filter`) rejects every extension whose class is in `jenkins.agents.pools` or its sub-packages when the feature is disabled, except the filter itself. That covers the CLI commands, root actions, management link, crumb exclusion, periodic work, listeners and global configuration. `ComputerSet/index.jelly` shows its link only when `AgentPoolsFeature.isEnabled()`. Existing pool agents remain ordinary nodes, and pool data on disk is left alone.
- **Rationale**: FR-039 requires "not found" everywhere. Filtering extensions removes the URLs (404) and CLI commands ("No such command") without scattering checks through the code. `ExtensionFilter` is the documented core mechanism for this.
- **Alternatives considered**: Checking `isEnabled()` in each class. Rejected as error-prone, since one missed check exposes the endpoint.

## R-17 Abuse limits and rate limiting

- **Decision**:
  - **Failed-attempt limiter**: `FailedAttemptLimiter`, keyed by `req.getRemoteAddr()`, which already reflects `X-Forwarded-For` when the admin configures Jetty's forwarded-request handling. Never parse the header ourselves.
    - Allow 10 failures (401/400) per source in a sliding 60 s window. After that, return `429 rate_limited` with `Retry-After: 300` for 5 minutes.
    - Store the data in a `ConcurrentHashMap` that `PoolRetentionWork` prunes, capped at 10,000 sources (oldest evicted).
    - Write one Activity entry per block (`SOURCE_BLOCKED`) for the pool named in the URL, if it exists, and a `WARNING` log line. Never log the token.
    - Limits are tunable through `SystemProperties` (`jenkins.agents.pools.FailedAttemptLimiter.maxFailures`, `.windowSeconds`, `.blockSeconds`).
  - **Request limits**:
    - `Content-Type` must be `application/json`. Any other content type returns `400 invalid_request`.
    - The body is read through a bounded stream and rejected above 64 KB (`413` is not used; the spec's error table gives `400`).
    - Labels: at most 50. Facts: at most 50, string values only, each ≤ 1 KB. Keys must match `^[A-Za-z0-9._-]{1,64}$`.
    - `executors` must be an integer from 1 to `maxExecutors`.
    - `name`, `hostname`, `os`, `arch` and `java` are strings of at most 255 characters.
- **Rationale**: FR-025 and the edge cases. The spec leaves exact numbers open, and these are conservative defaults that are easy to tune.

## R-18 Activity log

- **Decision**: An `ActivityLog` per pool, held as an `ArrayDeque<ActivityEntry>` capped at 5,000 (oldest dropped) and guarded by a short lock. It is persisted to `activity.xml` through `AtmostOneTaskExecutor`.
  - **Entry types**: `ENROLLED`, `RE_ENROLLED`, `MOVED_IN`, `MOVED_OUT`, `REFUSED`, `LABELS_DROPPED`, `HOOK_CALLED`, `HOOK_BYPASSED`, `TOKEN_CREATED`, `TOKEN_REVOKED`, `TOKEN_ROTATED`, `AGENT_REMOVED`, `AGENT_KEEP_CHANGED`, `SOURCE_BLOCKED`, `POOL_SETTINGS_CHANGED`.
  - **Restricted fields**: `hookExcerpt` (≤ 2 KB) is shown only to maintainers and administrators. The Jelly view and the `@Exported(skipNull = true)` getter return `null` for others.
  - **Display**: all machine-supplied strings are rendered with Jelly escape-by-default and truncated (FR-026).
- **Rationale**: FR-037 and SC-006. Each enrollment entry carries the token's note, its prefix, and the creator's user id.

## R-19 Executor usage (Overview) and metrics

- **Decision**:
  - **Executor usage**: `PoolLoadStatistics extends LoadStatistics`, computed over the pool's member computers (busy/idle/online executors) and ticked by a pool-specific `PeriodicWork` every `LoadStatistics.CLOCK`. The Overview shows the `HOUR`/`MIN` time series for the last 24 hours using the existing load-statistics graph rendering (`hudson/model/LoadStatistics` views).
  - **Metrics**: "existing metrics hooks" in core means the extension-point/listener pattern, since core has no metrics library. A public `AgentPoolListener implements ExtensionPoint` gets callbacks `onEnrolled(pool, agent, Duration)`, `onRefused(pool, reasonCode)`, `onHookCalled(pool, status, Duration)`, `onFirstBuild(pool, agent, Duration sinceEnrollment)` and `onAgentRemoved(pool, agent, reason)`. "Agents per pool" is available from `AgentPool.getAgentCount()`/`getOnlineCount()`. The metrics plugin, or any other plugin, can turn these into Dropwizard metrics. Listeners are called through `jenkins.util.Listeners.notify`, so a failing listener cannot break enrollment.
  - **Time from enrollment to first build**: `PoolRunListener.onStarted` checks whether the executor's node is a pool member without `firstBuildSeen`, fires `onFirstBuild`, and records `lastBuild`.
- **Rationale**: FR-005, FR-038. No new dependency is needed.
- **Alternatives considered**: Adding `io.dropwizard.metrics` to core. Rejected because it is a new dependency and the metrics plugin already exists.

## R-20 Web UI structure

- **Decision**:
  - **Pages**: `AgentPoolSet` (`/agent-pools/`) has an `index.jelly` with an `l:app-bar` and a design-library `jenkins-table` (name, labels, online/ceiling), plus a *New pool* button for admins. Each `AgentPool` page uses `l:layout` with `l:side-panel` tasks for **Overview, Agents, Tokens, Bootstrap, Activity, Settings**. These tabs are separate URLs, the core convention for `Computer`/`Job` pages. The Tokens task is rendered only for maintainers and admins, and its URL returns 403 for others.
  - **Copy buttons**: `l:copyButton` for snippets and the one-time token display.
  - **State changes**: all of them are `@POST`/`@RequirePOST` forms with crumbs.
  - **Links**: Manage Jenkins gets the `AgentPoolsLink` `ManagementLink` (url `agent-pools`, category `CONFIGURATION`, `Jenkins.READ`), which resolves through `ManageJenkinsAction`'s `StaplerFallback` to the root action. The dashboard side panel gets `AgentPoolSet.getIconFileName()` non-null for users with Read. The Nodes page gets an app-bar button in `ComputerSet/index.jelly`.
- **Rationale**: FR-001, FR-005. These follow existing core patterns, for example `CloudsLink` and `CloudSet`.

## R-21 Bootstrap snippets

- **Decision**: There are four Jelly fragments, each rendering one text block into a `<pre>` with a copy button. The controller URL comes only from `Jenkins.get().getRootUrl()` (the configured value). If that is not configured, the tab shows an error telling the admin to set it, and the enrollment endpoint returns `503 {"error":"root_url_not_configured"}`, never a Host-header-derived URL.
  - **Common flow**: `curl -fsS -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' --data @- "$URL/agent-enrollment/$POOL"`, then download `$URL/jnlpJars/agent.jar`, then `java -jar agent.jar -url "$url" -name "$name" -secret @secret-file -webSocket -workDir "$workDir"`. The secret is written to a `0600` file instead of the command line, so it does not appear in `ps`.
  - **Snippet specifics**:
    - cloud-init: `packages: [jq, openjdk-21-jre-headless, curl]`.
    - systemd: a oneshot enroll script plus a service.
    - Kubernetes DaemonSet: an `initContainer` enrolls with `nodeName` as the hostname and writes to an `emptyDir`; the main container uses the `jenkins/inbound-agent` image. The token comes from a Kubernetes `Secret` that the snippet also defines.
    - Windows service: PowerShell `Invoke-RestMethod`, a scheduled task or `sc.exe` wrapper, and `C:\jenkins\agent`.
  - **Who sees the token**: maintainers and admins get the current default token. Everyone else gets the literal placeholder `<ENROLLMENT_TOKEN>`.
- **Rationale**: FR-013, FR-014 and the dependency note ("curl + agent.jar … until remoting ships `-enroll`").

## R-22 Pool deletion

- **Decision**: `AgentPool.doDoDelete`, `@POST` and admin only, runs these steps in order:
  1. Set `closed` (R-08).
  2. Revoke every token.
  3. For each member record: disconnect the computer, then `Nodes.removeNode`. This applies to members only (FR-006).
  4. Remove the pool from `AgentPoolSet` and delete `$JENKINS_HOME/agent-pools/<name>/`.
  5. Remove the pool's name from other pools' `promotionTargets` lists and save them.
- **Rationale**: US2-4 and the edge case "pool deleted during enrollment".

## R-23 CLI

- **Decision**: Four `@Extension CLICommand` subclasses in `jenkins.agents.pools.cli`, using args4j `@Argument`/`@Option`. They delegate to the same `AgentPool`/`TokenStore` methods as the UI, so permission checks are identical.
  - `create-enrollment-token` prints only the token value on stdout. Metadata goes to stderr.
  - `revoke-enrollment-token` matches the prefix against **active** tokens. It exits with code 3 if no token matches, and refuses with exit code 3 and a message if more than one matches.
  - `list-agent-pools` prints one row per pool readable by the caller: name, online/ceiling, labels.
- **Rationale**: FR-035. This follows the existing conventions in `hudson.cli`, such as `DeleteNodeCommand`.

## R-24 Name validation for pools

- **Decision**: A pool name must match `^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$`, which is 1 to 64 characters, lowercase letters, digits and hyphens, with no leading or trailing hyphen. It must be unique within `AgentPoolSet`. `../x` and `My Pool` are rejected with a form-validation message (`doCheckName`) and again server-side on submit (US2-5).
- **Rationale**: FR-002. This also makes the name safe as a URL segment and a directory name.

## Summary of resolved unknowns

| Topic | Resolution |
|---|---|
| Constitution gates | R-00 |
| Where code lives / structure | R-01, plan.md |
| Agent type and transport | R-02 |
| Membership storage | R-03 |
| Endpoint URL, auth, CSRF | R-04 |
| Token format, TTL, cap | R-05, R-06 |
| Name rules and takeover protection | R-07 |
| Concurrency | R-08, R-11 |
| Persistence | R-09 |
| Hook security | R-10 |
| Labels | R-12 |
| Permissions | R-13 |
| Retention / rotation | R-14, R-15 |
| Disable switch | R-16 |
| Abuse limits | R-17 |
| Activity / metrics / usage | R-18, R-19 |
| UI / snippets / CLI | R-20, R-21, R-23 |
