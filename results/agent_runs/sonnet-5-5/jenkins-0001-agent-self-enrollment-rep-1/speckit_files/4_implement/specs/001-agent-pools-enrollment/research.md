# Phase 0 Research: Agent Pools & Self-Enrollment

The spec has no open `NEEDS CLARIFICATION` markers. The items below resolve the technical unknowns. Where the spec left a choice open, the decision was made without asking anyone.

## R1. Where the code lives and how pool agents are modelled
- **Decision**: New package `jenkins.agentpools` in `core`. A pool agent is a normal `DumbSlave` with `JNLPLauncher(webSocket=true)`, `Node.Mode.EXCLUSIVE` and a `PoolMembership` `NodeProperty`. Pools are not a node subtype.
- **Rationale**: FR-002, FR-015 and FR-022 require ordinary nodes that keep history, workspace and node permissions. Existing label scheduling then works unchanged. EXCLUSIVE mode is set on every create and update, so enrollment cannot change it.
- **Alternatives**: A custom `Slave` subclass (breaks if the feature is disabled and the nodes must stay ordinary; the spec says they do). A plugin (cannot add core CLI, Nodes-page links or the `jenkins.agentpools.enabled` flag cleanly).

## R2. Token format and storage
- **Decision**:
  - 32 random bytes from `SecureRandom`, rendered as 43-character base64url, with a fixed `jap_` prefix for secret scanners.
  - Stored as SHA-256 hex plus the first 6 characters of the value (prefix).
  - Lookup computes the hash and finds it in a `ConcurrentHashMap<hash, token>` index. Equality is checked with `MessageDigest.isEqual`.
  - The default token additionally keeps its value as `hudson.util.Secret` so Bootstrap can render it (FR-007 exception).
- **Rationale**: With 256 bits of entropy a fast hash is enough, as for the existing API tokens (`ApiTokenStore`). Hash lookup avoids per-token scans and timing leaks.
- **Alternatives**: bcrypt/PBKDF2 (pointless at 256-bit entropy, and too slow for 300 concurrent enrollments). Storing every token as `Secret` (violates FR-007).
- **Prefix note**: "first 6 characters" are taken from the random part after `jap_`, so they distinguish tokens. `revoke-enrollment-token` matches on that prefix, and the CLI refuses an ambiguous one (US10.2).

## R3. Exact limits under concurrency without a pool-wide lock (FR-017)
- **Decision**: A two-phase reservation.
  1. Under a short per-token lock and a short per-pool lock (taken in a fixed order, token then pool, no I/O inside), enrollment *reserves* a token use and an agent slot. Reservations are `AtomicInteger`-style counters in memory: `reservedUses` and `reservedSlots`. A reserved slot is counted as `agents + reserved`.
  2. Hook call, name resolution against the node list, and node creation or update run unlocked.
  3. On success, the reservation converts to a committed use and the pool membership is persisted.
  4. On any failure, the reservation is released in a `finally` block. Neither a use nor a slot is consumed (spec Assumptions, Edge Cases).
- **Order**: Spec FR-013 puts the hook after the capacity check, and the hook can refuse, so the reservation is taken *before* the hook and released if it refuses. Capacity is therefore checked early and made exact.
- **Name uniqueness**: A `ConcurrentHashMap<String, Object>` of in-flight names serialises only enrollments resolving to the *same* name (Edge Case "two simultaneous enrollments, same name"). `Jenkins.addNode` is also synchronised internally by `Nodes`, and the existing-node check is repeated under the name lock.
- **Returning agents**: An existing pool agent re-enrolling does not take a slot (Assumptions). It still takes a token use.
- **Rationale**: Locks are held for microseconds. A slow hook only delays its own request.
- **Alternatives**: A pool-wide `synchronized` enrollment (violates the performance goal). Optimistic count-then-save (allows overrun).
- **Counting agents**: The pool's agent count is derived from `Jenkins.getNodes()` filtered by `PoolMembership`, cached per pool and invalidated by an `ItemListener`/`ComputerListener`-style node-change hook. Reservations cover the window before the node exists.

## R4. Unauthenticated endpoint
- **Decision**: `EnrollmentEndpoint implements UnprotectedRootAction` at `/agent-pools-enroll/`, handling `POST /agent-pools-enroll/<pool>/enroll`. It reads `Authorization: Bearer <token>` and a JSON body, and replies with JSON. A Stapler `@RequirePOST`-free method is used and the endpoint is added to CSRF exclusions the same way `WebSocketAgents` is. It uses the same pattern as `jenkins.agents.WebSocketAgents` and `HealthCheckAction`.
- **Details**:
  - Content type must be `application/json` (else 400/415 style JSON error).
  - Body is capped at 64 KiB (413) by a bounded stream read.
  - At most 64 labels and 32 facts, with value length caps (400).
  - The controller URL is `JenkinsLocationConfiguration` root URL. If it is unset, the response is a 500-class JSON error `no_root_url` (no guessing from the Host header, which would be attacker-controlled).
  - With the flag off, the action's `getUrlName()` returns `null`, so enrollment gives 404 (US8.3).
- **Rationale**: Matches the spec (no user, session or CSRF) and existing core conventions. It works behind proxies because it uses the configured root URL.
- **Alternatives**: Authenticating through a dedicated Jenkins user and API token (spec forbids a user). A servlet filter (less conventional here).

## R5. Failure throttling (FR-019)
- **Decision**: `FailureThrottle` is a bounded Caffeine-free `ConcurrentHashMap` (LRU via `LinkedHashMap` under a lock, 10,000 entries) of sliding-window counters keyed by the remote address. The address is `req.getRemoteAddr()`. `X-Forwarded-For` is only honoured if the admin's proxy setting already makes the servlet container rewrite the address.
- **Policy**: 10 failures per source per 5 minutes, then 429 with `Retry-After` until the window clears. Successful enrollments do not count. The 429 error code is added to the contract, since FR-018 does not list it and throttling needs a status.
- **Rationale**: With 256-bit tokens guessing is already infeasible. The throttle is a defence in depth and limits log and CPU abuse. A throttled request is rejected before the token lookup so timing cannot be probed.
- **Alternatives**: Global throttling (lets one attacker block legitimate scale-out). A new third-party cache library (rule: no new dependencies).

## R6. Admission hook and SSRF (FR-023 to FR-025)
- **Decision**: `HookClient` uses `java.net.http.HttpClient` with `followRedirects(NEVER)`, a proxy selector from `ProxyConfiguration`, and a connect and request timeout totalling 10 s. It follows up to 3 redirects manually. Before each hop `DestinationGuard` checks:
  - the scheme (`http`/`https` only);
  - that **every** address the host resolves to is not loopback, link-local (`169.254/16`, `fe80::/10`), unspecified, multicast, private/ULA (`10/8`, `172.16/12`, `192.168/16`, `fc00::/7`), CGNAT `100.64/10`, or the metadata addresses (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`), including IPv4-mapped IPv6 forms.
  The connection is made to the already-validated IP, with the original host name kept for SNI and `Host`. This prevents DNS rebinding between check and connect. With a configured proxy, the proxy host is trusted and the target host is still validated by name and by a resolved address.
- **Administrator allow-list**: `AgentPoolsConfiguration.allowedHookDestinations` holds host or CIDR entries that skip the block. The check applies to the first call, every redirect and Test hook.
- **Secret**: Sent as `X-Agent-Pool-Secret` (and an HMAC-SHA256 signature header over the body, `X-Agent-Pool-Signature`) only when the request host and port equal the configured host and port. It is removed on any redirect hop that changes host. It is stored as `Secret`, and the config form shows it as a password field that is never pre-filled.
- **Response handling**: Reads at most 64 KiB. Expected is 200 JSON `{allow, reason, labels}`. Anything else (timeout, I/O error, non-200, unparseable) is a hook failure, and `onUnreachable` decides: refuse gives 503, allow admits with no hook labels. A well-formed `allow:false` gives 403 with the hook's reason (truncated to 500 characters).
- **Test hook**: Calls with a sample body. It shows status, headers and the first 2 KB of the body, with secret-bearing headers redacted. The Activity entry stores at most 2 KB for non-2xx/unparseable answers (FR-029).
- **Alternatives**: Blocking by hostname patterns (bypassed by DNS). Allowing all and warning (spec forbids).

## R7. Labels and executors (FR-016)
- **Decision**: `LabelComputer` returns the union of pool labels, reported labels, hook labels, OS and architecture. The OS and arch tokens are normalised (lowercase, whitespace removed, so `linux`, `windows`, `x86_64`, `aarch64`).
  - A label is valid if it matches `[A-Za-z0-9._-]+` (so no whitespace and none of `&|!()<>=` or `\`). Maximum 64 characters per label. Invalid ones are dropped and recorded.
  - A label that matches a reserved label (case-sensitive) is applied only if the pool is allowed to use it. This is checked on reported *and* hook labels. Pool-level labels are checked when the maintainer saves settings, and again on enrollment so that later reserved-label changes take effect.
  - Executors: requested, else the pool default. A request of 0, negative or non-numeric is a 400. A request above the cap is clamped and recorded (spec Edge Cases leave "above cap" ambiguous; FR-016 says clamp).
- **Reserved label allowance** is stored per pool, editable by administrators only.

## R8. Persistence and access paths
- **Decision**: `AgentPoolManager` is an `Extension` that loads all `agent-pools/*.xml` at `InitMilestone.JOB_LOADED`. Writes go through `XmlFile.write` (atomic). Each pool saves after any change. Use counts are saved at commit time, so a crash loses at most an uncommitted reservation.
- **Activity** is a separate file per pool, flushed at most once per second (batched) and on shutdown. It is trimmed to 5,000 entries.
- **Pool name rules** (US2.5): `[a-z0-9][a-z0-9-]{0,62}` (URL-safe), unique, and not one of the reserved path words (`new`, `api`, `configure`, `enroll`, `create`, `delete`, `cli`, and so on). It is immutable after creation, because the name is in token scope and node membership.
- **Disabled feature**: With `jenkins.agentpools.enabled=false` the manager loads nothing and registers no UI. Files stay on disk. Existing nodes still carry the (inert) `PoolMembership` property, and its descriptor is not visible.
- **Deleting** a pool removes its agents (`Jenkins.removeNode`, which interrupts builds) and then the file. An enrollment that gets a "deleted" pool in its `finally` removes any node it created.

## R9. Metrics (FR-030)
- **Decision**: `PoolMetrics` holds counters in `LongAdder`s, exposed as a JMX MXBean (`jenkins.agentpools:type=Metrics`): enrollments/min (rolling 1-minute bucket), refusals by reason, hook latency (count, sum, max, last), agents per pool, and enrollment-to-first-build time (recorded by a `RunListener` that looks at the first build on a pool agent).
- **Rationale**: Core ships no metrics library (the Metrics plugin supplies one). JMX is the standard in-core way plugins can pick up (Prometheus/Metrics exporters read MXBeans). It adds no dependency.
- **Alternatives**: Add Dropwizard/Micrometer metrics (new dependency, version alignment with the bom).

## R10. Permissions (FR-026)
- **Decision**: No new global `Permission` is registered. `PoolPermissions` implements the matrix with `Jenkins.READ`, `Jenkins.ADMINISTER`, and a maintainer check that compares the current `Authentication` name and authorities (groups) with `AgentPool.maintainers`, evaluated on every request (so removal takes effect immediately). Methods are `checkRead(pool)`, `checkMaintain(pool)` and `checkAdmin()`.
- **Removing or disconnecting agents** by a maintainer runs the node operation inside `ACL.as2(ACL.SYSTEM2)` only after `checkMaintain(pool)` and after verifying that the node belongs to that pool. Maintainers get nothing on other nodes. Existing Computer permissions keep working for others (FR-022).
- **Rationale**: Per-pool rights cannot be modelled by one global permission. A custom permission would grant rights across all pools.
- **Alternatives**: A `Permission` per pool (dynamic permissions are not supported by the permission registry).

## R11. Bootstrap snippets (FR-011)
- **Decision**: Templates are classpath resources, filled with `URL`, `POOL` and `TOKEN` after escaping for each target (shell, YAML, PowerShell). Each snippet does `curl` (or `Invoke-RestMethod`) to the enrollment endpoint, extracts `name`, `secret`, `url` and `workDir`, and starts `java -jar agent.jar -url <url> -webSocket -name <name> -secret <secret> -workDir <workDir>` (agent.jar from `<url>/jnlpJars/agent.jar`). JSON extraction uses `jq` where the distro has it, and falls back to `python3`/`sed`. Windows uses `ConvertFrom-Json`.
- **Redaction**: A Read-only user gets the same templates with `<TOKEN>` in place of the value. This is decided server-side in the Jelly view.
- **Rotation**: `DefaultTokenRotationWork` (`PeriodicWork`, every 15 minutes) creates the next default token when the current one is within 24 h of expiry. At most two valid default tokens exist. Bootstrap always shows the newest.
- **Platform**: The `-enroll` shortcut in remoting is out of scope; curl-based snippets are enough.

## R12. Retention (FR-021)
- **Decision**: `RetentionWork` (`PeriodicWork`, every minute) removes a pool agent when it is offline, not *Keep*, and offline time exceeds the pool retention. An agent that has never connected is protected for `max(retention, 10 min)` after `enrolledAt`. "Offline since" uses `Computer.getOfflineCause().getTimestamp()` and falls back to `max(enrolledAt, last connect time)`. Removal is logged in Activity.
- **Alternatives**: A `ComputerListener`-triggered one-shot timer per agent (lost on restart, more state).

## R13. UI
- **Decision**: Standard Jelly layouts (`<l:layout>`, `<l:main-panel>`, tabs rendered as sidepanel tasks). Links: Manage Jenkins (`AgentPoolsLink`), the Nodes page (`jenkins/model/ComputerSet` view link) and the dashboard side panel (`Jenkins/sidepanel` contribution via a `TransientActionFactory`-free `RootAction` task link). Bootstrap's Copy button uses the existing `copy-button` component. Strings go in `Messages.properties`. Forms use `f:` taglib with CSRF crumb (the UI is normal authenticated Jenkins UI).
- **Utilisation (24 h)**: Computed from `LoadStatistics`-style samples. A small per-pool `RingBuffer` samples busy/total executors each minute (1,440 points) in memory. It is not persisted, and the Overview shows "collecting…" after a restart. The spec does not require persistence of it (FR-032 lists pools, tokens, counts, Activity).

## R14. API/CLI
- **Decision**: `AgentPool` is `@ExportedBean`. `depth=1` includes sections whose getters check the caller (`@Exported(visibility=2)` and the checks inside the getters). Token values are never exported (only prefix, note, creator, times, uses, revoked). CLI commands extend `CLICommand` with `@Extension`, and share the service layer with the UI. `--ttl` accepts `1h|24h|7d` only. `0` and anything else, including longer values, is rejected.
- **Creator display**: The creator is stored as user ID and a snapshot of the full name, so deleted accounts still display (spec Edge Cases).
