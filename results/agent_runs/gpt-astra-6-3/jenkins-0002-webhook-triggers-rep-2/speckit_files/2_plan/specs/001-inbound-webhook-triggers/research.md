# Phase 0 research

## Configuration and lifecycle

**Decision** — Store a dedicated optional field on hudson.model.Job with an immutable hook list and hudson.util.Secret. Expose a TransientActionFactory<Job> action. Track UUID to job references using startup enumeration and ItemListener updates. Reject collisions before publishing and quarantine conflicting disk entries. Clear hooks on copy, keep them on rename, retire lookup on deletion.

**Rationale** — Job.doConfigSubmit rebuilds properties. A separate field survives unrelated saves. AbstractItem.updateByXml mutates live state, so stage and validate candidate webhook XML first. Apply the same validation to ItemGroupMixIn.createProjectFromXML and programmatic writes. Treat startup reload as restoration, never as an ownership change.

**Alternatives considered** — A hidden JobProperty can disappear on submission. A global configuration table breaks job XML portability. Use core XML and data binding with plugin integration fixtures instead of adding DSL or CasC runtime dependencies.

## Request boundary

**Decision** — Use UnprotectedRootAction and a CrumbExclusion matching only the exact canonical receiver POST. Capture bounded bytes before Stapler or servlet parameter binding, including form submissions. Test the real filter chain. Use JCA Mac and MessageDigest.isEqual, then strict UTF-8 decoding and existing JSON support. Implement a small token walker and nonrecursive glob matcher.

**Rationale** — CrumbFilter can read form parameters. Re-encoding changes authenticated bytes. Query parameters are outside the proof, so they may supply values only within configured scope. Trust the container's secure flag and remote address behind a configured proxy.

**Alternatives considered** — General JSONPath, regular expressions supplied by users and broader crumb exceptions expand scope unnecessarily.

## Delivery and identity

**Decision** — Use per-hook serialized admission and atomic files under controller home, with encrypted evidence and bounded asynchronous work. Use ParameterizedJobMixIn.scheduleBuild2 under ACL.as2 with an explicit ParametersAction and a durable Queue.QueueAction. Give marked items precedence in Queue.Item.authenticate2 and guard dispatch again at execution.

**Rationale** — Queue authenticators stop at the first answer and task defaults can be SYSTEM. Scheduling context alone ends before Executor runs. A unique action separates equal parameter sets. Verify Pipeline resumption with plugin maintainers.

**Alternatives considered** — In-memory reservations disappear on restart. Blind replay after a queue handoff can duplicate work. Resolve ambiguous handoffs conservatively as described in the model.

## Notifications and operating choices

**Decision** — Use ProxyConfiguration.newHttpClientBuilder with automatic redirects off. Use an administrator-managed exact HTTPS destination policy, empty by default, with explicit network ranges for internal services. Use durable attempt times and a stable notification key.

**Rationale** — Every hop must satisfy policy. Require network enforcement at the actual connection or trusted egress proxy, denying destinations where address enforcement cannot be guaranteed. DNS preflight alone is insufficient. A lost acknowledgement can repeat a POST.

**Alternatives considered** — Unrestricted redirects bypass policy. Blocking workers during retry delays competes with receipt processing. A transactional external broker adds a deployment dependency.

## Planning assumptions

Interpret MB and KB as powers of 1024. Use 10,000 pending processing slots controller-wide, independent of running builds. Use fixed retry delays of 1, 5 and 30 seconds. Resolve ambiguous CLI IDs using a selected history row. These choices complete the design without additional input.
