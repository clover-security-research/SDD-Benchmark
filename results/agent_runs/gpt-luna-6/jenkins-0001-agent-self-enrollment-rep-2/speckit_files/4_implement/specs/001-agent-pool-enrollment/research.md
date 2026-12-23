# Research: Agent Pools and Self-Enrollment

## Decision 1: Implement this as Jenkins core functionality

**Decision**: Add the feature under `core/src/main/java/jenkins/agents/pools` and render its pages with Jelly resources under `core/src/main/resources/jenkins/agents/pools`.

**Rationale**: The requested behavior is instance-wide, extends core agent lifecycle and scheduling, and must ship with core pages and CLI commands. The closest routing and UI precedent is `jenkins.agents.CloudSet`, a core `RootAction` with Stapler routes and matching Jelly resources.

**Alternatives considered**: A plugin module or separate service would add a deployment dependency and would not own node creation, inbound connection configuration, and global agent permissions as directly as core.

## Decision 2: Use ordinary inbound agents and preserve same-name pool agents in place

**Decision**: Create new agents as `hudson.slaves.DumbSlave` nodes with `hudson.slaves.JNLPLauncher`, and use `Node.Mode.EXCLUSIVE` so unlabeled jobs are not assigned. Attach a hidden `AgentPoolNodeProperty` for pool ownership and enrollment metadata. On same-name re-enrollment, update the existing pool node through supported setters and `Jenkins.updateNode`; never replace a non-pool node with an enrollment.

**Rationale**: `DumbSlave` is Jenkins' normal permanent agent implementation. `DefaultJnlpSlaveReceiver` verifies that an inbound agent name maps to an inbound-capable node; `SlaveComputer.getJnlpMac()`/`JnlpAgentReceiver.SLAVE_SECRET` provides the existing name-bound connection secret. Jenkins' `Node` label matching already handles pool agents, while exclusive mode prevents an empty job label from matching. `Jenkins.addNode` replaces a same-name node and `Nodes.removeNode` disconnects and deletes it, so in-place update is the safer path for returning agents. `NodeProperty` carries pool-specific state without changing the standard node kind.

**Repository evidence**: `core/src/main/java/hudson/slaves/DumbSlave.java`, `JNLPLauncher.java`, `SlaveComputer.java`, `jenkins/slaves/DefaultJnlpSlaveReceiver.java`, `jenkins/slaves/JnlpAgentReceiver.java`, `hudson/model/Node.java`, `hudson/model/Slave.java`, and `jenkins/model/Nodes.java`.

**Alternatives considered**: A custom node/computer pair would duplicate the standard inbound-agent lifecycle. Replacing an existing node with `Jenkins.addNode` risks unnecessary computer churn and does not make name collisions safe. A collision with a node not marked as a pool member is refused.

## Decision 3: Hash user tokens and narrowly encrypt the default bootstrap token

**Decision**: Generate cryptographically random opaque tokens. User-created tokens retain only a SHA-256 digest and metadata, compare digests in constant time, and return plaintext only in the creation response. The default token is retained both as a verification digest and as a Jenkins `Secret` encrypted value; the full default token is revealed only in the Bootstrap page to pool maintainers/administrators. Readers can view the Bootstrap page but see a token placeholder. No token plaintext or digest is included in JSON/XML exports, later token listings, or logs.

**Rationale**: The specification requires both that a token's full value is shown once at creation and that Bootstrap instructions remain prefilled with the current default token, including after page reload and automatic daily rotation. A hash-only store cannot provide a reusable template after the creation response. Encrypting only the system-managed default token is the smallest implementation choice that keeps bootstrap instructions usable while keeping regular tokens one-time visible and restricting reusable-secret access to maintainers/admins. `jenkins.security.apitoken.ApiTokenStore` is the hash-only precedent; `ApiTokenProperty` demonstrates POST-only token creation and explicit permission checks. Jenkins inbound secrets are derived from the agent name and do not require retaining the enrollment token.

**Spec conflict and selected tradeoff**: The default token is an explicit exception to the one-time-display rule because the same spec requires its plaintext in reusable startup examples. The Bootstrap route must hide that plaintext from Overall/Read users even though the page itself is readable to them. If strict one-time visibility is mandatory for default tokens too, product requirements must instead allow a placeholder and require token creation before copying each startup example.

**Alternatives considered**: Keeping all values hash-only prevents future bootstrap examples from containing the current token. Storing all tokens encrypted and revealing them repeatedly would violate one-time visibility more broadly and expose user-created credentials. Showing the default token to every reader would violate the spec's token-view permission boundary.

## Decision 4: Persist feature records separately from global configuration

**Decision**: Keep only the enabled setting in an `AgentPoolsConfiguration` global configuration. Store per-pool configuration, token records, bounded activity, and utilization samples in separate XML-backed files beneath `$JENKINS_HOME/agent-pools/`, using Jenkins `XmlFile`/`Saveable` save patterns.

**Rationale**: `GlobalConfiguration` is the expected pattern for a small instance-level setting. Pool and history data can be independently updated and bounded; retaining all activity in a global configuration would rewrite an increasingly large object for routine changes. `jenkins.security.apitoken.ApiTokenStats` separates usage/statistics persistence from user configuration, and `ApiTokenProperty` provides token lifecycle precedent.

**Repository evidence**: `core/src/main/java/jenkins/model/GlobalConfiguration.java`, `jenkins/console/ConsoleUrlProviderGlobalConfiguration.java`, `jenkins/security/apitoken/ApiTokenStats.java`, and `ApiTokenProperty.java`.

**Alternatives considered**: One global XML file is simpler initially but couples all pools, token operations, and the 5,000-event history limit to one repeatedly rewritten object. A database introduces a dependency and migration model not used for this core feature.

## Decision 5: Reserve quotas atomically, but do not hold a lock through admission HTTP

**Decision**: Use a single in-process store transaction/reservation mechanism to reserve both a pool slot and a token use. Run the configured admission call outside the lock, then revalidate and commit agent persistence, token use, and activity. Release the reservation for every refusal or error; compensate if feature-store persistence fails after the node is written.

**Rationale**: Jenkins' node APIs persist node changes but do not enforce pool or token quotas. Reservations let concurrent requests account for in-flight work. The spec permits 300 concurrent enrollments and requires a slow admission request not to stall independent attempts, which rules out holding the store lock for the full HTTP round trip.

**Alternatives considered**: Checking counts and then adding an agent without a reservation permits races at the last slot/use. Holding a global lock across admission would serialize unrelated machines and make a 10-second external service delay block the pool.

## Decision 6: Use Jenkins scoped permissions, Stapler, and CLI extension conventions

**Decision**: Use `Overall/Read` for readable pool pages/data; allow named pool maintainers and administrators to manage pool settings, tokens, and agents; require administrator permission for pool creation/deletion, capacity, and maintainer assignment. Put checks in model operations as well as every route and CLI command. Use a normal `RootAction` for pages and a separate token-authenticated, POST-only unprotected route with a narrowly scoped crumb exclusion for enrollment. Implement CLI operations as `@Extension` classes extending `CLICommand`.

**Rationale**: `jenkins.agents.CloudSet` demonstrates the core `RootAction`/`StaplerProxy` pattern and checks access before returning its target. `UnprotectedRootAction` is used by machine-facing functionality such as `jenkins.agents.WebSocketAgents`; it must not be used to expose pool management. Jenkins CLI examples such as `hudson.cli.DeleteNodeCommand` use extension-discovered `CLICommand` implementations.

**Repository evidence**: `core/src/main/java/jenkins/agents/CloudSet.java`, `jenkins/agents/WebSocketAgents.java`, `hudson/model/UnprotectedRootAction.java`, `hudson/security/csrf/CrumbExclusion.java`, and `hudson/cli/DeleteNodeCommand.java`.

**Alternatives considered**: Requiring administrator access for every pool action defeats delegated ownership. Exposing the entire root action as unprotected would expose management routes. A token-authenticated request is the machine's credential; it is not a browser session or Jenkins account.

## Decision 7: Provide Jenkins structured API projections and core CLI commands

**Decision**: Expose safe pool DTOs through Jenkins' `@ExportedBean`/`@Exported` API so page resources support Jenkins JSON/XML endpoints. Construct permission-filtered projections; include token metadata only for authorized maintainers/admins and never export token digests/plaintext. Implement list-pools, create-token, revoke-token, and remove-agent as CLI commands with the same authorization and seven-day maximum token lifetime as UI operations.

**Rationale**: Jenkins' standard `/api/json` and `/api/xml` behavior uses exported model beans and preserves existing client conventions. The core CLI uses registered `CLICommand` extensions and args4j. Central service methods prevent interfaces from drifting in permissions or validation.

**Alternatives considered**: A second bespoke REST API would duplicate the Jenkins structured API and its authorization model. A CLI endpoint that bypasses shared service methods could apply different token expiry or pool permissions.

## Decision 8: Measure executor utilization with bounded periodic samples

**Decision**: Sample pool total and busy executors every five minutes and retain only the latest 24 hours; report time-weighted utilization on the overview. Derive enrollment/refusal rates from activity records and record time-to-first-build when a pool agent first runs a build.

**Rationale**: Jenkins exposes current executor state and load statistics, but the checked repository patterns do not provide retained per-pool historical utilization. A fixed sample cadence gives bounded storage and enough resolution for the stated 24-hour summary without adding a metrics backend.

**Alternatives considered**: A single current snapshot cannot answer a 24-hour question. Storing every executor transition would produce an unbounded/high-volume event stream. An external telemetry system would add deployment scope.

## Decision 9: Make feature disablement a persisted, live setting

**Decision**: Add a default-enabled Boolean to `AgentPoolsConfiguration`; check it in all pool and enrollment routes, CLI service entry points, background workers, and navigation rendering. When disabled, enrollment fails with a stable `feature_disabled` error and no state changes occur.

**Rationale**: The spec requires the feature to be hidden/unavailable and configuration changes to take effect without restart. A persisted global setting can be changed through Jenkins configuration without restarting the controller.

**Alternatives considered**: A JVM startup property would require a restart and would not meet live configuration behavior. Hiding only the pages would leave APIs, CLI, and enrollment active.

## Decision 10: Retain deleted pools as inactive audit tombstones

**Decision**: Disable and revoke first, remove agents through Jenkins lifecycle APIs, write removal/deletion events, then mark the pool inactive and hide it from normal listings. Allow only administrators to review its retained, bounded activity.

**Rationale**: Pool deletion must revoke credentials and remove connected nodes while activity remains auditable. A tombstone prevents a deleted name or token association from being recreated accidentally from stale records.

**Alternatives considered**: Erasing the pool XML immediately would discard the event trail. Leaving it active but empty would make deletion ambiguous to normal users.

## Remaining unknowns

None. The specification leaves the exact feature-setting mechanism, history sampling cadence, and post-deletion audit behavior to implementation design; the decisions above resolve these points for Phase 1. The repository constitution is an unfilled template, so it contributes no additional constraints.
