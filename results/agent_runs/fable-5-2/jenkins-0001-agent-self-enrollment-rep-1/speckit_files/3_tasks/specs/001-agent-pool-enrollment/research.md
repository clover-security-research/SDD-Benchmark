# Phase 0 Research: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pool-enrollment` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided here from the
specification and from what the repository already does. Decisions that go beyond the literal text of the
specification are marked **[beyond spec]** and should be confirmed by the engineering lead; none of them
loosens a requirement.

No `NEEDS CLARIFICATION` items remain.

## Repository findings that drive the design

| Finding | Where | Consequence |
|---|---|---|
| Jenkins core 2.591-SNAPSHOT, built and tested on JDK 21 and 25, Maven multi-module (`core`, `war`, `test`, `cli`, `websocket`, `bom`) | `pom.xml`, `Jenkinsfile` | Feature is core Java code plus Jelly views; no new module, no new dependency |
| An inbound agent's connection secret is `HMAC(instance key, node name)` and never changes for a given name | `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java` (`SLAVE_SECRET.mac(clientName)`), `SlaveComputer#getJnlpMac` | See R3: returning that value from an open, token-authenticated endpoint would hand out a permanent secret for any free node name |
| `Nodes#addNode` silently **replaces** an existing node of the same name | `core/src/main/java/jenkins/model/Nodes.java` | See R5: enrollment needs an add-if-absent operation, otherwise a check-then-add race can overwrite a manually created agent |
| Any path under an `UnprotectedRootAction`'s URL name is exempt from the global Overall/Read check | `Jenkins#isSubjectToMandatoryReadPermissionCheck` | See R2: the pool pages share the `agent-pools` URL name with the open endpoint and must enforce Overall/Read themselves |
| `/manage/<x>` falls back to `Jenkins`, so every root action is also reachable as `/manage/<x>` | `hudson/model/ManageJenkinsAction#getStaplerFallback` | `/manage/agent-pools/<pool>/api/json` (FR-046) and `/agent-pools/<pool>/enroll` (FR-023) are served by one root action |
| `Computer#doConfigSubmit`, `#updateByXml` and `#doConfigDotXml` let anyone with Computer/Configure replace a node, including its labels and class | `core/src/main/java/hudson/model/Computer.java` | See R4: pool agents must refuse these routes, otherwise FR-042 and SC-008 do not hold |
| `Node.Mode.EXCLUSIVE` already blocks jobs with no label expression | `Node#canTake` | FR-037 needs no scheduler change |
| Tokens for users are stored as SHA-256 hashes with a random plain value shown once | `jenkins/security/apitoken/ApiTokenStore.java` | Same approach for enrollment tokens (R6) |
| `ProxyConfiguration.newHttpClientBuilder()` gives a `java.net.http.HttpClient` honouring the instance proxy | `hudson/ProxyConfiguration.java` | Used for the admission hook (R9) |
| Tests are JUnit 5 with `@WithJenkins` / `JenkinsRule`; integration tests live in `test/`, pure unit tests in `core/src/test` | `test/src/test/java/jenkins/agents/*` | Test layout in plan.md |
| CSRF exemptions are `CrumbExclusion` extensions matching an exact path | `jenkins/security/csp/impl/ReportingAction.java` | Enrollment gets one for exactly `/agent-pools/<pool>/enroll` |
| The constitution file is the unfilled Spec Kit template | `.specify/memory/constitution.md` | No constitutional gates; repository conventions (CONTRIBUTING.md, Spotless, access-modifier annotations) are used as the quality bar |

## R1. Where the feature lives

- **Decision**: A new package `jenkins.agents.pools` in `core` (Java), views under
  `core/src/main/resources/jenkins/agents/pools/`, integration tests under
  `test/src/test/java/jenkins/agents/pools/`. All new classes are `@Restricted(NoExternalUse.class)`; no new
  plugin-facing API is introduced in v1.
- **Rationale**: The PRD ships the feature with core, it must change two core classes (R3, R5), and
  `jenkins.agents` already holds `CloudSet`, `CloudsLink` and `WebSocketAgents`.
- **Alternatives considered**: A plugin (cannot change the agent secret lookup or `Nodes`, and the PRD says
  no feature flag and no plugin dependency). A new Maven module (nothing in the repo does this for a core
  feature).

## R2. URL routing and the open endpoint

- **Decision**: One root action, `AgentPoolsAction`, URL name `agent-pools`, implementing
  `UnprotectedRootAction`. Its `getDynamic(String poolName, StaplerRequest2 req)`:
  - returns an `EnrollmentEndpoint` object exposing only `@POST doEnroll` when, and only when, the request
    is for the unprefixed path `/agent-pools/<pool>/enroll`; that object is returned whether or not the pool
    exists, so that unknown pools answer 401 like unknown tokens (FR-024);
  - in every other case first calls `Jenkins.get().checkPermission(Jenkins.READ)` and only then looks the
    pool up (404 when absent).

  `AgentPoolsAction`'s own views and API, and `AgentPool` (via `StaplerProxy#getTarget`), repeat the
  Overall/Read check so that no page, form target or API below `agent-pools` relies on the global filter.
  A `CrumbExclusion` exempts exactly `POST /agent-pools/<name>/enroll`.
  The endpoint ignores any session or API-token identity on the request; it authenticates by Bearer token
  only, and performs its node operations inside a narrow `ACL.as2(ACL.SYSTEM2)` block.
- **Rationale**: The spec fixes both paths under the same URL name. Because an unprotected root action
  removes the global read check for the whole prefix, the read check has to be explicit and structural
  (one choke point in `getDynamic`, one in `getTarget`) rather than per page.
- **Alternatives considered**: Two root actions with different URL names (contradicts the spec's paths).
  Adding the path to `ALWAYS_READABLE_PATHS` (same exposure, less local).
- **Test obligation**: an anonymous user without Overall/Read gets 403 on every pool page, form target and
  API route, for both `/agent-pools/...` and `/manage/agent-pools/...`.

## R3. Connection secret of a pool agent **[beyond spec]**

- **Decision**: Pool agents do not use the name-derived secret. Each membership has a random 128-bit
  `secretSalt`, generated when the agent is created by enrollment and regenerated when it moves to another
  pool. The connection secret is `HMAC(pool secret key, name + ':' + salt)` using a new
  `HMACConfidentialKey`. `PoolAgentComputer#getJnlpMac` returns it, and `JnlpAgentReceiver`'s
  `JnlpClientDatabase#getSecretOf` asks the node's computer when it is a `PoolAgentComputer`. A
  `PoolAgent` node with no membership record has no valid secret (connection refused). The secret is
  stable across re-enrollment in the same pool.
- **Rationale**: FR-039 requires that the secret "give access to that one agent only". With the existing
  derivation the secret for a name is valid forever: a token holder could enroll under any unused name
  (for example the name of an agent that is about to be created by hand, or a predictable cloud agent
  name), keep the secret, and connect as that node whenever a node with that name exists later. The same
  applies to an agent removed by a maintainer: the machine could reconnect as soon as anything re-used
  the name. A per-membership salt closes both without touching the remoting protocol (out of scope).
  Keeping it stable within a membership satisfies "two requests for the same new name both receive that
  agent's details" and does not disturb a connected agent (US6-3).
- **Alternatives considered**: Keep `SLAVE_SECRET.mac(name)` (rejected, above). Store a random secret per
  agent (must be retrievable to return on re-enrollment, so it would sit on disk; the derived form stores
  only a salt). Rotate on every enrollment (breaks the simultaneous-duplicate edge case and two-step
  bootstrap retries).
- **Scope of the core change**: `JnlpAgentReceiver.JnlpAgentDatabase#getSecretOf` only; behaviour for every
  other node type is unchanged. Covers both WebSocket (`WebSocketAgents`) and TCP (`JnlpSlaveAgentProtocol4`)
  since both use `DATABASE`.

## R4. How a pool agent is represented and how membership is protected

- **Decision**:
  - A node class `PoolAgent extends Slave` with `JNLPLauncher` (`webSocket=true`), `Mode.EXCLUSIVE`,
    `RetentionStrategy.Always`, no user-instantiable descriptor (not offered on *New node*), and a
    `PoolAgentComputer extends SlaveComputer`.
  - **The pool, not the node, is the authority on membership**: each pool persists a membership record per
    agent name (see data-model.md). A `PoolAgent` instance that is not in a pool's records is treated as a
    non-pool node everywhere (name conflict on enrollment, no secret, not counted, not manageable through a
    pool).
  - `PoolAgentComputer` refuses `doConfigSubmit`, `updateByXml` and POST `config.xml`, and its configure
    page is replaced by a read-only notice linking to the pool (FR-042). Delete, disconnect and the other
    ordinary Computer permissions keep working (FR-038).
  - A `NodeListener` keeps records and nodes consistent for changes made by other routes (script console,
    plugins): node deleted → membership removed; node replaced by something that is not the pool's own
    `PoolAgent` → membership removed (it becomes an ordinary node and its name is no longer enrollable).
  - Labels are stored on the node as an ordinary label string, always computed by the pool. The membership
    record keeps the raw inputs (reported labels, os, arch, hook labels) so that labels are recomputed and
    re-clamped for every agent of the pool whenever pool labels or permitted labels change (FR-008, SC-008).
- **Rationale**: A `NodeProperty` or a field on the node as the source of truth could be forged by anyone
  with Computer/Create or Computer/Configure by posting `config.xml`, making an arbitrary node a "pool
  agent" (so that a token holder could then obtain its secret and a maintainer could remove it), and the
  ordinary configure form would let Computer/Configure holders give a pool agent labels the administrator
  did not permit.
- **Alternatives considered**: `DumbSlave` + `NodeProperty` (forgeable, editable). `EphemeralNode` (loses
  the node and its build attribution on restart, contradicting US6).

## R5. Exact limits under concurrency without waiting on hooks

- **Decision**: Two-phase enrollment around one short, process-wide `ReentrantLock` owned by
  `AgentPoolRegistry` (never held during network or hook I/O):
  1. **Reserve** (lock held): authenticate token → check token state and uses → resolve and classify the
     name (new / returning / move / unavailable) → check ceiling → record a *reservation*: `+1` pending use
     on the token and, for a new agent or a move, one pending slot for that name in the pool. Checks count
     committed **plus** pending values. Simultaneous requests for the same new name share one slot.
  2. **Hook** (no lock): call the admission hook if configured.
  3. **Commit** (lock held): re-check that the feature is on, the pool still exists, the token is still
     active and unexpired, and the name still classifies the same way; then create or update the node,
     write the membership, add 1 to the token's use count and drop the reservation. On any refusal or
     exception the reservation is dropped and nothing else changes (`try/finally`).

  New nodes are added with a new `Nodes#addNodeIfAbsent(Node)` (`putIfAbsent` semantics, restricted to
  core use) so a node created by another route between the check and the add is never replaced; losing
  that race is answered 409.
- **Rationale**: FR-027 (never exceeded, not even briefly; refused requests cost nothing) and FR-028 (no
  request waits on another's hook) together rule out both a lock held across the hook and an optimistic
  check-then-increment. Counting reservations makes the limits exact; the only side effect is that a
  request can be refused 409 while a competitor that later fails its hook still holds a reservation, which
  the spec allows (the limit is an upper bound) and which a retry resolves.
  A single lock instead of one per pool keeps moves (two pools) and the instance-wide name check free of
  lock ordering; the critical sections are in-memory work plus one small file write.
- **Lock discipline**: no call that can block on the hook, the network or user code while holding the lock;
  `NodeListener`/`ComputerListener` callbacks never take the lock inline (they hand off to an executor), so
  the lock is never requested while the `Queue` lock is held.
- **Alternatives considered**: `AtomicInteger` counters per token/pool (cannot express "same name shares a
  slot", classification must be atomic with the count). `Queue.withLock` (would stall scheduling under an
  enrollment burst).

## R6. Tokens

- **Decision**:
  - Value: 32 bytes from `SecureRandom`, rendered as 64 lower-case hex characters (safe unquoted in shell,
    YAML, PowerShell and as a CLI argument). Display prefix: the first 6 characters.
  - Stored: SHA-256 hash (hex), compared with `MessageDigest.isEqual`. Lookup is only among the tokens of
    the pool named in the URL, so another pool's token is indistinguishable from an unknown one. When the
    pool does not exist a hash is still computed, to keep the answer and its cost uniform.
  - The current default token additionally keeps its value as a `hudson.util.Secret` (encrypted at rest).
    When a default token is superseded (rotation or revocation) the retained value is erased; the hash
    stays until expiry so the old value keeps working (FR-018).
  - Expiry choices are an enum `1h | 24h | 7d`; there is no code path that creates a token without an
    expiry. `maxUses` is `1..ceiling`; the default token has no `maxUses`.
  - At most 100 non-expired, non-revoked tokens per pool; expired and revoked tokens are kept in the list
    for 30 days and then pruned (Activity keeps the history).
  - `revoke-enrollment-token` prefix matching: minimum 6 characters, must match exactly one **active** token
    of that pool.
- **Rationale**: Mirrors `ApiTokenStore`. High-entropy random tokens do not need a slow hash.
- **Alternatives considered**: JWT/signed tokens (cannot be revoked or counted without state anyway).
  Base64url (may start with `-`, awkward in CLI and YAML).

## R7. Limits left open by the specification (FR-029, FR-053)

| Item | Limit |
|---|---|
| Request body | 64 KiB, `Content-Type: application/json`, read only after the token is accepted |
| Agent name after normalisation | 1–128 characters from `[A-Za-z0-9._-]`, must start with a letter or digit, must pass `Jenkins.checkGoodName`, must not be `built-in`, `master` or `(built-in)` (compared case-insensitively) |
| Normalisation | trim; every character outside `[A-Za-z0-9._-]` → `-`; leading `.`/`-` and trailing `.` stripped |
| Labels (reported, hook, pool, os, arch) | each `[A-Za-z0-9][A-Za-z0-9._:+-]{0,63}`; at most 50 reported and 50 from the hook; os/arch lower-cased |
| `java` | at most 64 printable characters |
| Facts | at most 32 entries; key `[A-Za-z0-9._-]{1,64}`; value at most 256 characters, no control characters |
| `executors` | integer 1..pool `maxExecutorsPerAgent` (default 16, hard upper bound 256) |
| Unknown JSON fields | ignored |
| Hook redirects | at most 3 |
| Hook response body read | 64 KiB; excerpt stored/shown: first 2 KiB |
| Hook `reason` | truncated to 256 characters, control characters removed |
| Token note | at most 200 characters, no control characters |
| Pool description | at most 1,000 characters |
| Remote root directory | at most 255 characters, no control characters, quotes, backticks, `$` or line breaks |

**[beyond spec]** The agent-name character set is narrower than Jenkins node-name rules. This keeps names
safe in the generated snippets, in URLs and in label expressions, and is within FR-030 ("normalised …
invalid characters replaced by `-`").

## R8. Name that doubles as a label (FR-034)

- **Decision**: After the name is resolved and before reserving, refuse with 409 `name_unavailable` when
  the name is not covered by the pool's permitted labels **and** equals a label atom that is (a) assigned
  to any other node, (b) accepted by any configured cloud (`Cloud#canProvision`), or (c) **[beyond spec]**
  referenced by the label expression of any job. The check applies to names from `name` and from
  `hostname` alike; generated names are not subject to it.
- **Rationale**: (c) covers a label whose only agents are currently absent (for example all signing agents
  removed for maintenance), where a machine named `release-signing` would otherwise be the only match.
- **Alternatives considered**: Removing the self label from pool agents (changes `Node` semantics that
  Pipeline and users rely on: FR-038 "matched by the same label expressions").

## R9. Admission hook client

- **Decision**: `java.net.http.HttpClient` from `ProxyConfiguration.newHttpClientBuilder()` with
  `followRedirects(NEVER)`; redirects handled by hand (max 3). Before **every** request, including each
  redirect: scheme must be `http` or `https`, no user-info, host (and port, when the entry names one) must
  match an entry of the pool's `permittedHookHosts` case-insensitively. This applies to hooks saved by
  administrators too; an administrator adds the host in the same form. `X-Jenkins-Pool-Secret` is sent
  only when the request URL's scheme, host and port equal those of the configured URL and the scheme is
  `https`. One overall deadline of 10 s covers connect, all redirects and reading the body. Only `200`
  with a JSON object containing a boolean `allow` is a decision; `labels`, when present, must be an array
  of valid labels, otherwise the answer is malformed. Everything else is "unreachable" (FR-052).
  Calls run on the request thread, outside the lock. In-flight hook calls are capped per pool (64,
  `jenkins.agentpools.maxConcurrentHookCalls`); beyond that the request is answered
  `503 hook_unavailable` at once, following the pool's unreachable choice is **not** applied to this case
  (it is always a refusal), so a slow hook cannot exhaust the controller's request threads.
- **Rationale**: FR-049/FR-053 need a check per hop, which automatic redirect following cannot give.
  Permitted hosts are matched by name: the administrator who approves a host name accepts where it
  resolves; address-based filtering is not added.
- **Test hook** uses the same client and rules, sends `"test": true` and a fixed sample body, shows status,
  response headers and the first 2 KiB of the body to maintainers/administrators only, as escaped text.
- **Alternatives considered**: `HttpURLConnection` (deprecated helpers in `ProxyConfiguration`). An
  executor with async servlet responses (Stapler web methods are synchronous; not worth it for v1).

## R10. Who is a maintainer

- **Decision**: `AgentPool#isMaintainer(Authentication)` is evaluated on every call: true when the caller's
  principal equals a listed user id (compared with the security realm's `IdStrategy`) or one of the
  caller's current granted authorities equals a listed group. `anonymous` cannot be listed. Administrators
  (Overall/Administer) can always do everything a maintainer can. No new `Permission` object is registered,
  so nothing new appears in authorization-strategy UIs and maintainer status cannot be granted from outside
  the pool (FR-043).
  Each pool action method starts with exactly one of three guards: `requireRead()`, `requireMaintainer()`,
  `requireAdmin()`. The settings form is bound in two parts: maintainer fields are applied for maintainers
  and administrators; administrator fields (`ceiling`, `maintainers`, `permittedLabels`,
  `permittedHookHosts`) are read from the submission **only** when the caller is an administrator, and a
  non-administrator submission that contains a different value for any of them is refused as a whole (FR-005).
- **Alternatives considered**: New `Permission`s plus a per-pool `ACL` (would surface in matrix-auth and let
  a global grant bypass per-pool delegation).

## R11. Storage

- **Decision**: `$JENKINS_HOME/agent-pools/<pool>/` with
  - `config.xml`: pool settings and limits (XStream via `XmlFile`; hook shared secret as `Secret`);
  - `tokens.xml`: token records (hashes, counters, default-token `Secret`);
  - `agents.xml`: membership records;
  - `activity.jsonl` (+ one rotated `activity.1.jsonl`): one JSON object per line, appended; rotated at
    5,000 lines; the most recent 5,000 entries are served from an in-memory ring loaded at start-up.

  Pool data is loaded at start-up regardless of `jenkins.agentpools.enabled`, because existing pool agents
  must still be able to connect when the feature is off (FR-064 edge case); only the entry points are gated.
- **Rationale**: Follows `nodes/<name>/config.xml`. Pool names are restricted to `[a-z][a-z0-9-]{0,63}`
  (FR-004), so they are safe as directory names. JSON-lines with a JSON encoder makes it impossible for
  machine-supplied line breaks to split or forge entries (FR-047) and avoids rewriting 5,000 entries per
  event.
- **Alternatives considered**: Everything in one `config.xml` (rewritten on every enrollment). A database
  (none in core).

## R12. Activity flooding and metrics

- **Decision**: Unaccepted-token refusals are not written one per request. Each pool keeps a counter and
  writes at most one aggregated entry per minute ("N requests with an unaccepted token"); requests naming a
  pool that does not exist only increase an instance-wide counter and are logged at `FINE`. Source
  addresses of unaccepted requests are not stored.
  Per-pool metrics (FR-062) are kept in memory and exposed on Overview and in the remote API:
  enrollments per minute (60-minute ring), refusals by reason (counters since start), hook latency
  (count, mean, max, p95 over the last 500 calls), agent count, and enrollment-to-first-build time
  (recorded by a `RunListener`/`ExecutorListener` the first time a build starts on the agent after an
  enrollment). Executor utilization is sampled once a minute into a 24-hour ring per pool. These figures
  restart from empty after a controller restart; this is stated on the page.
- **Rationale**: FR-061; core has no metrics registry (spec assumption).

## R13. Retention and default-token rotation

- **Decision**: One `AsyncPeriodicWork` (`AgentPoolMaintenance`, every minute, not registered when the
  feature is off):
  - removes pool agents that are offline, not marked *Keep*, and whose `offlineSince` is older than the
    pool's retention. `offlineSince` is the later of: enrollment time, the time the agent last went offline
    (from a `ComputerListener`), and controller start-up time, so a controller that was down for an hour
    does not remove the whole fleet on start;
  - issues a new default token for every pool whose current default token expires within 24 hours or has
    none, attributed to `system`;
  - prunes tokens and flushes aggregated refusal counters.
- **Alternatives considered**: A custom `RetentionStrategy` on the node (runs under the `Queue` lock and
  would have to call back into the pool lock).

## R14. Bootstrap snippets

- **Decision**: Four text templates in resources, filled in Java with context-specific encoders (shell
  single-quote, YAML double-quoted scalar, PowerShell single-quote) for the root URL, pool name, token and
  work directory, then shown through escape-by-default Jelly with `l:copyButton`. Each snippet: writes the
  token to a file readable only by the service account (`0600` / root-owned env file / Kubernetes `Secret`
  with `secretKeyRef` / ACL-restricted file), POSTs to the enrollment endpoint with normal TLS verification
  (never `-k` / `-SkipCertificateCheck`), writes the returned secret to an owner-only file, downloads
  `agent.jar` from `<url>jnlpJars/agent.jar`, and starts
  `java -jar agent.jar -url <url> -name <name> -secret @<file> -webSocket -workDir <workDir>` (FR-065).
  The Windows snippet registers a start-up task running as a service account (no third-party service
  wrapper is downloaded). Users who are not maintainers get the same text with `<ENROLLMENT_TOKEN>`; the
  token is not present anywhere in their page or API response. When the root URL is not configured the tab
  shows a warning instead; when it is not `https` all pool pages show a warning.
- **Rationale**: FR-020 to FR-022; `-secret @file` keeps the secret out of the process list.

## R15. Feature switch

- **Decision**: `AgentPools.ENABLED = SystemProperties.getBoolean("jenkins.agentpools.enabled", true)`,
  read once at start-up. An `ExtensionFilter` removes every entry-point extension of the package
  (`AgentPoolsAction`, the `ManagementLink`, the `CrumbExclusion`, the CLI commands, `AgentPoolMaintenance`)
  when it is false; the *Agent Pools* links in `ComputerSet/index.jelly` and the side panel are conditional
  on it. `PoolAgent`, the secret lookup and the stored data stay functional so existing agents keep working
  as ordinary agents.

## R16. Side-panel link **[beyond spec, minor]**

- **Decision**: The dashboard side-panel entry is shown to users with Overall/Read once at least one pool
  exists; the Manage Jenkins link and the Nodes page link are always shown when the feature is on.
- **Rationale**: FR-063 ships the feature enabled on every controller; an always-present side-panel entry
  leading to an empty page would be noise on instances that never use it.

## R17. Error codes

- **Decision**: Stable `error` values: `invalid_request` (400), `invalid_token` (401), `hook_denied` (403),
  `pool_full`, `token_exhausted`, `name_unavailable` (409), `hook_unavailable`, `not_configured` (503).
  All enrollment responses carry `Cache-Control: no-store`. `name_unavailable` has one fixed message for
  every cause (manual node, other pool's agent, built-in, label clash) so nothing about the existing node
  is revealed (FR-032, FR-040).

## Open items to confirm with the engineering lead (non-blocking)

1. R3: per-membership connection secret for pool agents (small change to `JnlpAgentReceiver`).
2. R5: new restricted method `Nodes#addNodeIfAbsent`.
3. R8(c): job label expressions count as "label in use".
4. R9: per-pool cap on in-flight hook calls answered with `503 hook_unavailable`.
5. R16: side-panel entry hidden until a pool exists.
