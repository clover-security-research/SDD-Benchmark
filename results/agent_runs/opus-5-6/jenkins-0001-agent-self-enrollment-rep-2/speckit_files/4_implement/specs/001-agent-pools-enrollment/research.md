# Research: Agent Pools & Self-Enrollment

Findings come from reading this checkout (core 2.591-SNAPSHOT). Items not provable by reading are marked **verify**.

## R1. What a pool agent is, and where membership is stored

**Decision**: A pool agent is a normal `DumbSlave` with `JNLPLauncher`, `Mode.EXCLUSIVE` and the default retention strategy. Membership is a record in the pool's own directory, keyed by node name. A node is a pool agent only if the registry says so.

**Rationale**: `DumbSlave` is `final` and is the ordinary permanent agent, so Freestyle, Pipeline and agent permissions work unchanged. `Mode.EXCLUSIVE` makes `Node.canTake` reject unlabelled jobs. `ComputerSet.doCreateItem` copies nodes through XStream and `Computer.updateByXml` accepts whole nodes from anyone with Agent/Configure, so anything stored on the node can be copied or forged.

**Alternatives considered**: The PRD's node property: forgeable as above; adding a matching ID still needs the registry. A new `Slave` subclass: not an "ordinary" node, and breaks configuration of existing agents.

**Listener behavior**: deleted → drop member; renamed → member follows the node, so configuration cannot remove it from the pool; replaced by another node class → drop member. At startup and each minute, members without a node are dropped.

## R2. Exposing the endpoint without login or crumb

**Decision**: An `HttpServletFilter` handles the request, and a `CrumbExclusion` lets it past `CrumbFilter`. Both call one matcher on the **raw** request URI after the context path: method `POST` and `^/agent-pools/[a-z0-9][a-z0-9-]{0,62}/enroll$`, ignoring case. No decoding or path normalisation. `AgentPoolSet` is an ordinary `RootAction`.

**Rationale**: An `UnprotectedRootAction` would exempt all of `/agent-pools/**` from Overall/Read (`Jenkins.isSubjectToMandatoryReadPermissionCheck` works by prefix), and pool pages live there. Filter order is authentication → CSRF → plugin filters, so both parts are needed. `BasicHeaderProcessor` ignores non-Basic headers, so `Bearer` passes through. Using one strict matcher avoids the path-confusion class of bug `CrumbFilter` already guards against (SECURITY-1774).

**Alternatives considered**: `UnprotectedRootAction` with checks on every other page: one omission becomes a leak. A different URL: the contract fixes it.

## R3. Page URL

**Decision**: `AgentPoolSet` (RootAction) and `AgentPoolsLink` (ManagementLink) both return `agent-pools`.

**Rationale**: Same as `CloudSet`/`CloudsLink`. `/manage/...` falls back to `Jenkins.getDynamic`, which finds the root action, so `/manage/agent-pools/` works for Overall/Read. The link's `getRequiredPermission` is `Jenkins.READ`, as `NodesLink` does. Unlike `CloudSet`, the root action has an icon, which places it in the dashboard side panel.

## R4. Not blocking servlet threads

**Decision**: Use `startAsync`. Two executors, both running as SYSTEM: *enroll*, 8 threads and a queue of 2,000; *hook*, up to 500 threads with no queue and at most 350 in use per pool. When either is full, release claims and answer 503 `overloaded` with `Retry-After`. Limits are system properties.

**Rationale**: All core filters and the Stapler servlet declare `async-supported`. With no hook queue, a call either starts at once or is refused, so it can never wait for another's hook. The per-pool share stops one pool starving others, and exceeds the required 300.

**Alternatives considered**: Blocking with a semaphore: slow hooks would still occupy servlet threads. Virtual threads: core does not use them yet, and Java 21 pins carriers in `synchronized` code and DNS lookups; revisit later.

## R5. Exact limits under concurrency

**Decision**: One `ReentrantLock` per pool, held only for claim, commit, release and settings changes. A global map reserves the case-folded agent name across all pools. Slots in use = members + reserved slots. A claimed use is included in the persisted `uses`; failure decrements it. If the controller crashes mid-enrollment, the use stays spent, because losing one is safer than exceeding the maximum.

**Rationale**: Meets FR-026 and FR-027 while nothing is locked during the hook. Estimated commit cost is tens of milliseconds, so 300 serial commits fit well within 60 s — **verify** in the load test. If it does not hold, move `Node.save` out of the lock first.

**Alternatives considered**: The PRD's check-then-increment: exceeds limits under load. Lock-free counters: cannot make "recheck, then create the node" one step.

## R6. Adding, refreshing and moving nodes

**Decision**: New: `Nodes.addNodeIfAbsent`, treating `false` as `name_unavailable`. Returning or moved: build a `DumbSlave` with refreshed settings, carrying over other node properties and the temporary-offline cause, then `Nodes.replaceNode(old, new)`.

**Rationale**: `replaceNode` is what node configuration uses. It keeps the `Computer`, and build history follows the node name. A new object is needed because `remoteFS` is `final`. "Connected" means `Computer.getChannel() != null`; a temporarily-offline agent with a channel counts as connected. If a member exists but its node does not, removal is in progress, so refuse with `name_unavailable` rather than race `Nodes.removeNode`, which deletes the directory after dropping the node.

## R7. Names and label collisions (FR-029, FR-030)

**Decision**:
- Replace anything outside `[A-Za-z0-9._-]` with `-`. Then reject: empty, `.`, `..`, trailing dot, leading `-`, over 128 characters, built-in node names (`built-in`, `master` and their parenthesised forms), and Windows device names (they become directory names). Compare ignoring case; a returning machine keeps the existing node's spelling.
- A name conflicts with: assigned labels of any other node outside the pool, including the built-in node and labels from `LabelFinder`; a label for which any cloud says `canProvision`; labels of other pools; label atoms in job restrictions the pool is not permitted; and atoms of items now in the queue under the same rule. The returning node itself is excluded, since its self-label always equals its name.
- `JobLabelIndex` caches atoms from every item that is a `Queue.Task`. `SaveableListener` and `ItemListener` mark it stale; it is rebuilt on next use.

**Rationale**: `Node.getAssignedLabels` always adds the self-label. Scanning all jobs per enrollment would miss the 500 ms target on large controllers. The queue check covers Pipeline steps already waiting; labels only in an idle Jenkinsfile cannot be seen, which is recorded as a risk in the plan.

**Alternatives considered**: Refuse builds that match only by self-label: breaks jobs pinned to an agent, which are legitimate.

## R8. Labels

**Decision**: A label is valid if `Label.parseExpression` returns an atom of the same name, it has at most 100 characters, and contains no whitespace, control character, quote or angle bracket. Permitted labels match case-sensitively; `*` is the only wildcard. The member record stores accepted labels by source, so the node's labels can be recomputed when pool settings change. An administrator adding a label to the pool also adds it to the permitted list; if the same save *removes* a permitted entry, removal wins for labels the pool already had.

Changes to pool labels and permitted labels apply to existing agents at once. Executors and work directory apply at next enrollment, to avoid disturbing running agents.

## R9. Retention

**Decision**: `AgentPoolMaintenance` removes agents; no custom `RetentionStrategy`. `ComputerListener.onOffline`/`onOnline` keep an in-memory disconnection time, and the periodic pass fills any gap. The clock starts at the latest of disconnection, enrollment and controller startup.

**Rationale**: `ComputerRetentionWork` calls `check` holding the Queue lock, and removing a node deletes files. A strategy could also be changed in node configuration. Since startup is a lower bound, disconnection times need no persistence.

**Alternatives considered**: The PRD's dedicated strategy: rejected for both reasons.

## R10. Tokens

**Decision**: 32 random bytes as 52 lowercase base32 characters, with no fixed prefix. Store SHA-256; compare in constant time. The first 6 characters are the display prefix, regenerated if already used in the pool. Only the current and previous default tokens also keep the value, as `Secret`. Unknown pools do the same hash work and get the same answer.

**Rationale**: 226 random bits remain beyond the prefix. High-entropy values need no slow hash. A fixed prefix such as `jpe_` would leave only two distinguishing characters in the six shown, making `revoke-enrollment-token` ambiguous; base32 also avoids values starting with `-`.

Token metadata is kept for as long as a member refers to it, and for 30 days after expiry, so *Remove agents enrolled with this token* keeps working after revocation.

## R11. Hook client and destination checks

**Decision**:
- Administrators list exact origins, `scheme://host[:port]`, `http` or `https` only. No wildcards; no user info in URLs.
- **Direct**: resolve once, refuse if *any* address is blocked, connect a socket to a checked address, then use TLS with SNI and HTTPS host-name verification against the original host. HTTP/1.1 with `Connection: close`.
- **Via the configured proxy**: `ProxyConfiguration.newHttpClientBuilder()` with `Redirect.NEVER`. IP literals are still checked; host names resolve at the proxy.
- Redirects 301, 302, 303, 307 and 308 are followed by our code, at most 5, each re-checked, always resending the POST body. The secret is sent only to the configured origin.
- One 10-second deadline covers DNS, connect, TLS, all redirects and reading. Expiry closes the socket.
- Read at most 64 KB of body and 16 KB of headers. Larger means invalid.

Blocked: loopback, any-local, `0.0.0.0/8`, link-local, multicast, `fd00:ec2::/32`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`, and IPv4 addresses embedded in IPv6 (mapped, 6to4, NAT64). Private ranges are allowed, since inventory services live there.

**Rationale**: `HttpClient` offers no resolver hook. Relying on the JVM's DNS cache leaves a gap and depends on configuration.

**Consequence**: a test stub on `localhost` is always refused. Unit and functional tests inject an `AddressPolicy`; there is deliberately no system property to relax it.

## R12. JSON

**Decision**: `StrictJson`: RFC 8259, depth ≤ 8, duplicate keys rejected, strings kept exactly, safe output escaping. Used for enrollment, hook and Activity.

**Rationale**: json-lib (`net.sf.json`) is core's only JSON library. It merges duplicate keys into an array, accepts text that is not JSON (unquoted keys, octal numbers), and fails with `StackOverflowError` on nesting that fits into 64 KB. **Verified** by `StrictJsonTest`, which also showed that the version bundled with core keeps strings such as `"[a]"` and `"null"` as they are, contrary to what this section assumed at first. The REST API still uses Stapler's exporter.

## R13. Activity storage

**Decision**: One JSON object per line, appended to `activity.log`; compacted to the latest 5,000 by atomic rewrite when it reaches 6,000. Invalid-token attempts become at most one entry per pool per hour, with a count and last address. Repeated identical refusals (reason, name, token) within 10 minutes also collapse into one counted entry. Attempts against unknown pools only increment a metric.

**Rationale**: Meets FR-042 and FR-058; escaping prevents forged entries.

## R14. Root URL

**Decision**: Use `JenkinsLocationConfiguration.get().getUrl()`. If empty, an authenticated enrollment gets 503 `controller_not_configured`.

**Rationale**: `Jenkins.getRootUrl()` falls back to the request's address, which FR-065 forbids.

## R15. Bootstrap snippets

**Decision**:
- Shell snippets need `curl` and Java. The success response is one compact line with a fixed key order, so `sed` anchored at the start can extract strictly validated values without `jq`. PowerShell uses `ConvertFrom-Json`.
- The token reaches `curl` through `--config -` on standard input from the shell's built-in `printf`. The agent reads its secret with `-secret @file`.
- After a failed agent run, probe `/wsagents/` with the saved name and secret. Only 403, or 400 with `no such agent`, means the details are dead and triggers enrollment. Any other result, including a network error, keeps them. A regression test pins those two responses of `WebSocketAgents`. The agent is run with `-noReconnect` so control returns to the loop — **verify** exit behavior with the bundled Remoting.
- Windows uses WinSW, already bundled in core as `/windows-service/jenkins.exe`, served as `/jnlpJars/winsw.exe`. That path is already public and allow-listed; only this one name is added.
- The Kubernetes snippet has a Secret, a ConfigMap and a DaemonSet with a `hostPath` directory, so a restarted pod keeps its identity.

**Alternatives considered**: `python3`/`jq`: absent from the inbound-agent image and minimal hosts. Downloading WinSW from GitHub: fails on isolated networks. Scheduled task: not a service.

**Limit**: a pasted token lasts at most 7 days. Rarely rebuilt templates must fetch the current default token through the API; the tab says so.

## R16. Metrics

**Decision**: One JMX MXBean per pool plus one global, with cumulative counters. See [contracts/metrics.md](contracts/metrics.md).

**Rationale**: Built into the JDK, needs no plugin, and common monitoring agents read it. Core already uses the platform MBean server. Counters let the consumer compute per-minute rates.

**Alternatives considered**: A public Java extension point: a permanent API with no confirmed consumer. A `/metrics` page: new access rules and format.

Time to first build uses `ExecutorListener.taskStarted`, which covers Freestyle and Pipeline executors.

## R17. Utilization

**Decision**: Sample busy and online executors each minute into 288 five-minute buckets, saved as they close. Overview shows the 24-hour average (busy ÷ online executor-minutes), and says so when less data exists.

**Rationale**: Core `LoadStatistics` are per label, not per pool, and several pools can share a label.

## R18. Disabling the feature

**Decision**: `ExtensionFilter` over a restricted marker interface, public because the CLI commands in `hudson.cli` carry it too, reading `SystemProperties.getBoolean("jenkins.agentpools.enabled", true)` at startup.

**Rationale**: Makes components absent rather than hidden, including from CLI `help`.

## R19. Maintainer matching

**Decision**: USER entries compare `Authentication.getName()` using the realm's user `IdStrategy`; GROUP entries compare authorities using its group `IdStrategy`. `anonymous` is refused as either. `authenticated` is accepted as a group with a warning, since an administrator may intend it. An anonymous request is never a maintainer.
