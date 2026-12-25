# Phase 0 decisions

## Routing and permissions

**Decision** — Use a dedicated management lookup for the literal agent-pools segment on `hudson.model.ManageJenkinsAction` before its Stapler fallback. Register a Read-visible ManagementLink for navigation. Reserve the bare root for a minimal InvisibleAction implementing UnprotectedRootAction, following `jenkins.agents.WebSocketAgents`. Match only the exact enrollment POST in a Jakarta CrumbExclusion, following `hudson.cli.CliCrumbExclusion`.

**Rationale** — Jenkins.getDynamic resolves root actions before management links. The anonymous surface must never traverse a pool configuration object. Verify dispatch under a context path and preserve fallback for other links.

**Alternatives considered** — A shared anonymous management tree increases exposure. A global crumb exception would also affect browser operations.

## Identity and trust

**Decision** — Persist a separate random return proof on the machine. Require a one-use, machine-specific replacement grant from a source maintainer if it is lost. Require source authorization for transfers even with proof. Reserve retired names against automatic reuse.

**Rationale** — SlaveComputer.getJnlpMac and JnlpAgentReceiver derive the inbound secret from the name. A source operator must retire the old host and secure or destroy its credentials before approving reuse or promotion. Re-enrollment cannot invalidate a copied inbound secret under unchanged Remoting rules. Use a fresh name when retirement cannot be assured.

**Alternatives considered** — Hostname and reported facts are assertions. Sharing a pool token cannot establish individual identity. Changing inbound authentication would expand scope.

## Persistence and concurrency

**Decision** — Combine Jenkins node XML with a versioned append-only transaction journal and compact snapshots. Serialize short writes per pool and name. Batch durable flushes across independent admissions. Use Nodes.addNodeIfAbsent and updateNode.

**Rationale** — Nodes.addNode may replace a node. Node saves alone cannot atomically update counters and audit. Rewriting 5,000 events for each enrollment would burden the latency target.

**Alternatives considered** — A database adds deployment requirements. A global synchronized enrollment method blocks unrelated requests during inventory calls.

## Inventory and observability

**Decision** — Build requests with hudson.ProxyConfiguration.newHttpRequestBuilder and newHttpClientBuilder, redirects disabled in the client. Use explicit redirect checks, bounded asynchronous reads and a single monotonic deadline. Use Jenkins listeners and periodic work for measurements.

**Rationale** — ProxyConfiguration.newHttpClient automatically follows normal redirects. The controller must check each target before connecting and prevent credential forwarding. Local measurements work on an empty core installation.

**Alternatives considered** — External metrics plugins and custom Remoting support add dependencies. Activity alone loses measurements when its bounded history rolls over.

## Repository conventions

**Decision** — Follow CONTRIBUTING.md for Maven and JDK 21, use Jelly with localized resources and JUnit Jupiter as in test/src/test/java/hudson/cli/CreateNodeCommandTest.java.

**Rationale** — Existing harness support covers real Stapler routing, agents and CLI identities.

**Alternatives considered** — A standalone enrollment service or separate frontend would duplicate authorization and deployment. All planning choices are resolved.
