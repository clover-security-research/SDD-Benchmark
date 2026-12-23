# Research: Agent Pools & Self-Enrollment

## Jenkins module and language baseline

**Decision**: Implement this as a Jenkins core feature in Java, using the existing Maven reactor, core extension points, Stapler/Jelly, and `test` module's Jenkins test harness. Follow the Java baseline configured by the repository's Jenkins Maven parent (21 in this checkout's CI).

**Rationale**: The requirement modifies Jenkins' node registry and inbound-agent lifecycle and needs core navigation, permissions, CLI, and persistence. The repository is organized into `core`, `war`, `cli`, `test`, and supporting Maven modules; Jenkins core Java and Jelly resources are the natural location. `.github/workflows/publish-release-artifact.yml` builds with JDK 21.

**Alternatives considered**: A separate plugin would add a deployment dependency and complicate the required core navigation/node integration. A new service/module would duplicate Jenkins extension and persistence conventions without isolating a useful boundary.

## Agent representation and persistence

**Decision**: Create normal inbound `Slave` nodes with `JNLPLauncher` and WebSocket enabled. Add a persisted `NodeProperty` for pool membership and enrollment provenance. Persist pool configuration and tokens through a `GlobalConfiguration`-style manager; persist bounded activity separately per pool using Jenkins XML persistence.

**Rationale**: `Node` and `Slave` are Jenkins' persisted machine configuration, while build history and runtime state remain keyed to the standard node name. `Jenkins.getNodes()` is canonical, and `Jenkins.addNode` replaces a same-name node, so enrollment must reject a manual-node collision before calling it. The membership property allows pool management without changing the ordinary agent model. Separate activity persistence avoids rewriting configuration on every event.

**Alternatives considered**: A custom pool node type would make agents less compatible with existing node views and job scheduling. Keeping all membership only in an external map risks drifting from node lifecycle. Keeping 5,000 activity events in the global configuration would make routine configuration saves increasingly expensive.

**Repository references**: `core/src/main/java/hudson/model/Node.java`, `core/src/main/java/hudson/model/Slave.java`, `core/src/main/java/jenkins/model/Jenkins.java`, and `core/src/main/java/hudson/slaves/ComputerRetentionWork.java`.

## Enrollment transport and inbound connection

**Decision**: Expose one narrowly scoped `POST /agentPools/{pool}/enroll` endpoint. Accept the enrollment token as an `Authorization: Bearer` credential, validate a bounded JSON request, and return the standard inbound agent name/secret/controller URL/WebSocket/work-directory data. Require POST and exempt only this exact enrollment path from crumb checks; leave all management operations authenticated.

**Rationale**: Jenkins' existing WebSocket agent endpoint is an `UnprotectedRootAction` that explicitly validates the agent's name and secret. Root actions, `@RequirePOST`, and `CrumbExclusion` are existing mechanisms for the public machine request. A pool token provides the request's authority, while excluding the token from URLs avoids URL, proxy, and access-log leakage. Jenkins' `JenkinsLocationConfiguration`, `JNLPLauncher`, and `JnlpAgentReceiver` provide the controller URL, inbound mode, and agent secret patterns.

**Alternatives considered**: Requiring a Jenkins user account conflicts with machine bootstrap. Disabling CSRF protection globally weakens unrelated routes. A new agent protocol would duplicate the supported inbound WebSocket experience.

**Repository references**: `core/src/main/java/jenkins/agents/WebSocketAgents.java`, `core/src/main/java/hudson/security/csrf/CrumbExclusion.java`, `core/src/main/java/hudson/slaves/JNLPLauncher.java`, and `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java`.

## Concurrent capacity, uses, and admission checks

**Decision**: Validate the request and token before contacting the admission service. Run the 10-second hook request without holding pool, node-registry, or queue locks. After the hook completes, enter a short serialized commit: use per-pool locks for token/capacity state and a keyed node-name lock for the global same-name collision/update. Re-check token state and ownership, enforce agent ceiling and token-use limit, add/update node membership, consume the token use, and persist the outcome. For cross-pool moves, acquire source/destination pool locks in deterministic name order and write the move event to both pools.

**Rationale**: A slow external service must not block independent enrollments. The final recheck and commit must be serialized to prevent concurrent requests from overshooting the pool ceiling or token limit. Jenkins' `addNode` replacement semantics require the collision check in the same serialized section as the update, including when same-name requests target different pools.

**Alternatives considered**: Holding a global or pool lock during the hook violates the concurrency scenario. Consuming token uses before the hook would charge failed requests and allow unnecessary exhaustion. Reserving capacity outside the commit requires durable lease/rollback state and is unnecessary if the only serialized region is short.

## Authorization and management surfaces

**Decision**: Add a single pool service authorization boundary for administrator or named pool maintainer operations. Use existing Jenkins identities and groups. Surface UI via core Jelly pages and a read-visible navigation entry; expose permission-filtered Stapler JSON and the required CLI operations as `CLICommand` extensions. All three surfaces call the same service methods.

**Rationale**: Jenkins `ManagementLink` entries default to admin visibility, which would hide delegated pool management; expose the link at read permission and apply pool-specific checks at each operation. Existing `CLICommand` conventions support delegated authenticated automation, while Stapler export fits the established `api/json` mechanism.

**Alternatives considered**: Admin-only page visibility prevents maintainers from operating pools. Duplicating checks in UI, API, and CLI risks permission drift. A separate REST framework is not used by this core checkout.

**Repository references**: `core/src/main/java/hudson/model/ManagementLink.java`, `core/src/main/java/hudson/cli/CLICommand.java`, `core/src/main/java/hudson/cli/CreateNodeCommand.java`, and `core/src/main/resources/hudson/model/ComputerSet/index.jelly`.

## Metrics and audit events

**Decision**: Keep the durable 5,000-event pool history in a bounded per-pool store. Implement low-cardinality counters and timers for enrollments, refusals, admission latency, agent counts, and enrollment-to-first-build using Micrometer meters. Use Micrometer Core in the existing dependency family and publish meters through the global registry so configured Micrometer integrations can export them; do not make an optional metrics plugin a hard runtime dependency.

**Rationale**: The checkout has `micrometer-observation` in `core/pom.xml` but no core `MeterRegistry` or metrics exporter. A direct optional-plugin dependency would make core feature availability depend on an add-on and is not supported by this module layout. Micrometer meter names and fixed low-cardinality tags give configured registry integrations access to the required values, while the event store remains authoritative for audit details.

**Alternatives considered**: Telemetry is not a substitute for operational counters/timers. Activity records are too detailed and high-cardinality to use as metrics. Hard-coding the Metrics plugin API would couple Jenkins core to an optional plugin. Creating a new metrics backend is out of scope.

**Repository references**: `core/pom.xml` declares `io.micrometer:micrometer-observation`; a source search found no core `MeterRegistry`, `MetricRegistry`, or exporter.

## Historical pool utilization

**Decision**: Persist a separate pool utilization sample every five minutes and retain at least 24 hours (289 samples or more), independent of the 5,000-event activity ring. Each sample records pool agent count, online agent count, configured executors, and busy executors.

**Rationale**: The Overview requirement needs a prior-24-hour graph. The audit event limit does not guarantee enough history during high event volume, and Micrometer exporter retention is deployment-specific. Explicit samples make the UI history predictable without turning operational metrics into audit data.

**Alternatives considered**: Reconstructing every graph from the bounded event list can lose history early. Relying on an installed metrics backend's retention is not portable across Jenkins instances.

## Retention and token rotation

**Decision**: Implement cleanup and default-token rotation as Jenkins scheduled work using the shared timer extension patterns. Remove only pool-owned offline agents past the configured retention deadline unless the membership is marked keep; rotate the default token one day before expiry while allowing its predecessor through its own expiry.

**Rationale**: Jenkins has `PeriodicWork`/`AperiodicWork` and `ComputerRetentionWork` for scheduled controller work. The existing `RetentionStrategy` path can execute under the queue lock, so the feature-specific cleanup must not run admission hooks there and should make short node changes only.

**Alternatives considered**: A private unmanaged scheduler adds lifecycle and shutdown complexity. Removing pool membership from ordinary retention logic risks touching manually managed agents.

## Scope decisions carried from the approved specification

**Decision**: Keep pools instance-wide; tokens expire within at most seven days (no non-expiring CLI token); default retention is 10 minutes; the default token rotates one day before expiry; no maintenance mode, Ansible example, job-label autocomplete, or cost estimator in v1.

**Rationale**: These choices are explicit in the specification's assumptions and settled PRD questions. The security requirement that every token expires takes precedence over the conflicting `--ttl 0` example.

**Alternatives considered**: No additional v1 scope is added.
