# Phase 0 research

## Jenkins integration and scheduling

- **Decision** — Use the existing inbound launcher and WebSocket transport with a pool-aware connection credential resolver shared with TCP inbound authentication. Use ordinary persistent nodes with an exclusive mode and enforce pool scheduling at final task admission.
- **Rationale** — `jenkins/agents/WebSocketAgents.java`, `jenkins/slaves/JnlpAgentReceiver.java` and `hudson/slaves/SlaveComputer.java` share inbound concepts. Existing name-derived secrets cannot distinguish recreated generations. `hudson/model/Node.java` combines explicit, self and dynamic labels and has a flyweight exception to exclusive mode. Enforce label authorization across every source and deny unlabelled placement. Include queue and Pipeline flyweight coverage.
- **Alternatives considered** — New transport would duplicate Remoting. Exclusive mode and label filtering on enrollment alone leave other label and scheduling paths outside the policy.

## Persistence and concurrent enrollment

- **Decision** — Use private Jenkins XML-backed pool state and a recoverable enrollment/removal journal, with an atomic write for pool membership, token uses and success activity. Serialize short state changes and coordinate node-name mutations with the existing node registry. Perform admission outside state and queue locks.
- **Rationale** — `jenkins/model/Nodes.java` persists separate node XML and its ordinary add operation can replace a name. A journal permits deterministic completion or rollback across the two stores. Checking again at commit handles deletion, quota, revocation and configuration races. Validate response inputs before writing and publish the enrolled node and its credentials only after durable commit.
- **Alternatives considered** — Independent saves leave inconsistent restart states. A database adds an operational dependency. Holding the registry lock during hook I/O blocks unrelated enrollments.

## Identity and delegated authority

- **Decision** — Use a provisioned, externally retained host key with proof of possession bound to the enrollment request and a bounded, single-use challenge. Pin its public key on first enrollment. Authorize moves with short-lived, one-use source approvals bound to node generation and destination and issued by a source operator. Set label allowlists and executor ceilings through administrator-only settings.
- **Rationale** — Hostname and pool token identify neither the returning machine nor source authorization. Explicit operator-approved label atoms, including reserved implicit names, and limits apply independently of the label source. Initialize the executor ceiling to the configured default unless an administrator specifies a higher limit.
- **Alternatives considered** — Returning bearer credentials require secure delivery and storage of a second secret. A destination token alone cannot prove source approval.

## Access, credential storage and outbound admission

- **Decision** — Use one pool authorization policy for Jelly forms, CLI, Stapler and native node mutations. Export explicit read projections. Use Jenkins `Secret` for the retrievable active default and hook secret and store credential digests for enrollment verification. Centralize outbound policy and diagnostics in a bounded admission client.
- **Rationale** — `hudson/security/ACL.java`, `hudson/security/SidACL.java`, `hudson/model/Api.java`, `hudson/cli/CLICommand.java` and `jenkins/security/apitoken/ApiTokenStore.java` give local precedents. Enforce controller policy at connection time for the effective route, including redirects and proxy handling. Apply one deadline across resolution, connection, redirects and response parsing. Fail closed when the connection path cannot enforce policy. Limit shared-secret forwarding to the explicitly approved HTTPS destination. Treat denial separately from unavailability. Use bounded and sanitized diagnostics shared by live and test checks.
- **Alternatives considered** — Annotating persistent beans risks deeper export leaks. General CSRF exemption and unrestricted HTTP client redirects broaden the surface. Fixed allow-on-failure ignores administrator policy.

## Housekeeping and measurement

- **Decision** — Use Jenkins node/computer/executor callbacks plus timer-driven work for rotation and retirement. Persist bounded activity and a rolling executor-time aggregate. Export aggregate telemetry via core monitoring facilities with no new plugin requirement.
- **Rationale** — `ComputerListener`, `ExecutorListener` and `AsyncPeriodicWork` are local lifecycle precedents. Interval accounting clips to the last 24 hours and excludes controller downtime from available capacity. Record first build latency once per completed enrollment generation.
- **Alternatives considered** — Request-driven rotation and cleanup miss inactive pools. Point-in-time executor counts cannot measure historical utilization.
