# Research: Agent Pools & Self-Enrollment

Decisions behind [plan.md](plan.md). Statements about current behaviour were checked against this checkout (2.591-SNAPSHOT). Items that could not be checked by reading this repository are listed under [To prove first](#to-prove-first).

## R1. What a pool agent is, and where its membership lives

**Decision**: A pool agent is a plain `DumbSlave` with `JNLPLauncher` (`webSocket=true`), `Mode.EXCLUSIVE` and `RetentionStrategy.Always`. Its membership is a `PoolMembership` object held in a transient field on `hudson.model.Slave` (marked `@XStreamNotDeserializable`, as `Node.parent` already is) and stored in its own file, `nodes/<name>/agent-pool.xml`.

`Nodes` is the only place that attaches or drops it:

| Path in `Nodes` | Membership |
|---|---|
| `load()`, `load(String)`, `load(File)` | Read from `agent-pool.xml` |
| `replaceNode` (config form, `config.xml`, `update-node`) | Carried from old to new instance, including a rename; labels, mode and launcher are reset to what the pool dictates (R6) |
| `addNode` over an existing name, `setNodes` with a different instance | Dropped, file deleted |
| `removeNode` | Gone with the node object and its directory |

**Rationale**
- Tying membership to the node *object* rather than its name is what makes FR-032 hold: a later node of the same name starts with none, whoever creates it.
- Nothing appears in the node's `config.xml` or form, so membership cannot be set there (FR-010) and the secret cannot leak through `config.xml` or `get-node`.
- Per-agent files avoid rewriting one growing file 300 times during a burst.

**Alternatives considered**
- *`NodeProperty`*: visible and editable through node configuration; `DescribableList.rebuild` drops properties missing from the form; copied by "copy existing node".
- *A registry keyed by node name*: goes stale between `nodes.remove` and `NodeListener.onDeleted`, just when a name can be reused.
- *New `Slave` subclass*: not an ordinary permanent agent (FR-037), and unusable when the feature is off (FR-052).

## R2. Connection secrets

**Decision**: Each enrollment generates 32 random bytes, hex encoded. `JnlpAgentReceiver.DATABASE.getSecretOf(name)` returns it for a node with a membership and `SLAVE_SECRET.mac(name)` otherwise. `SlaveComputer.getJnlpMac()` and the non-`SlaveComputer` branch of `EncryptedSlaveAgentJnlpFile` go through the same method. If `agent-pool.xml` exists but cannot be read, the lookup fails closed with a random value.

The secret is stored as `hudson.util.Secret`, because the lookup and the encrypted JNLP file need the plain value. The format matches the current 64-hex HMAC, so `EncryptedSlaveAgentJnlpFile` can still take its AES key from it.

**Closing the check-then-connect gap**: `WebSocketAgents` checks the secret well before `SlaveComputer.setChannel` publishes the channel. A re-enrollment or removal in between would leave the old holder connected. Therefore:
1. `DefaultJnlpSlaveReceiver.afterProperties` compares the presented secret again for pool agents and remembers the `enrollmentId`.
2. `beforeChannel` stores that id as a channel property, next to the existing cookie.
3. A `ComputerListener` compares it with the node's current id in `preOnline` (refuse) and again in `onOnline` (close the channel).
4. After publishing a new membership, enrollment checks for a channel carrying an older id and closes it.

Steps 3 and 4 each write before they read, so at least one of them sees the other.

**Alternatives considered**: adding a nonce to the HMAC input is still per-node state and gives no benefit; storing only a hash breaks the encrypted JNLP file.

**Consequence**: people with Computer/Connect still see the current secret on the agent page, as for any inbound agent (FR-009 keeps existing Computer permissions). No pool page, API or log shows it.

## R3. Limits under concurrency without waiting for hooks

**Decision**: three phases.

1. **Reserve** (short in-memory lock): check token, name and ceiling; set aside one use, the lower-cased name and, if the agent is new to the pool, one place.
2. **Hook** (no lock held).
3. **Commit** (pool's read lock): repeat every check, compute labels from current settings, persist, publish the node. Any failure releases the reservation and undoes partial writes.

- Occupied places = distinct names in (nodes whose membership is this pool) ∪ (names reserved for new places). A union means a node being committed is not counted twice.
- Configuration changes and pool deletion take the pool's *write* lock, so they wait only for commits (milliseconds), never for hooks. Hook-phase enrollments then fail their commit re-check.
- A move takes both pools' read locks in pool-id order.
- Removal, retention and enrollment share the name reservation, so an agent cannot be reaped while returning.
- The pool lock is never taken while holding the `Queue` lock.
- Creation uses `Nodes.addNodeIfAbsent`; a returning agent uses `replaceNode`, which fails if the node changed meanwhile.

**Alternatives considered**: one lock around the request (breaks FR-055); optimistic counting with rollback (briefly exceeds the ceiling).

## R4. Persistence and burst speed

**Decision**

| Data | File | Write strategy |
|---|---|---|
| Pool settings | `agent-pools/<pool>/config.xml` | On change, `XmlFile` |
| Tokens and use counts | `agent-pools/<pool>/tokens.xml` | Group commit: one write covers all enrollments waiting |
| Membership | `nodes/<name>/agent-pool.xml` | One per enrollment, `XmlFile` |
| Activity | `agent-pools/<pool>/activity.jsonl` | Append in the same group commit, compacted in the background |

Order at commit: token use → membership file → node → activity → response. A crash can therefore lose a use but never gives one back. An `agent-pool.xml` without a `config.xml` beside it is deleted at startup.

**Rationale**: `XmlFile` writes atomically. 300 serial writes of a shared token file would alone endanger the 500 ms target; group commit reduces them to a handful.

**Consequence**: "Reload Configuration from Disk" re-reads nodes and memberships but not pools, because `Jenkins.reload()` runs only Jenkins' own load tasks. Pools edited on disk need a restart.

## R5. Enrollment endpoint

**Decision**: `AgentPoolsRootAction` is an `UnprotectedRootAction` at `agent-pools`. Its `getDynamic` returns an `EnrollmentEndpoint` when the rest of the path is exactly `/enroll`, whether or not the pool exists, and otherwise requires Overall/Read before resolving a pool. A `CrumbExclusion` matches only `^/agent-pools/[^/]+/enroll$`.

- The endpoint ignores the caller's session and runs its commit as `ACL.SYSTEM2`.
- Order: method → token → throttle → controller address → size → JSON → enrollment. The body is not read for unauthenticated callers.
- A missing pool still hashes the token and compares against a dummy, giving the same answer and similar timing.
- Failed attempts are counted per source address in a bounded map. The token is always checked first, so a valid one is never throttled (FR-038).
- `url` comes from `JenkinsLocationConfiguration.getUrl()`. `Jenkins.getRootUrl()` is avoided because it can fall back to request headers.
- The source address is `getRemoteAddr()` (FR-046).

**JSON**: core only has json-lib, which reinterprets strings that look like JSON (`"[a]"`, `"null"`). For hostile input that is also re-serialised for the hook and Activity, a small package-private `StrictJson` reader/writer with a depth limit is used instead. No dependency is added.

## R6. Labels

**Decision**: `PoolLabels.compute(pool, membership)` is the only producer of a pool agent's labels: pool ∪ reported ∪ OS/arch ∪ hook, filtered by allowed labels. The unfiltered inputs stay in the membership, so widening the allowed list later restores a label without re-enrollment. It runs at commit, on pool configuration change, inside `replaceNode`, and at startup.

A label must be a single atom: whitespace, quotes and any of `&|!<>()` cause it to be dropped and recorded. Patterns support `*` only and are matched without regular expressions. Matching is case-sensitive, like Jenkins labels.

`LabelFinder` extensions from plugins can still add labels to any node, pool agents included. That is administrator-installed behaviour and is unchanged.

## R7. Name checks

**Decision**: normalise to `[A-Za-z0-9._-]`, replacing everything else with `-`; then apply `Jenkins.checkGoodName`, a 255-character limit and a reserved list (built-in node names). Conflicts are compared ignoring case against nodes, computers and in-flight reservations. The label check (FR-031) covers assigned labels of every other node, labels configured on every pool, and clouds.

It also refuses names which match the *allowed* labels of another pool (unless the target pool allows them too), and the operating system and architecture labels listed for FR-034 (unless allowed). The security review showed that a name could otherwise claim the label of agents which are merely gone at the moment. The pattern `*` is ignored here, as no name would be left. Labels which only appear in job configurations cannot be recognised and remain usable as names.

**Clouds** have no API listing their labels, so each is asked `canProvision(new CloudState(label, 0))`. A cloud that also accepts a random, never-used label accepts everything and is ignored; otherwise one catch-all cloud would block all enrollment. This is case-sensitive, a limit of that API. An exception from a cloud counts as a conflict.

## R8. Admission hook

**Decision**: `java.net.http.HttpClient` from `ProxyConfiguration.newHttpClientBuilder()`, with `Redirect.NEVER`; redirects are followed by our own code.

- Before **every** request, including each redirect: scheme/host/port must be approved, and all resolved addresses must not be loopback, link-local, unspecified, multicast or a known metadata address, unless that literal address was itself approved.
- 307 and 308 are followed with the same `POST`. 301, 302 and 303 count as unavailable, since clients turn them into a `GET`, which cannot carry the check.
- `X-Jenkins-Pool-Secret` is sent only while scheme, host and port equal the configured ones.
- One 10-second deadline covers DNS, all redirects and the body; the body is capped at 64 KB.
- An unapproved destination is a separate outcome that always refuses, even when the pool allows on unavailable.

**Not holding request threads**: with 300 waiting hooks, blocking would exhaust the web container's threads (FR-055). The endpoint uses servlet async for pools with a hook. The Stapler servlet and all filters in `web-fragment.xml` declare `async-supported`. Commit runs on a small dedicated executor. Limits: 500 waiting per pool, 1,000 per controller, then 503. If a request reports async as unsupported, at most 20 may block and the rest get 503.

**Residual risk**: `HttpClient` resolves the name itself and cannot be pinned to the address just checked. Both use the JVM's address cache, so a change in between needs cache expiry at that moment *and* control of DNS for an administrator-approved host. HTTPS destinations are further protected by certificate checks. A custom HTTP client was rejected as riskier than this gap. When a proxy is used, the proxy does the final resolution, so its own rules apply.

**Alternatives considered**: `Redirect.NORMAL` (redirects to unapproved hosts); a blocking client on request threads (FR-055).

## R9. Permissions

**Decision**: no new `Permission`. `AgentPool.isMaintainer(Authentication)` requires Overall/Read and either Administer or a matching maintainer entry. Entries are typed `USER` or `GROUP`; users match the principal and groups match only granted authorities, each with the security realm's own `IdStrategy`. `anonymous` is rejected as a maintainer.

Checks run in the domain methods (`AgentPoolService`), not in views, so UI, CLI and API share them. Administrator-only fields have their own endpoint; the maintainer endpoint answers 403 if any of them is submitted. Removing or disconnecting a pool agent checks pool rights plus current membership, not Computer/Delete.

**Alternatives considered**: a new permission scope needs support in authorization plugins, which the spec avoids by naming maintainers on the pool.

## R10. Tokens

**Decision**: 24 random bytes as 48 hex characters. The first 6 are the visible prefix, leaving 168 secret bits. Ordinary tokens are stored as SHA-256, as `ApiTokenStore` does; a slow hash adds nothing for random values. The default token is also stored as `Secret`. Expired and revoked tokens are kept for 30 days, or while an agent references them.

The default token is replaced by a minute task and also when Bootstrap is opened, so a controller that was off for days never shows an expired one. Revoking it creates a replacement in the same operation.

## R11. Activity and measurements

**Decision**: up to 5,000 entries per pool. Refusals and hook calls are condensed per pool, reason and token into one entry per 10 minutes with a count. When the log is full, the oldest of these is evicted first while they exceed 1,000 entries, so enrollments outlive refusals. Failures without a valid token only increase a counter.

Enrollment rate, refusals, hook latency, agents per pool and time to first build are kept in memory and shown on Overview and in the API. They reset on restart, like core load statistics. Utilization is sampled each minute into 5-minute buckets for 24 hours.

First and last build come from `ExecutorListener.taskStarted`, which also covers Pipeline `node` blocks; the owning run is found through `Queue.Executable.getParentExecutable()`. Only the run id is stored, and it is resolved with the viewer's permissions.

## R12. Retention

**Decision**: a one-minute `AsyncPeriodicWork`. "Disconnected since" is the latest of enrollment time, controller start and the last observed disconnect. An agent is removed only with no channel, no busy executor, no *Keep*, and its name reservation obtained. "Marked offline" is ignored because the channel decides.

**Alternatives considered**: a custom `RetentionStrategy` would be stored in each node, editable in its form, and still run with the feature off.

## R13. Pages and navigation

**Decision**: Follow `CloudSet`/`CloudsLink`: one root action plus a `ManagementLink` with the same `agent-pools` URL name, requiring Overall/Read as `NodesLink` does. The root action appears in the dashboard side panel and the Nodes page gets a button. Jelly views, scripts in external files (CSP), existing `l:` and `f:` components, `Messages.properties` in English only.

## R14. Switching the feature off

**Decision**: `SystemProperties.getBoolean("jenkins.agentpools.enabled", true)`, read at startup. An `ExtensionFilter` drops the root action, management link, CLI commands, crumb exclusion, global configuration page and periodic tasks. Membership loading and secret checks are in `Nodes`, `Slave` and `JnlpAgentReceiver`, not in extensions, and keep working. The channel check listener is also kept. Label enforcement in `replaceNode` stops.

## R15. Bootstrap snippets

**Decision**: four templates filled in on the server with escaping specific to shell, YAML and PowerShell.

- The token goes into a file readable only by the service account and reaches `curl` via `-H @file`; the secret reaches the agent via `-secret @file`.
- `agent.jar` is downloaded from the controller over verified TLS.
- Retry on network errors, 429, 5xx and `name_conflict`, with exponential back-off and full jitter, 2 s up to 60 s. On other refusals use saved details if present.
- The DaemonSet passes the Kubernetes node name as `name`, so a replaced pod returns as the same agent.

## Assumptions made without stakeholders

- Hook answer format: `{"allow": true|false, "reason": "...", "labels": [...]}`. The spec fixes only "an explicit allow or refuse".
- Throttle: 20 failed attempts per minute per source address.
- The migration guide lives in `docs/`, since jenkins.io content is a separate repository.
- Downgrading to a Jenkins without this feature ignores `agent-pool.xml`; agents then accept the old name-derived secret. Release notes must say so.

## To prove first

| Question | How | If it fails |
|---|---|---|
| Can a Stapler method complete through servlet async behind the real filter chain? No core code does so today. | `JenkinsRule` test with 300 parked requests | Keep the 20-request blocking limit and revisit FR-055 with the product manager |
| Does `JNLP4-connect` pass the secret to `afterProperties`? Remoting's source is not in this repository. | Test over TCP | Re-check only the enrollment id, in `preOnline`/`onOnline` |
| Is `addNode` fast enough with 300 concurrent callers sharing the `Queue` lock? | Burst test | Profile and batch label trimming |
| Does the `jenkins/inbound-agent` image contain what the DaemonSet needs? | Run on a test cluster | Use a separate init container for enrollment |

### Results

The questions were answered by the tests of the finished feature, so the three separate proof tests were not kept (T119).

| Question | Result | Evidence |
|---|---|---|
| Servlet async behind the filter chain | Works; 300 parked requests do not hold up others | `EnrollmentDuringHookTest.nobodyElseIsHeldUp` |
| Secret in `afterProperties` over `JNLP4-connect` | Present, as it is over WebSocket | `ConnectionSecretTest`, both protocols |
| 300 concurrent `addNodeIfAbsent` | 95% within 49–211 ms on 8 shared cores | `AgentPoolLoadTest.addingNodes` |
| `jenkins/inbound-agent` (`latest-jdk21`) for the DaemonSet | Has `curl`, `java`, `sed`, `od`, `tr`; no init container needed | DaemonSet run on k3s 1.31.4 |

## Results of implementation

### Baseline (T001)

Before the feature, 53 of 55 tests passed. `Security3430Test.runWithCurrentAgentJar` and `runWithOldestSupportedAgentJar` failed because the started Jenkins process exited, probably since the test machine had no fonts. With fonts installed and the feature in place, all tests of the list pass.

### Load (T115)

`AgentPoolLoadTest`, pinned to 8 cores of a machine which was heavily used by others (load above 300 on 192 cores) and which ran the clients as well. These are not measurements on a dedicated reference controller.

| Case | Target | Result |
|---|---|---|
| 300 enrollments, ceiling 250 | Exactly 250 succeed | Yes, in every run |
| | Done in 60 s | 0.3–1.4 s |
| | 95% within 500 ms | Once warmed up 264–560 ms, best burst of each run 264 and 309 ms. **Not met by the first burst after start** (1.1–1.5 s, mostly loading classes) |
| 100 enrollments while 300 wait for a hook | 95% within 500 ms | 174–248 ms in most runs; 640–1312 ms in four runs when the machine was busiest |
| Pages while 300 wait | at most 10% slower | No slowdown beyond the noise when measured before, during and after |

One run timed out waiting for all 300 hook calls to arrive while another Jenkins was being started on the machine. It did not recur in six further runs, and the cause is not known. Profiling led to less work under the lock for reservations (`AgentPoolManager.isFull`, unsorted computers). What remains is mostly waiting for the disk (`fsync`). FR-054 should be confirmed on a dedicated 8 vCPU controller.

### Security review (T117)

Found and fixed, each with a test unless noted:

- An agent name could claim a label which only other pools are allowed to have (R7).
- Saving a node's configuration, or reloading, at the moment of an enrollment could bring back the earlier secret (`ConcurrentConfigurationTest`).
- Facts and dropped labels in Activity are limited to 4,000 characters each per entry; a token holder could otherwise fill the memory.
- Revoking waits for enrollments which are just being saved (no test, as the window cannot be held open).
- A hook secret echoed with JSON escapes is redacted too.
- A host name whose lookup hangs occupies one thread only, so it does not delay hooks of other pools (no test).
- A leftover file which cannot be deleted does not keep other nodes from loading (no test).

Remaining, to be decided by the product manager and engineering lead:

- Builds run as the account of the agent and can read the saved token and connection secret, as FR-021 prescribes. The Bootstrap page and the migration guide say so.
- Remoting logs the headers of TCP connections, including the secret, at `FINE` (`ConnectionHeadersFilterLayer`). This concerns all inbound TCP agents and predates this feature.

### Pages (T116)

Checked in Chromium with an enforced Content Security Policy at 1280 and 400 pixels, and with axe-core. No policy violations are left, tables scroll within themselves, and status is always given as text. Text fields have no associated `<label>`, a limitation of `f:entry` throughout Jenkins. Core has no dark theme of its own; the views use its components and colours only, so themes apply, but none was tried.

### Quickstart (T118)

| Scenario | Result |
|---|---|
| 1 to 6 | Pass, by the integration tests. Parts were repeated on the packaged `jenkins.war`: enrolling, switching off and on, the CLI, and a real Pipeline with parallel `node` steps |
| 7, systemd | Pass in a Debian 12 container with systemd: enrolls, returns as the same agent after a restart, nothing secret in `ps -ef` |
| 7, cloud-init | Valid according to `cloud-init schema`; its stages were run one by one in the same container, not by booting a machine |
| 7, Kubernetes | Pass on k3s: enrolls, a replaced pod returns as the same agent, nothing secret in `ps` |
| 7, Windows | **Not run**, as no Windows machine was available. The script was only parsed with PowerShell 7 |
| 7, HTTPS | **Not run**: the controller used plain HTTP |
