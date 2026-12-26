# Phase 0 Research: Agent Pools & Self-Enrollment

Every decision below was made without a product owner or maintainer available. Code references are to this checkout (2.591-SNAPSHOT). "Verified" means read in the source; nothing was executed, because the planning host has no JDK or Maven.

## R1. Where the feature lives

- **Decision**: Jenkins core, in a new package `jenkins.agents.pools`, with views under `core/src/main/resources/jenkins/agents/pools/`. All types are `@Restricted(NoExternalUse.class)` in v1.
- **Rationale**: FR-061 requires it by default, and FR-028 needs changes in core connection code. `jenkins.agents` already holds `CloudSet` and `WebSocketAgents`, the nearest precedents.
- **Alternatives**: A bundled plugin (cannot change `JnlpAgentReceiver` secrets). A new Maven module (no benefit, extra build surface).

## R2. Agent representation

- **Decision**: A new `PoolAgent extends Slave` with `PoolComputer extends SlaveComputer`. Mode is always `EXCLUSIVE`, the launcher is `JNLPLauncher` with WebSocket enabled, and the descriptor is not instantiable. Its membership record is a field of the node, saved in the node's `config.xml`.
- **Rationale**: One file per agent makes "agent exists" and "agent is a member" a single atomic write, so a crash cannot separate them. A subclass can override `canTake`, `createComputer` and `reconfigure`.
- **Unlabelled work**: `EXCLUSIVE` is not enough. `Node.canTake` lets unlabelled *flyweight* tasks onto exclusive nodes when the controller has no executors or is itself exclusive (`Node.java:436-446`). `PoolAgent.canTake` therefore also refuses every item without an assigned label (FR-006).
- **Alternatives**: `DumbSlave` plus a `NodeProperty` (any Agent/Configure user could add, remove or copy the property; no `canTake` control before other checks). Membership in a separate file (two writes to reconcile after a crash).

## R3. Keeping membership out of node-configuration paths (FR-052)

- **Decision**: `Nodes` accepts a `PoolAgent` only if it is already the instance in the node table, was built by the enrollment service, or has adopted the managed state of the agent it replaces. The check covers `addNode`, `addNodeIfAbsent`, `replaceNode` and `setNodes`. Loading from disk does not go through those methods.
  - `PoolAgent.reconfigure` and `PoolComputer.updateByXml` keep name, labels, executors, remote root, launcher, mode, retention and membership from the existing agent. Description and node properties stay editable by holders of Agent/Configure.
- **Rationale**: Copy (`ComputerSet.doCreateItem`), XML creation (same method and `CreateNodeCommand`) and XML update (`Computer.updateByXml`, also used by `UpdateNodeCommand`) all end in `Nodes`. One check there covers UI, API and CLI.
- **Alternatives**: Checks in each caller (easy to miss one). Signing the membership record (complex, and still allows replay).

## R4. Connection secrets tied to one enrollment (FR-028)

- **Decision**: Each enrollment generates a random `enrollmentId`. A pool agent's secret is `HMAC(newKey, enrollmentId)` using a **new** `HMACConfidentialKey`, not `JnlpAgentReceiver.SLAVE_SECRET`. `JnlpAgentDatabase.getSecretOf` and `SlaveComputer.getJnlpMac` return it for pool agents; all other nodes keep today's value.
- **Rationale**: Today's secret is `SLAVE_SECRET.mac(name)` and never changes for a name. Both WebSocket (`WebSocketAgents.java:88`) and TCP (`JnlpSlaveAgentProtocol4.java:132`) use `DATABASE`, so one change covers both. The `enrollmentId` is not a secret, so it may appear in `config.xml`.
- **Race to close**: The secret is checked long before the channel is attached. An old connection could pass the check, then attach after a re-enrollment. So:
  1. `DefaultJnlpSlaveReceiver.beforeChannel` records on the channel which `enrollmentId` the presented secret matched.
  2. `SlaveComputer.setChannel` gains a protected no-op hook called **inside** `channelLock`, just before the channel is assigned. `PoolComputer` rejects a channel whose id is not the currently accepted one.
  3. Re-enrollment first switches the accepted id under `channelLock`, and only if no channel is attached. It then replaces the node *outside* that lock.
- **Lock warning**: Never call `Nodes` while holding `channelLock`. `closeChannel` can run with the Queue lock held and then takes `channelLock`, so the opposite order can deadlock.
- **Alternatives**: Store a random secret per agent (a recoverable credential on disk). Mix the id into `SLAVE_SECRET` (plugins use that key directly; a separate key avoids any overlap).
- **Verified during implementation** (Remoting 3395.v6e5377b_0fb_3c): `JnlpProtocol4Handler` exposes the presented secret as the property `JnlpConnectionState.SECRET_KEY`, and the WebSocket endpoint passes it on as well. So pool agents are *not* limited to WebSocket; it is only the default of their launcher.

## R5. Strict limits without waiting on hooks (FR-019 to FR-022)

- **Decision**: Two short critical sections around an unlocked hook call, guarded by one process-wide `EnrollmentLedger` lock:
  1. **Reserve**: check everything, then reserve a place, a token use and the name in memory.
  2. **Hook**: no lock held.
  3. **Commit**: re-check pool, token, name and labels; save the token use; create or replace the node; release the reservation. On failure undo in reverse order.
- **Capacity rule**: `|current member names ∪ reserved new names| ≤ ceiling`. Reservations are counted per name, so two requests for the same new name need one place, and a returning member needs none.
- **Durability**: The token use is saved before the node. A crash between the two can waste a use but can never exceed a limit.
- **Trade-off**: A request may be told `pool_full` while another holds the last place and is later refused. That answer is retryable, and the snippets retry.
- **Lock order**: `EnrollmentLedger` → Queue lock, never the reverse. Code that can run under the Queue lock (`canTake`, `RetentionStrategy.check`, `setNode`) must not take the ledger lock.
- **Alternatives**: One lock per pool (moves need two and names are global, so deadlock risk for little gain: a commit is local work only). Optimistic retry without reservations (calls the hook for requests that then fail).
- **Changed during implementation**: Flushing the token count to disk for each enrollment took as long as everything else together. While other uses of the same token are reserved, `EnrollmentTokenStore.addUses` now saves those in advance and skips the writes they would need. The number on disk is never too low, so a crash can waste the uses of enrollments in progress but never exceeds a limit. `AgentPoolMaintenance` and shutdown write the exact number.

## R6. Not exhausting request threads (FR-021, SC-002)

- **Decision**: The request thread checks the size and token and reads the body. It then calls `startAsync()`. Reserve and commit run on a small fixed executor. Hook calls run on a separate executor, limited to 300 at once per pool and 500 overall. Above that, the answer is `503 busy` with `Retry-After`. Async timeout is 30 seconds.
- **Rationale**: Hundreds of request threads waiting 10 seconds on hooks would stall the UI for everyone. Every filter and the Stapler servlet in `web-fragment.xml` declare `async-supported`.
- **Risk**: Core has no `startAsync` use today, and a plugin-provided filter may not support async. The first implementation task must prove it end to end. If `isAsyncSupported()` is false, handle the request synchronously behind a non-waiting limit of 40, answering `503 busy` above it.
- **Alternatives**: Synchronous only (fails the slow-hook scenario at 300 machines).
- **Changed during implementation**: Pools take turns on the commit executor (8 threads). With one common queue, an enrollment in another pool waited 8.8 seconds behind a scale-out of 300 machines; now it takes well below a second.
- **Verified during implementation**: Asynchronous handling works through the complete filter chain (`EnrollmentAsyncTest`).

### Measurements

`AgentPoolLoadTest`, 2026-12-26. Intel Xeon Platinum 8488C with 192 processors, limited to 8 of them with `taskset`; JDK 21; XFS on network storage. Clients, hook and Jenkins shared the 8 processors, and a page and an enrollment in another pool were requested every 100 ms at the same time. So this is not the reference controller itself, only its number of processors.

| Load | Total | Median | 95% | Slowest | Slowest commit | Slowest page | Slowest enrollment in another pool |
|---|---|---|---|---|---|---|---|
| 300 at once, ceiling 300 | 4.1 s | 1.9 s | 3.9 s | 4.0 s | 74 ms | 41 ms | 301 ms |
| 50 at once for one place (1 success, 49 × 409) | 0.6 s | 390 ms | 437 ms | 440 ms | 181 ms | 142 ms | 362 ms |
| 300 at once, hook takes 9 s for 30 of them: the other 270 | 3.8 s | 2.1 s | 3.6 s | 3.8 s | 131 ms | 92 ms | 269 ms |
| 100 machines, one every 100 ms | 10.2 s | 27 ms | 61 ms | 181 ms | 155 ms | 57 ms | 233 ms |

- SC-002 (300 within 60 seconds) is met with a large margin. SC-003 (95% below half a second) is met at ten machines a second. It is *not* met when 300 arrive in the same instant, because commits are made one after the other.
- Most of a commit is the two forced disk writes for `config.xml` of the node, so results depend on the disk. When the same disk was busy with other work, 300 at once took up to 9 seconds. Before the change described in R5, one run took 33 seconds.
- Node listeners in core took less than 1 ms in total. Listeners of plugins run during the commit, too, and can slow it down.

## R7. Endpoint, authentication and crumbs (FR-018, FR-035, FR-055)

- **Decision**: `AgentPoolSet` implements `UnprotectedRootAction` with URL `agent-pools`. Its `getTarget()` requires Overall/Read for everything except the machine paths. Those are resolved **before** looking up the pool, so an unknown pool gives the same 401 as a bad token. A `CrumbExclusion` matches exactly `/agent-pools/<one segment>/enroll` and `/agent-pools/<one segment>/check-connection`.
- **Rationale**: `ReportingAction` sets the pattern for an unauthenticated root action with a crumb exclusion. `BasicHeaderProcessor` ignores non-`Basic` headers, so `Bearer` reaches the endpoint. The request's Jenkins identity is ignored even if a session cookie is sent.
- **Manage Jenkins link**: `AgentPoolsLink` reuses the URL `agent-pools`, as `CloudsLink` and `CloudSet` both use `cloud`.
- **Risk**: Plugins that treat every bearer token as their own could intercept the request. Document it.

## R8. Snippets need to know whether saved details still work (FR-040)

- **Decision**: Add `POST /agent-pools/<pool>/check-connection`: the connection secret as bearer, the agent name in the body, and 204 or 401 as the answer. It changes nothing and shares the failed-attempt limit.
- **Rationale**: This checkout does not contain the remoting source, so relying on how `agent.jar` exits after a rejected secret would be a guess. An explicit check separates "rejected" from "controller unreachable", so a network fault does not use up enrollments. It reveals nothing the `wsagents` endpoint does not already.
- **Loop**: check saved details → start `agent.jar -noReconnect` → when it exits, wait with increasing delay → repeat; enroll only on 401 or when nothing is saved.
- **Alternatives**: Parse agent output (fragile). Enroll on any failure (uses up tokens and replaces good details).
- **Verified during implementation**: `agent.jar -noReconnect` exits when an established connection ends, but keeps trying forever if the connection is refused or the controller cannot be reached. `-noReconnectAfter <duration>` (which excludes `-noReconnect`) gives up in both cases. The snippets use `-noReconnectAfter 60s`.

## R9. Tokens (FR-008 to FR-017)

- **Decision**: Value is `<6 chars [a-z0-9]>_<64 hex chars>`: a visible prefix, unique among the pool's stored tokens, plus 256 random bits. Only the SHA-256 is stored, as in `ApiTokenStore`. The current default token also keeps its value as a `Secret`; that copy is deleted when it is rotated or revoked.
- **Lookup**: An immutable in-memory index from hash to token, read without a lock. Unknown pools go through the same hashing.
- **Records**: Expired and revoked tokens are kept for 30 days, and longer while an agent's latest enrollment refers to them, so FR-012, FR-016 and SC-007 keep working.
- **Alternatives**: Reusing `ApiTokenStore` (tied to users, day-level expiry, no use counts). A slow password hash (no benefit at 256 bits, and costly at 300 requests).

## R10. Failed attempts (FR-036, FR-059)

- **Decision**: Check the token first; only **invalid** attempts use the per-source budget of 10 per minute, after which they get 429. A valid token always proceeds. Sources are IPv4 addresses or IPv6 /64 networks in a map capped at 10,000 entries.
- Unrecognized tokens go to a counter only. Expired and revoked tokens are recorded in the owning pool's Activity.
- Identical refusals (code, token, source, name) within 10 minutes become one entry with a count. After 100 distinct refusals for one token in that window, the rest share one overflow entry, so a leaked token cannot flush history by varying names.

## R11. Names (FR-024 to FR-027)

- **Decision**: Trim, then replace the characters `Jenkins.checkGoodName` rejects with `-`. Refuse (400) if empty, still invalid, longer than 128 characters or reserved. Compare names by NFKC form in lower case (`Locale.ROOT`).
- **Reserved**: `built-in`, `master`, `(built-in)`, `(master)`, `new`, `api`, `configure`, and the fixed operating system and architecture names.
- **Label conflicts** (403): labels of every other node including the built-in node (`getAssignedLabels`, which includes plugin-provided labels), labels set on any pool, and `Cloud.canProvision(new CloudState(atom, 0))` for the name and for any known label equal to it ignoring case.
- **Limits**: If a cloud plugin throws, refuse. A cloud that accepts *every* label blocks all enrollment; document it rather than silently lose the protection.
- **Late conflict**: `Nodes` keys are case-sensitive. After `addNodeIfAbsent`, scan again for a non-pool node with an equal name and undo the enrollment if one appeared.

## R12. Labels (FR-029 to FR-032)

- **Decision**: A reported label is valid only if it is at most 128 characters, `LabelAtom.needsEscape` is false, and it contains none of `'`, `"`, `,`, `=` or whitespace. Permitted patterns are literal text plus `*`, case-sensitive like Jenkins labels, matched without regular expressions.
- Membership stores the **raw reported and hook labels**, not only the accepted ones. Changing pool or permitted labels then recomputes existing agents both ways.
- Recognized without permission, lower-cased. OS: `linux windows macos darwin freebsd openbsd netbsd solaris aix`. Architecture: `amd64 x86_64 x64 arm64 aarch64 arm armv7l i386 i686 ppc64le s390x riscv64`.
- Executor settings apply at the next enrollment; the spec asks for immediate effect only for labels.

## R13. JSON handling (FR-034)

- **Decision**: Read at most 64 KB + 1 byte, reject nesting deeper than 8 with a small pre-scan, parse with a small strict parser of our own (`StrictJson`), then check every type explicitly. Produce JSON with `groovy.json.JsonOutput`.
- **Rationale**: `net.sf.json` reinterprets some string values (such as `"null"` or `"[…]"`) as JSON, which breaks strict type checks on untrusted input. Both parsers recurse, hence the depth check. Never expand numbers with `toBigInteger()` or `toPlainString()`; executors must already be an `Integer`.
- **Alternatives**: Jackson (not a core dependency).
- **Changed during implementation**: The plan was `groovy.json.JsonSlurper`. In all its modes it accepts input which is not JSON (`{`, trailing garbage, leading zeros) and damages large numbers, so invalid hook answers could have counted as valid. `net.sf.json` also reinterprets texts when it *writes* JSON, hence `JsonOutput`.

## R14. Admission hook client (FR-041 to FR-047)

- **Decision**: A small `HookHttpClient` over `Socket`/`SSLSocket`: POST only, HTTP/1.1, `Connection: close`, supporting `Content-Length` and chunked answers. For each hop it resolves the host once, checks **every** returned address, and connects to one of those `InetAddress` objects. TLS uses the original host name for SNI and certificate checks.
- **Rationale**: `java.net.http.HttpClient` and `HttpURLConnection` resolve names themselves and do not let the caller choose the address. Checking first and connecting later would allow DNS rebinding, which FR-045 forbids.
- **Always blocked**: loopback, unspecified (`0.0.0.0/8`, `::`), link-local, multicast, and known metadata addresses outside link-local (`fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`).
- **Needs approval**: RFC 1918, `100.64/10`, `fc00::/7`, `fec0::/10`, other special-use ranges, the controller's own interface addresses, the root URL's host, and hosts that do not resolve. IPv4 addresses embedded in IPv6 (mapped, 6to4, NAT64, Teredo) are unpacked and checked too.
- **Proxy**: `ProxyConfiguration` applies. Through a proxy, Jenkins cannot know the address contacted, so a host *name* needs approval; a public IP literal does not. A host that resolves locally to a blocked address is refused even if approved. Basic proxy authentication only.
- **Time limit**: One 10-second deadline covers DNS, connection, TLS, redirects and body, enforced by a watchdog that closes the socket.
- **"Unreachable"**: DNS failure for an approved host, connection or TLS failure, or a deadline with no status line received. Once a status line arrives, any problem is an invalid answer and refuses the enrollment.
- **Alternatives**: Pinning through a global resolver (affects the whole JVM). A new HTTP library (new core dependency). Certificate failure as a refusal (stricter, but FR-044 defines *no answer received* as unreachable; the default is refuse anyway).

## R15. Retention (FR-051)

- **Decision**: One `PeriodicWork` each minute removes expired agents, rotates default tokens, samples utilization and purges old token records. "Offline" means **no channel**, not `isOffline()`, which is also true for a connected agent marked temporarily offline. `PoolComputer.disconnectedAt` lives in memory and starts at controller startup or enrollment.
- **Rationale**: Not a `RetentionStrategy`, because those run under the Queue lock (`ComputerRetentionWork`), which would break the lock order in R5. An in-memory start time gives the full period after a restart.

## R16. Pool storage and reload (FR-007)

- **Decision**: `$JENKINS_HOME/agent-pools/<name>/` with `config.xml`, `tokens.xml` and `activity/`. Names are compared ignoring case. `Jenkins.loadTasks` loads pools just before `nodes.load()`, which covers startup and *Reload Configuration from Disk*. Until loaded, enrollment answers 503.
- **Rationale**: Token counts change on every enrollment and must not rewrite the configuration. `ItemListener.onLoaded` runs only from the constructor, not on reload.

## R17. Activity (FR-058)

- **Decision**: One JSON object per line in segment files of 500 entries, dropping the oldest segment once 5,000 newer entries exist. Pages are read from disk. Facts are cut to 4 KB per entry and hook bodies to 2 KB. Combined refusals append a new line with the same entry id at most once a minute; readers keep the last one.
- **Rationale**: 5,000 entries with 64 KB of facts would be about 320 MB per pool in memory. JSON encoding prevents forged lines.

## R18. Monitoring (FR-060)

- **Decision**: Platform MXBeans, `jenkins.agents.pools:type=AgentPool,name=<pool>` plus one instance-wide bean. Counters, totals and maximums only; no token or host data. First build time comes from `PoolComputer.taskStarted`.
- **Rationale**: Core has no metrics facility. JMX needs no dependency and is readable by common monitoring agents.
- **Alternatives**: A Prometheus endpoint (new format and access rules in core). An extension point (no known consumer yet).
- **Changed during implementation**: `Computer` objects are told when a build is accepted and completed, but not when it starts. `PoolComputer.StartListener` is an extension which passes this on.

## R19. Overview utilization (FR-004)

- **Decision**: 288 in-memory five-minute buckets of busy and total executors per pool. The page says when data started if that is under 24 hours ago.
- **Rationale**: Jenkins load statistics are also lost at restart. `LoadStatistics` is per label and cannot isolate a pool.

## R20. User interface

- **Decision**: Jelly views using existing `/lib/layout` and `/lib/form` tags, with one view per tab and `l:copyButton`. JavaScript goes in `src/main/js/pages/agent-pools/`, registered in `webpack.config.js`. No inline scripts. New token values are rendered once in the POST response with `Cache-Control: no-store`, never through a redirect or URL.
- **Navigation**: `AgentPoolSet` is a `RootAction` with an icon, so it appears in the dashboard side panel. The Nodes page has no side panel of its own, so the link goes in its app bar (`ComputerSet/index.jelly`).

## R21. Bootstrap snippets

- **Decision**: Text templates in resources, filled with only the root URL, pool name and token, each escaped for its target format. Remote root and agent name come from the enrollment response. The remote root is restricted when saved (absolute path, no quotes, `$`, backticks or control characters) so a shell can extract it safely.
- Tokens and secrets are passed through files (`curl -H @file`, `-secret @file`), never arguments.
- **Windows**: A real service needs a wrapper. Core already bundles WinSW as `windows-service/jenkins.exe` (`core/pom.xml`), so it is served as a fixed public file at `/agent-pools/windows-service-wrapper`.
- **Prerequisites**: cloud-init installs Java and curl. The systemd snippet needs both, Windows needs Java, and the DaemonSet uses the `jenkins/inbound-agent` image.
- **Changed during implementation**: The snippets also contain the root directories of the pool, since they need a place for `agent.jar` before the first enrollment. The common loop is in `agent.txt` and `install.txt`, which the other templates include. In Kubernetes, a refusal which cannot be retried ends the container, so it shows as `CrashLoopBackOff`.
- The Jenkins URL is read from `JenkinsLocationConfiguration`. `Jenkins.getRootUrl()` falls back to the `Host` header of the request, so a missing URL would go unnoticed and a client could choose what snippets contain.

## R22. Maintainers

- **Decision**: `PoolAccess` is the only place that decides access. User entries use the security realm's `getUserIdStrategy()`, group entries match authorities with `getGroupIdStrategy()`. Anonymous never matches. The `authenticated` group is allowed with a warning. Node operations run as `ACL.SYSTEM2` only after that check.
- No new `Permission` objects: they would appear in every authorization matrix and could be granted globally, contradicting FR-054.

## R23. Feature switch

- **Decision**: `SystemProperties.getBoolean("jenkins.agentpools.enabled", true)`, read at startup. An `ExtensionFilter` removes the root action, links, crumb exclusion, CLI commands and periodic work. `PoolAgent`, its descriptor and its secrets remain, so existing agents keep working.

## R24. Approved hook hosts

- **Decision**: A `GlobalConfiguration` in the Security category, holding exact host names or IP literals. It gives Configuration-as-Code support and administrator checks at no extra cost.

## R25. Decisions made during implementation

- **More classes than planned**: `PoolSettings` (an immutable snapshot of what can be configured, so that an enrollment never sees half of a change), `PoolForm`, `PoolAgentView`, `DroppedLabel` and `StrictJson`.
- **`internal_error`**: Failures to save are answered with 500 and this code, and everything is undone.
- **Last build**: The latest build of an agent is remembered in `last-build.txt` in the directory of the node. Finding it otherwise means searching all jobs.
- **Reserved pool names**: `index` and `checkname` as well, since they are addresses of pages.
- **Field help**: Short explanations are shown below the fields. Only permitted labels, move destinations and the hook URL have a separate help file.
- **Empty `--ttl`**: Refused like every other value which is not supported. Leaving out the option means 24 hours.
