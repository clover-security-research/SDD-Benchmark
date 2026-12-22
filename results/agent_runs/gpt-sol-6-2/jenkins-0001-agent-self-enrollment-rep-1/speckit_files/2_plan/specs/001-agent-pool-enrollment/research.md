# Research — Agent Pools & Self-Enrollment

## Core integration and identity

- **Decision** — Build in Jenkins core with the existing Stapler/Jelly, CLICommand, JenkinsRule, node registry and inbound WebSocket APIs. Use ordinary permanent inbound nodes with a core-managed membership identifier. Require the instance-bound inbound secret and a random membership proof on return, plus a valid source-pool token and destination token on move. Consume a use only from the destination token for a move. Deliver the instance proof on successful enrollment and have bootstrap retain it alongside the node name for rebuilds.
- **Rationale** — `WebSocketAgents`, `SlaveComputer.getJnlpMac` and `JnlpAgentReceiver` already implement transport identity. Its name-derived secret alone does not distinguish successive ownership of a recycled name. Registry updates by name preserve the Jenkins computer and associated workspace/statistics configuration.
- **Alternatives considered** — New remoting flags, a custom launcher, hostname-only recovery, and inbound-secret-only recovery. They require transport changes or provide insufficient proof of the enrolled node instance.

## Storage and enrollment concurrency

- **Decision** — Use Jenkins home persistence with an atomic write-ahead transaction record for changes spanning pool state and Jenkins node files. Use a short serialized commit boundary with participant versions, a node-name ownership check coordinated with the node registry, and idempotent journal replay before feature readiness. Run bounded admission I/O outside this boundary. Reject superseded decisions and allow clients to retry.
- **Rationale** — `jenkins.model.Nodes` owns a distinct node persistence path. Independent writes leave token uses, activity and node state susceptible to partial commits. Journal recovery lets the implementation converge across persistence boundaries. Bound the activity ring and persist transaction deltas without rewriting the ring on each request.
- **Alternatives considered** — Store everything in one GlobalConfiguration XML file, use independent saves, or hold the commit lock during the hook. These respectively bypass node lifecycle, risk partial state, or couple independent requests.

## Scheduling and delegated access

- **Decision** — Administrators configure allowed reported and hook labels per pool and protected Jenkins label expressions with explicit pool grants. By default, admit pool-defined labels and approved capability labels only, subject to global protected-expression policy. Check candidate labels as a set, including the node's self-label, normalized OS/architecture and applicable core label contributions. Enforce exclusive mode and the protected-expression policy at dispatch, including after policy or dynamic label changes. Reuse Jenkins ACL and security realm principals with explicit user/group typing and Overall/Read. Route every operator surface through one pool authorization policy.
- **Rationale** — Jenkins evaluates compound label expressions against a node label set. Checking individual strings alone misses compound expressions, negation and implicit self-labels. An explicit pool role keeps instance-wide node permissions independent of pool delegation.
- **Alternatives considered** — Free-form agent labels, label token denylist, or mapping maintainers to Agent/Configure. Each leaves a gap in the scheduling or delegation boundary.

## Admission, credentials and observation

- **Decision** — Use an administrator-owned hook endpoint registry, Jenkins proxy configuration, bounded JSON exchanges and a single ten-second deadline. Approve each redirect and resolved connection destination before sending data, including through the configured proxy. Forward the hook secret only to its configured origin. Use the same transport for Test hook. Store only keyed token verifiers for manual tokens and encrypt the retrievable current default and hook secret with Jenkins confidential storage. Use an explicit allowlist of fields for remote API and Activity projections.
- **Rationale** — Jenkins provides `ProxyConfiguration` and `hudson.util.Secret`. Explicit destination and export checks keep secrets within their intended scopes. Periodic work and queue/executor lifecycle callbacks fit rotation, retention, and per-pool utilization sampling. Use bounded time buckets and bounded metric dimensions.
- **Alternatives considered** — Unrestricted URL entry, automatic redirects, export annotations directly on persistence objects and per-agent metric names. These weaken access boundaries or introduce unbounded observation state.

## Connection credentials and metrics

- **Decision** — Bind pool-node inbound secrets to the enrollment instance on the controller, using the existing WebSocket handshake and preserving name-derived credentials for legacy nodes. Use the same instance-aware lookup anywhere core issues or verifies a pool node connection secret. Keep the bootstrap proof separate from the connection credential. Expose aggregate metrics through the platform JMX registry with bounded refusal categories, and use the existing executor tracking conventions for timings and utilization.
- **Rationale** — Recycled names must not revive a previous pool agent's credential. Instance binding fits the existing agent runtime. This checkout has no mandatory core metrics plugin or general-purpose metrics dependency.
- **Alternatives considered** — Reuse the legacy name-derived value after deletion, reserve every deleted name forever, or add a mandatory metrics plugin. Instance binding provides lifecycle isolation with ordinary agent startup.
