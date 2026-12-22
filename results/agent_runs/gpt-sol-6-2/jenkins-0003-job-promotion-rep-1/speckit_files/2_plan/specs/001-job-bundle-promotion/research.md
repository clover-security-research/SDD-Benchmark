# Research

## Jenkins integration

**Decision** — Add the feature to core using Java, Stapler, Jelly, Jenkins permissions, CLICommand extensions and the repository's Maven test harness. Represent folders through mutable item groups and optional, permission-aware integrations for plugin capabilities such as credential lookup.

**Rationale** — The checkout's ItemGroupMixIn and AbstractItem already define item creation and configuration loading. The folder and credentials plugins are available as test dependencies in test/pom.xml and must remain optional at runtime.

**Alternatives considered** — A standalone promotion service would duplicate Jenkins authorization and persistence. A required folder or credentials dependency would introduce a core-to-plugin dependency.

## Portable content and dependency diagnostics

**Decision** — Use a versioned ZIP with a manifest and numbered per-item configuration entries. Stream through bounded temporary files, validate structure and sizes before loading configurations, and protect supported embedded secrets with authenticated encryption. Compare effective content using target-private keyed digests over canonical configuration and secret values. Keep credential references as IDs and use descriptor-aware diagnostics for plugin versions, IDs and label expressions.

**Rationale** — Numbered entries decouple storage from item paths. Target-local ciphertext can vary across exports and controllers, so comparison must be independent of ciphertext and export timestamps. Plugin configurations require explicit discovery of supported fields.

**Alternatives considered** — Generic XML string matching cannot reliably identify secrets or credential references. Extracting ZIP entries directly into Jenkins item directories couples archive input to live paths.

## Controller trust and release approval

**Decision** — Use verified controller identities and explicit, scoped source grants. Authenticate linked calls with freshness and replay checks before returning data. Use one shared preview/apply service for uploads, linked pulls, handoffs and automation. A handoff stages content for a fixed target folder and redirects to an opaque reference that requires a target session and local authorization. Bind approval to the reviewed generation and record the nearest protected ancestor.

**Rationale** — Target authorization and source disclosure are independent decisions. A linked re-pull can change the proposal after review, so approval must cover the exact effective item set and configuration. Uploads can bind to immutable staged bytes.

**Alternatives considered** — Personal source tokens for linked browsing would conflict with controller-scoped authorization. Applying from the handoff URL would bypass deliberate target-side review.

## Consistent item updates

**Decision** — Reuse Jenkins item loading and creation mechanics behind a bundle transaction with a destination mutation fence, durable preimages, deferred notifications and recovery. Verify target baselines and permission decisions again at apply. Preserve live item identity on updates.

**Rationale** — Individual Jenkins XML update and create operations publish their own side effects and do not provide a multi-item transaction. Rollback needs both disk and live-model restoration, and must track creations even if loading fails partway through.

**Alternatives considered** — Calling existing XML endpoints sequentially exposes partial success. Delete and recreate breaks target item identity and may lose build state.

## Retention and telemetry

**Decision** — Persist immutable uploads for open protected requests separately from ordinary preview retention. Use Jenkins background maintenance for expiry and cleanup. Expose bounded metrics without item or user labels and emit successful audit events after commit.

**Rationale** — Default request expiry exceeds default staging retention. Counting successful committed creates and updates avoids overstating delivery when a later item fails.

**Alternatives considered** — A single retention deadline can invalidate open requests prematurely. Synchronous cleanup tied to user traffic leaves expired material on idle controllers.

Use ItemGroupMixIn.copy and ExtendedReadRedaction as the disclosure precedent, with explicit Item/Read on every included item and Item/Configure as the additional disclosure gate. Use a persisted promotion identity for provenance and linking so a minimal controller can export without an optional instance-identity provider. Publish its fingerprint in the promotion settings. Use Jenkins proxy and timeout conventions for HTTP, restrict redirects to verified discovery, and report sanitized status without remote bodies. Follow Stapler POST, CrumbFilter and the existing API-token authentication and crumb handling for user requests. Keep peer requests on dedicated controller-authenticated routes.
