# Phase 0 research

The following decisions resolve the open design choices in [the specification](spec.md).

## Job lifecycle and authority

**Decision** — Use a TransientActionFactory for Job and a controller-owned registry under JENKINS_HOME, keyed by source full name with item lifecycle handling. Move entries on rename, retire on deletion and never clone on copy. Persist Secret values via XmlFile. Keep the registry authoritative across XML and plugin updates and reject webhook identity fields on import. Treat delete and recreate as a new job.

**Rationale** — Job configuration can be replaced wholesale. A separate registry keeps delegated authority outside that input and supports jobs without a Trigger descriptor.

**Alternatives considered** — A JobProperty alone risks removal on replacement and duplication on copy. A Trigger restricted to AbstractProject misses other jobs.

## Delegation

**Decision** — Bind a persisted queue action to one authorized dispatch. Verify it against controller state. Enforce its owner before normal authenticator fallback and revalidate on execution. Use the same policy for child work and resumed runs.

**Rationale** — hudson/model/Queue.java selects the first authenticator and can use task defaults. hudson/model/Executor.java creates executables before running under authentication. Submission impersonation alone cannot guarantee execution identity.

**Alternatives considered** — A high ordinal QueueItemAuthenticator cannot guarantee precedence or prevent fallback. An ordinary Cause provides attribution alone. Plugin-managed continuations require compatibility tests and coordinated changes where core cannot enforce delegation. Fail closed for unsupported execution paths.

## Ingress and parsing

**Decision** — Use UnprotectedRootAction and an exact-path CrumbExclusion, JCA Mac and MessageDigest.isEqual. Enforce 5,242,880 raw bytes including form encoding. Read the query separately. Validate strict UTF-8 JSON syntax with bounded nesting and ordered tokens before materializing values. Implement the four path operations directly.

**Rationale** — Servlet parameter binding can consume form bytes before verification. core/pom.xml already includes JSON-lib and excludes Jayway JSONPath, Jackson and Gson. Use JSON-lib for output, retaining original input separately for replay and display.

**Alternatives considered** — Re-serialization changes signed bytes. Permissive parsing alone cannot guarantee strict JSON. General expression evaluation exceeds the required grammar.

## Durable work

**Decision** — Use a single controller journal writer with grouped force operations, versioned length-delimited checksummed records and encrypted input blobs. Rebuild indexes from checkpoints and journal tail. Commit admission before acknowledgement.

**Rationale** — A single ordering point makes capacity and first authenticated ID decisions atomic. Grouping tolerates storage latency at 50 requests/s.

**Alternatives considered** — An in-memory executor loses acknowledgements on restart. Rewriting entire histories amplifies disk traffic. Jenkins queue persistence and journal commits are independent, so recovery must reconcile dispatch markers before retrying.

## Results and privacy

**Decision** — Use hudson/ProxyConfiguration.newHttpClientBuilder with automatic redirects disabled. Approve exact HTTPS origins and constrained paths under administrative control. Treat approved hosts and proxy DNS as trusted administrative infrastructure. Require explicit internal approvals and enforce network restrictions at egress.

**Rationale** — newHttpClient follows redirects automatically. Host checks alone cannot pin DNS through a proxy. Recheck every destination and fail closed when policy cannot be enforced.

**Alternatives considered** — Blocking all internal portals contradicts FR-13. Blindly following redirects bypasses approval. Use a shared safe projection for Jelly, CLI and Api instead of exporting persistence objects.
