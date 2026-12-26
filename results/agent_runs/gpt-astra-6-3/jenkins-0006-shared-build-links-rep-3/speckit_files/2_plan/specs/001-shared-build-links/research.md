# Phase 0 research — Shared Build Links

All choices below are design decisions for this checkout. Release dates are specification assumptions.

## Authorization and routing

**Decision** Register Run.SHARE in Run.PERMISSIONS with RUN scope and administrator implication. Check signed-in status, Item.READ and either explicit SHARE or the security setting allowing read to suffice against each target ACL. Use a dedicated UnprotectedRootAction with a closed route parser and a narrow /share/ exception in ResourceDomainFilter. Generate links from ResourceDomainConfiguration or the configured Jenkins URL, including context path. Fail creation without a usable base.

**Rationale** Permission.impliedBy is final. Jenkins#getUnprotectedRootActions allows access without Overall/Read. The resource domain has its own path filter and cannot rely on controller sessions.

**Alternatives considered** Changing global ACL semantics affects plugins. ResourceDomainRootAction delegates requests as a user and cannot express these projections.

## Evidence and automation

**Decision** Use Run.getLogText and AnnotatedLargeText text and HTML writers after normal build-time masking. Allowlist safe formatting and internal share links, removing active annotations and ordinary Jenkins navigation. Isolate optional JUnit and Mailer lookups behind small adapters using PluginManager.uberClassLoader as in AbstractBuild and HudsonPrivateSecurityRealm. Use authenticated REST from Pipeline.

**Rationale** Core cannot depend on downstream plugins. Existing log writers handle console notes. Masking cannot recover secrets already written unmasked, so warn at selection.

**Alternatives considered** Exporting Run or rendering plugin views leaks unrelated properties. A native Workflow step introduces a plugin dependency. Missing or incompatible adapters disable the corresponding choice.

## Durability and connections

**Decision** Use controller-local atomic XML records and persisted UUIDs on runs. Index Cause.UpstreamCause at run creation and completion, reconcile historical records on initial installation and restart, update locations via ItemListener. Bind edges to actual run identities at observation, using embedded causes for recursive provenance. Reject ambiguous historical matches, including replacements newer than the dependent run.

**Rationale** Names and numbers can be reused. Build history scans on every poll scale poorly. Resolve current permissions for first inclusion using a verified current realm identity, never a recreated local User record.

**Alternatives considered** Persisting only externalizable IDs loses identity on moves. Freezing the graph misses new deployments. A new database adds operational dependencies.

## Transfers and scheduling

**Decision** Stream through the controller from ArtifactManager.root() and VirtualFile. Track successful byte intervals per transfer. Define completion at successful server write and flush of full coverage, since HTTP cannot prove receipt. Use Queue.schedule2 for supported buildable jobs with fresh CauseAction and ParametersAction, a unique queue action preventing coalescing, and ordinary queue authentication. Require Job/Build for delegating Re-run at creation. The holder invokes a bounded delegated action without impersonating the creator.

**Rationale** External redirects bypass counting. Creator departure must leave the grant intact. Queue vetoes and task authentication still apply.

**Alternatives considered** Counting requests charges retries. Invoking general build endpoints accepts unrelated parameters. Reject unsupported scheduling types instead of silently dropping parameters.

## Delivery and metrics

**Decision** Use ProxyConfiguration.newHttpClientBuilder with automatic redirects disabled, explicit service URL validation, and durable deadlines driven by AsyncPeriodicWork. Use UsageStatistics for opt-in aggregate reporting.

**Rationale** RunListener can wake waiting deliveries but cannot itself guarantee restart recovery. Existing reporting observes controller opt-out.

**Alternatives considered** Sleeping executor threads lose retry state. Logging webhook response bodies exposes destinations. Delivery is at least once if the controller crashes after remote acceptance and before local acknowledgement.
