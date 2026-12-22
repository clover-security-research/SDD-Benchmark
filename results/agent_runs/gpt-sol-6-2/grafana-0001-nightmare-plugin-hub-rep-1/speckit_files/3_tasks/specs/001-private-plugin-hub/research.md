# Research Decisions

## Account and product integration

**Decision** — Resolve account membership, stack tenancy, eligibility and account-level privileges through product-provided adapters. Use Grafana access-control actions for distinct submit, curate, install and administration permissions, including target stack checks. Default to unavailable if the product provider is absent.

**Rationale** — Instance organization identity alone cannot establish account-wide membership or cross-stack authority. This checkout supplies common Grafana seams. Validate production identity and stack routing in the eligible product build.

**Alternatives considered** — Creating a second tenancy directory or treating Grafana org IDs as account IDs would duplicate or misrepresent product ownership.

## Distribution and signatures

**Decision** — Use Marketplace read integration and the existing plugin staging and runtime primitives. Give Hub installs a dedicated verification policy with separate public and account trust roots. Bind approval to content digest and template revision. Apply source and integrity checks to archive and manifest-asset fetches, including redirects, and use only verified asset copies at runtime. Recheck current trust during activation and subsequent loads.

**Rationale** — Hub must enforce its reviewed releases and signed deployment origin even on instances with legacy loader configuration. An offline policy uses registered internal sources, offline public key import and a local public catalog snapshot if one is available.

**Alternatives considered** — Extending global unsigned-loading exceptions would weaken Hub guarantees. Maintaining a parallel public catalog would duplicate Marketplace ownership.

## Configuration and recovery

**Decision** — Use the existing envelope-encrypting secrets service for protected references and data-source service for secure configuration. Assign each managed data source a stable per-stack identity. Persist deployment checkpoints with idempotent retries and compensation across file activation and data-source writes.

**Rationale** — A database transaction cannot make plugin files and data-source updates atomic. Checkpoints let workers recover after interruption while preserving the previous eligible working deployment.

**Alternatives considered** — Direct SQL writes bypass service validation and secret handling. Blind retries may create duplicate data sources.

## Fan-out and version policy

**Decision** — Use SQL-backed operations with atomic account concurrency reservations, per-stack/plugin serialization and recoverable leases. Start preview at two active operations per account, with a configurable positive limit. Schedule updates from approval and periodic reconciliation. Use semantic version precedence within the installed major and respect pins. Apply opted-in policy to first installs. Routine updates apply to existing unpinned deployments.

**Rationale** — SQL-backed state survives restarts and coordinates multiple workers. The preview default is deliberately small and can be tuned against workload. Explicit major upgrades require a cleared conflicting pin.

**Alternatives considered** — In-memory queues lose pending work on restart. Per-process counters allow aggregate concurrency to exceed the account limit.

## Audit and product telemetry

**Decision** — Record account and stack actions through product audit integration with durable delivery for committed changes. Use standard product usage reporting for adoption and operational aggregates and suppress outbound Hub telemetry in offline mode.

**Rationale** — Audit needs actor and target context. Product metrics need cohort and rollout boundaries, with incomplete rollout rate tracked separately from completed rollout latency.

**Alternatives considered** — Unstructured logs alone cannot reliably answer either audit or adoption questions.

The implementation should reuse the Marketplace integration in `pkg/plugins/repo/service.go` and the catalog integration used by `public/app/features/plugins/admin/api.ts`. The installer in `pkg/plugins/manager/installer.go` has staging primitives. The Hub path must enforce exact archive identity and apply admission checks to each dependency before fetching or activating it. The signature manifest code in `pkg/plugins/manager/signature/manifest.go` can supply parsing and cryptographic primitives. The Hub policy must require an actual signature and a nonempty signed origin for private releases, and use the verified signer identity for account key lookup. Existing public key integrations live under `pkg/services/pluginsintegration/keyretriever/` and `pkg/services/pluginsintegration/keystore/`.
