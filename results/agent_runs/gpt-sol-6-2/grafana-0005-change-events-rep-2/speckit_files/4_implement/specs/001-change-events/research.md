# Research — Change Events

## Durable acceptance and retries

**Decision** — Use Grafana SQL migrations and sqlstore for source state, a per-source quota, an ingest journal and leased background work. Normalize supported payloads and durably commit acceptance before returning a tracking ID. Fan out via per-organization work records with independent checkpoints for annotation and silence. Run enrichment separately. Use bounded batches, lease expiry, fencing tokens, backoff and indexes on ready work. Use database time for leases and lifecycle cutoffs.

**Rationale** — Grafana supports SQLite, PostgreSQL and MySQL. Durable work survives restart and gives all replicas shared deduplication and disable state. A reversible delete and an immediate disable need distinct persisted controls. Reuse existing SQL migrations and backend service lifecycle wiring.

**Alternatives considered** — In-memory queue loses acknowledged work on process exit. An external broker adds deployment dependencies and still requires consistent source state and idempotent projections.

## Delivery identity and source lifecycle

**Decision** — Prefer stable provider delivery IDs when available, otherwise derive a fingerprint from verified format and the original body. Generic and Argo may carry a stable sender-supplied event ID in the authenticated body. Exact retries return the original tracking ID. Distinct rollout progress must have distinct delivery identity. Freeze effective labels, configuration and destinations at acceptance. Recheck source disable state and acceptance generation for each pending effect. A write barrier serializes disable with in-flight effects. Re-enabling starts a new generation and never revives invalidated work. A recovered source keeps its generation and credentials. Reserve names and count recoverable sources toward quota until purge.

**Rationale** — Durable identity and a lifecycle fence cover concurrent retries, configuration edits, deletion and replica races. The correlation key can be shared by distinct progress deliveries.

**Alternatives considered** — Deduplicating on deployment ID collapses progress. A timestamp-only identity changes on Generic retries. Recomputing labels or destinations during retry creates inconsistent copies.

## Annotation projection and authorization

**Decision** — Use org-wide annotations for reader visibility and retention, with a server-owned change marker and a destination-scoped event reference. Commit annotation creation and its projection checkpoint atomically on the SQL path. On any active annotation backend without a shared transaction, use its native stable resource identity and reconcile before marking the projection complete. Query per organization using the same annotation read evaluation as Grafana's annotations APIs. Keep raw JSON in the origin journal and authorize restricted access through both destination visibility and source write permission in the owning org. Public detail and timeline are rooted in the extant annotation projection. Escape provider text and validate links before rendering or embedding.

**Rationale** — Existing read permissions and retention govern history. The source metadata snapshot keeps annotations intelligible after rename or source purge. Ordinary manual annotations can have the `change` tag, so a server-owned reference is needed for structured change detail.

**Alternatives considered** — Publishing original payloads in annotation data exposes sensitive information. A standalone timeline store with its own read permissions and retention would diverge from existing Grafana behavior.

## Source configuration and credentials

**Decision** — Add an organization-scoped management API and fixed reader/writer roles. Route UI, API, file provisioning and Terraform through shared validation, lifecycle and access checks. Use Grafana secrets encryption for signing and enrichment credentials. Persist a digest for verification of the independent Argo URL token and an encrypted copy for its authorized setup flow. Rotate and revoke the Argo token separately. Use organization membership and target authorization at configuration time and persist target org IDs. Approve fan-out via target source write authority for interactive users, with the existing server-admin provisioning exception.

**Rationale** — Source ownership and destination visibility are independent. The authorizer and encrypted storage already exist in Grafana. The same management contract can support retries and drift detection by declarative clients.

**Alternatives considered** — Storing a user token ties fan-out to staff membership. Storing credentials in Terraform outputs or Grafana annotation data expands exposure. Implementing the official Terraform provider resource requires a separate provider release, so the server design supplies its CRUD and import contract while the Grafana checkout validates Terraform-driven HTTP management.

## Enrichment destinations

**Decision** — Use provider adapters with server-approved HTTPS origins and port pairs, scoped credential references, redirect revalidation, DNS and connection address validation, and safe public-host defaults. Explicit admin approval is required for any intended internal self-managed address space. Verify repository and credential scope at each request and redirect. Cache by provider, canonical repository, immutable commit and effective authorization scope. Apply the 10-second request deadline, 20-reference cap, 24-hour result TTL and sanitized 2 KB error limit.

**Rationale** — Repository URLs and commit references arrive from external deliveries. Origin and connection checks prevent credentials from following arbitrary URLs or redirects. Authorization-scoped caching keeps private metadata from crossing scopes.

**Alternatives considered** — A generic outbound URL client would trust unverified delivery data. A cache keyed only by SHA would mix repository and credential contexts.

## Deployment silence ordering

**Decision** — Use the in-process organization-scoped Grafana Alertmanager. Serialize work for the same destination, source and deployment. Persist the desired deadline and receipt sequence before calling Alertmanager, use a deterministic generation-specific correlation marker and reconcile the existing silence ID on ambiguous success. Persist terminal sequence, including a terminal event with no open window, so a retry of an older start cannot reopen it. A later distinct start can open a new generation. Expire windows using the Alertmanager end time and reconcile stored open state.

**Rationale** — The annotation and Alertmanager updates span persistence boundaries. Retryable desired state and reconciliation handle worker interruption. Use exact merged-label matchers with a nonempty service and omit reserved `change_*` labels. Set new end times from the start's receipt time to avoid extending quieting through worker delay.

**Alternatives considered** — In-memory timers cannot handle restart or HA. Creating a new silence on every deployment status can leave orphaned windows after a terminal event.

## Viewer surfaces and rollout

**Decision** — Reuse Annotation and time range conventions, dashboard Scene state, Explore and the unified alerting rule view. Use shared React drawer/detail components and RTK Query, with local, context-appropriate filters. Roll out backend routes, provisioning and workers behind `changeEvents` first, then the UI and documentation. Keep the default off in preview and change it in the GA release. Use bounded Prometheus dimensions, structured delivery logs, the existing enterprise audit seam and product interaction reporting.

**Rationale** — This follows the repository's frontend and backend split and lets the preview flag cover both entry points and background effects. Usage targets require post-release baselines, while the runnable validation guide covers feature behavior and preview performance.

**Alternatives considered** — A new dashboard runtime or parallel annotation viewer would duplicate filter, permissions and time range behavior.
