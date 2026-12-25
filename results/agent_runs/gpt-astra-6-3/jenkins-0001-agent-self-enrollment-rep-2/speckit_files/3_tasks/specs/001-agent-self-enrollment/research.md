# Phase 0 decisions

All design questions are resolved for planning. Paths below refer to core/src/main/java unless otherwise indicated.

| Decision | Rationale | Alternatives considered |
|---|---|---|
| Java 21 baseline, Jenkins core extensions, localized Jelly and Maven harness tests | CONTRIBUTING.md supports JDK 21 and 25. jenkins/agents/CloudsLink.java and hudson/cli/GetNodeCommand.java show discovery and localization. | A plugin would add an installation dependency. Native Remoting enrollment would exclude existing images. |
| Separate protected RootAction and bearer-only UnprotectedRootAction | hudson/cli/CliCrumbExclusion.java illustrates narrow routing. Only the exact enrollment POST needs exemption. | A shared unprotected subtree would complicate authorization of every management action. |
| Persist indexed pool records, segmented activity and a short-lived transaction journal | jenkins/model/Nodes.java changes live state during replacement. Node XML and counters require coordinated recovery. | A single global XML rewrite serializes independent pools and rewrites up to 5,000 events per pool. |
| Use addNodeIfAbsent and conditional replaceNode with inbound DumbSlave | Ordinary Computers retain Jenkins scheduling and node history by name. SlaveComputer.getJnlpMac supplies existing connection details. | Blind addNode can overwrite another owner. A custom launcher duplicates Remoting. |
| Require exact original identity on normalized returns, plus offline pool authority or online continuity proof. Require a single-use source grant for moves | Fresh disks may lack local state. Bind grants to membership generation and destination ID so recreation invalidates them. | Name-only transfer would bypass source ownership. Requiring disk state on every boot would prevent rebuilds. |
| Use ProxyConfiguration.newHttpClientBuilder with manual redirects and administrator-managed exact destinations | A shared deadline and per-hop policy must cover response reads and redirects. | Automatic redirects cannot enforce the destination and header rules. |
| Store ordinary token digests and encrypt only recoverable values with hudson.util.Secret | Repeated Bootstrap copy requires recovery of the current default. After rotation its digest suffices. | Recoverable ordinary tokens conflict with one-time disclosure. |
| Sample executor counts each minute and persist rolling buckets | Bounded storage supports restart and a weighted 24-hour ratio. Sampling approximates short bursts. | Averaging utilization percentages would overweight periods with fewer executors. |

Use the specification's seven-day maximum, one-use issuance default, non-evicting ceiling changes and issuer attribution. Choose a startup system property for enablement and administrator-only global configuration for reservations and inventory destinations. Keep direct Computer permissions unchanged. Jenkins inbound secrets are name-based and can remain valid across returns. Enrollment revocation cannot invalidate an existing inbound credential. Document this trust boundary for operators before transfer or name reuse.
