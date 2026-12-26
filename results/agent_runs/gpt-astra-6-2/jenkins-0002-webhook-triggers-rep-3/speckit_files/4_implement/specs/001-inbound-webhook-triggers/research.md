# Research decisions

## Controller integration

**Decision.** Provide a TransientActionFactory for Job and store a data-bound, symbol-named JobProperty. Place administrative defaults in GlobalConfiguration. Use CLICommand extensions in core and shared management operations for all writers.

**Rationale.** The job action must exist before the first hook and for Pipeline jobs. AbstractItem.updateByXml unmarshals into a live item and UpdateJobCommand delegates there. Stage the hook diff before mutation. Cover job creation/copy and direct property replacement by provisioning plugins as well. Use ExtendedReadRedaction for XML and reader-specific projections for API depth traversal.

**Alternatives considered.** An AbstractProject trigger omits other Job implementations. Validation only in Jelly form submission misses XML and provisioning. Use the existing ParameterizedJob.getAuthToken and BuildAuthorizationToken/config.jelly migration surfaces.

## Request and notification transport

**Decision.** Follow the UnprotectedRootAction and narrow CrumbExclusion pattern in ReportingAction. Match only a canonical UUID POST beneath the receiver path and read the bounded stream before accessing form parameters. Use JCA HmacSHA256 and MessageDigest.isEqual. Use declarative parsed paths and globs.

**Rationale.** Servlet form decoding changes the representation a provider signs. The raw query has a separate authority boundary. Authenticate the bytes first, then decode once and apply approved mappings.

**Alternatives considered.** A general-purpose expression engine adds dependencies and unnecessary evaluation capabilities. A blanket crumb exemption would affect management routes.

**Decision.** Use ProxyConfiguration.newHttpClientBuilder and newHttpRequestBuilder, with automatic redirects disabled. Apply explicit approval at every hop, a bounded response subscriber and a whole-attempt deadline.

**Rationale.** The controller proxy may be needed for reachability. Each destination must be entitled to all disclosed job results. Keep administrator-controlled trusted origins separate from per-hook owner approvals of paths and jobs, and bind direct connections to vetted address policy or use an administrator-controlled egress proxy enforcing that policy.

**Alternatives considered.** Automatic redirects skip the per-hop authorization point. A blocking worker per build or retry sleep would prevent unrelated receipts from making progress.

### Acceptance and recovery

**Decision.** Use a controller-local append-only journal with a single group-commit writer. In one ordered operation reserve the controller backlog slot, classify the hook-scoped provider ID and persist the attempt, sanitized evidence, private replay inputs and any work intent. Release 202 only after durable flush. Rebuild indexes and pending work from committed frames before enabling receipt. Pin in-flight records during compaction. Distinct duplicate attempts point to the original reservation. Release backlog slots at dispatch completion so builds waiting for executors do not tie up receipt workers.

**Rationale.** Queue persistence and job configuration have independent lifetimes. The journal permits batched disk flushes and concurrent receipt while preserving the 10,000-entry bound and deterministic classification.

**Alternatives considered.** A volatile retry cache loses reservations on restart. A separate atomic XML snapshot per receipt rewrites history on the latency-critical path.

### Build scheduling and identity

**Decision.** Resolve the owner by stored ID without creating a user, require a valid current realm identity, and check the job's ordinary Build Now permission in that identity. Check the primary before dispatching any secondary. Replay checks both principal scopes. Build a distinct validated ParametersAction per target including ordinary defaults. ParameterizedJobMixIn.scheduleBuild2 accepts Freestyle and Pipeline-style ParameterizedJob jobs. Record refusal for unsupported or unbuildable jobs. Supply a localized Cause and durable target token (hook UUID, attempt UUID, canonical target) as a Queue.QueueAction that forces distinct deliveries and ordinary builds apart. Bind trusted webhook queue items to their owner in Queue.Item.authenticate2 before configurable authenticators can override it; fail closed on an unavailable owner. Preserve ordinary queue identity resolution on all other items.

**Rationale.** core/src/main/java/jenkins/model/ParameterizedJobMixIn.java adds defaults only when no ParametersAction exists. core/src/main/java/hudson/model/Queue.java can fold requests for the same job; its authentication chain takes the first non-null provider result. Scheduling inside an ACL context alone does not determine executor identity.

**Alternatives considered.** Configuring a queue authenticator in Manage Jenkins would make mandatory behavior optional. Scheduling repeatedly and relying on equal parameter sets would fold unrelated deliveries.

### Dispatch recovery and completion

**Decision.** Commit each target intent before scheduling. Persist the same token in the queue action and run cause. Use queue and run listeners to capture queue ID, cancellation, run number, start, completion and deletion. Reconcile after queue and run loading, before releasing recovered dispatch work. Serialize each intent's reconciliation and execution; attach to a matching queue item or run. Require a durable start record linking token to allocated run before build steps may execute; when that record exists never start the target again, including after run deletion. Recover intents lacking any start proof or surviving queue item through the same token-aware scheduler. Keep history writes and callback work outside queue-lock callbacks and arrange the durable start barrier in the executable lifecycle outside the queue lock. Track cancellation separately; enqueue the logical callback exactly once on fan-out closure plus all started runs terminal. Instrument journal commit, backlog, start lag, outcomes and callback terminal state.

**Rationale.** Queue.save serializes under the global queue lock and logs write failures; it cannot commit an atomic transaction with webhook state. A durable pre-execution boundary distinguishes a lost queue insertion from a run which already executed.

**Alternatives considered.** Recording only the returned queue ID leaves a crash interval after enqueue. Treating queue disappearance as permission to retry duplicates work after completion or deletion. Validate restart injection at each boundary on both Freestyle and Pipeline before accepting the design.
