# Research: Agent Pools and Self-Enrollment

Research was grounded in the current Jenkins checkout (version 2.591-SNAPSHOT) and the feature specification. The Constitution file is an unfilled template and contributes no additional constraints.

## Decision: Implement this as Jenkins core functionality

**Decision**: Add the feature in the existing `core` module, using Jenkins `@Extension` points, core UI resources, and existing test modules.

**Rationale**: The feature needs first-class node lifecycle integration, new navigation, ACL/permission behavior, a userless token-authenticated endpoint, CLI commands, and retained agent state. These are all core concerns and established extension patterns. `core/src/main/java/jenkins/agents/CloudSet.java` demonstrates a Jenkins root action and cloud navigation, while `core/src/main/java/hudson/cli/` contains built-in CLI extensions.

**Alternatives considered**: A standalone plugin would separate release and API lifecycle from the specified core behavior, and would still rely on public core APIs for node ownership, permissions, inbound connection details, and scheduling. A new Maven module is not needed for this feature's existing core architecture.

## Decision: Keep pool records separate from native node persistence

**Decision**: Persist pool configuration, tokens, membership metadata, and activity in a dedicated `Saveable`/`XmlFile`-backed store under Jenkins home. Continue to persist agents through the native node registry and node config files.

**Rationale**: `hudson.model.Node` saves through its parent and `jenkins.model.Nodes` owns node insertion and lookup. The pool record has different ownership and includes token metadata and bounded activity, so storing it with nodes would conflate lifecycles. A dedicated store also provides a clear place to enforce pool-level permissions, serialization limits, and atomic quota reservation. `GlobalConfiguration` remains appropriate for instance-wide enablement or defaults, but not as the sole container for all pool and activity records.

**Alternatives considered**: Putting every field in a global descriptor would bind pool-domain persistence to system-configuration UI and produce one increasingly large configuration object. Building an alternate node registry would duplicate Jenkins node persistence and conflict with native computer behavior.

## Decision: Represent enrolled machines as ordinary, exclusive-mode inbound agents

**Decision**: Create/update `hudson.slaves.DumbSlave` nodes with the existing `JNLPLauncher`, register through `Jenkins`/`Nodes`, and set node mode to exclusive. Store a stable pool identifier and enrollment facts in separate pool metadata.

**Rationale**: `DumbSlave`, `SlaveComputer`, and `JNLPLauncher` already implement supported inbound connection and agent behavior. Exclusive mode ensures that an agent does not take a job without a matching label expression. `jenkins.model.Nodes.addNodeIfAbsent` provides a native name-conflict safeguard, and native node pages retain ordinary Jenkins behavior and computer permissions.

**Alternatives considered**: A new `Node` subclass or connection protocol would duplicate Jenkins remoting, queue, and computer behavior. A `RootAction` (rather than only a `ManagementLink`) is required for navigation visible to users with Overall/Read; `ManagementLink` is admin-oriented.

## Decision: Use one-time bearer tokens stored as digests

**Decision**: Generate cryptographically random enrollment secrets, return the full value only in the creation response, persist a one-way digest and metadata, and validate submitted bearer tokens using a constant-time digest comparison. Never include raw token values in logs, exports, page model getters, or persisted pool records. Store the admission shared secret encrypted at rest with Jenkins `Secret`.

**Rationale**: The token is a credential accepted without a Jenkins user session; hashing limits damage from disclosure of persisted pool data and enforces the one-time-display requirement. Jenkins already uses `hudson.util.Secret` for recoverable configured secrets.

**Alternatives considered**: Persisting cleartext tokens or returning them in later views violates the specification's disclosure boundary. Storing only an irreversible digest is unsuitable for the configured admission shared secret, which Jenkins must send to the external service.

## Decision: Bound enrollment request bodies

**Decision**: Limit the complete enrollment JSON body to 64 KiB and return a machine-readable `REQUEST_TOO_LARGE` error for larger input.

**Rationale**: Machine facts are intentionally extensible and are retained for activity and agent metadata. A finite request bound prevents an unauthenticated public enrollment route from accepting arbitrarily large payloads and multiplying their storage cost across up to 5,000 activity entries.

**Alternatives considered**: An unbounded body would preserve arbitrary payload size but creates unnecessary memory and persistent-storage exposure. A structured schema with fixed fact names would constrain legitimate inventory integrations beyond the feature's stated needs.

## Decision: Reserve quotas briefly and call admission services outside locks

**Decision**: On enrollment, atomically check and reserve one token use and one pool slot under a short pool-scoped lock. Call the optional admission service without holding the lock. Commit usage and membership on success; release the reservation on failure. Account for in-flight reservations when evaluating later requests.

**Rationale**: `Nodes.addNodeIfAbsent` handles name uniqueness but does not protect pool ceilings or token use limits. Reservations make concurrent claims bounded, while releasing synchronization around the HTTP call ensures one slow admission request does not serialize unrelated eligible requests. The external check uses a 10-second timeout and records outcome and latency.

**Alternatives considered**: Holding a pool or Jenkins node lock across HTTP would allow a slow service to stall unrelated enrollment and administration. Checking counts before the hook without reserving capacity allows concurrent requests to exceed the ceiling or token limit.

## Decision: Do not follow admission redirects

**Decision**: Treat a redirect as an uninterpretable admission response, do not follow it, and apply the pool's configured failure choice while recording the redirect outcome.

**Rationale**: Admission requests may contain reported machine facts and the shared secret. Following redirects can forward sensitive data to another origin and makes the configured endpoint's trust boundary unclear. The specification says redirects may be followed rather than requiring it; not following them makes the behavior deterministic and safer.

**Alternatives considered**: Following redirects could preserve some service deployments but risks cross-origin credential disclosure. A configurable redirect policy is unnecessary for v1 and increases the security-sensitive option surface.

## Decision: Use Jenkins Stapler APIs and native CLI commands

**Decision**: Expose the user-visible pool area as a core `RootAction` with Jelly views and Stapler `Api` JSON/XML exports. Add an `AgentPoolsLink` in the Manage Jenkins area with its required permission set to Overall/Read, and add contextual links from the dashboard and Nodes view. Require POST and pool-specific permission checks for mutations. Add CLI functions as core `CLICommand` extensions. Provide a dedicated read-only pool metrics endpoint in JSON/XML with documented rolling windows and definitions.

**Rationale**: Jenkins model objects and actions already expose JSON/XML through `@ExportedBean` and `@Exported` (`hudson/model/Api.java`, `Computer.java`). `ManagementLink` supplies the Manage Jenkins integration and can expose a different explicit permission, while `RootAction` and action factories cover direct and contextual navigation. CLI commands are core extensions and can match UI authorization. A distinct metrics endpoint satisfies the metrics requirement without assuming an exporter plugin is installed; this checkout contains `micrometer-observation` but no general core metrics registry/exporter convention.

**Alternatives considered**: Relying on the default `ManagementLink` permission would hide the entry from Overall/Read users. Exposing token fields through default serialization risks accidental cleartext export; token values will have no exported getter. Depending on the optional metrics plugin would make FR-024 unavailable on a default Jenkins installation. Adding a metrics library and exporter dependency solely for this feature is not necessary when a stable read-only API can expose the required metrics.

## Decision: Schedule default rotation and offline retention with Jenkins work facilities

**Decision**: Implement pool background maintenance using Jenkins scheduled work backed by `jenkins.util.Timer`, and use a bounded recurring interval for default-token rotation and offline-agent retention checks.

**Rationale**: Jenkins already uses `AperiodicWork`/`Timer` for controller maintenance (`hudson/slaves/ComputerRetentionWork.java`). This follows established lifecycle and shutdown behavior, and allows edits to take effect without restart.

**Alternatives considered**: A private thread or executor would need separate lifecycle, shutdown, and controller-reload handling. Per-agent schedules would be more complex than scanning the feature's bounded pool-agent set on a recurring maintenance run.

## Decision: Preserve existing Jenkins build and test conventions

**Decision**: Use Java and the repository's Maven build/toolchain. Unit coverage belongs with `core`; JenkinsRule and UI/API/CLI integration coverage belongs in `test`. Use existing Jelly UI resources under core.

**Rationale**: The repository is a multi-module Maven project and has both `core/src/test/java` and `test/src/test/java` source trees. The test module already groups integration tests by package (including `test/src/test/java/jenkins/agents`).

**Alternatives considered**: Adding a new language, UI stack, or test framework would depart from local project structure without a feature need.

## Resolved design questions

- **Where state lives**: Pool domain state is stored separately under Jenkins home; agents remain native nodes.
- **How a machine authenticates**: `Authorization: Bearer <enrollment-token>` over HTTPS, with no Jenkins session or user account.
- **How normal agents connect**: Return the node identity and native inbound-agent connection details using the configured Jenkins root URL.
- **How capacity is protected**: Short synchronized reservations count both active agents and in-flight enrollment requests; no lock spans the admission call.
- **How admission failures behave**: Use the pool's fail-open/fail-closed setting for unavailable or unparseable outcomes; record outcomes and bounded previews. Redirects are not followed.
- **How metrics are exposed**: A read-only Stapler endpoint returns enrollment/refusal rates, admission latency, current pool agent counts, and enrollment-to-first-build duration in JSON/XML.
- **What the constitution requires**: No enforceable principles are present in the current placeholder constitution.
