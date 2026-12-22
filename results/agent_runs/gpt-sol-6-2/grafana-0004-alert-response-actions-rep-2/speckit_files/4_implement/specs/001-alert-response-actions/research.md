# Research | Alert Response Actions

## Scope and persistence

**Decision** — Add an in-process response-actions service under `pkg/services/ngalert`, backed by the existing Grafana SQL store. Persist episode state, run admission, approval decisions and attempt claims in transactions. Use portable unique constraints and conditional updates, and exercise SQLite, MySQL and PostgreSQL.

**Rationale** — The evaluator and notification paths are already hosted by ngalert. The shared database remains the coordination point across replicas and restarts.

**Alternatives considered** — Per-process queues lose work on restart. Alertmanager notification deduplication follows grouping and routing semantics. An external worker or lock service adds infrastructure.

## Episode and attempt ownership

**Decision** — Use a durable active episode per rule and canonical instance identity. Process evaluation observations in database order guarded by scheduled evaluation timestamps and rule generation. Atomically create the episode and its firing runs, or close the episode and create its resolve runs. Keep episode state and deduplication independent of history retention. Claim an attempt once before any I/O. An abandoned attempt whose send status is unknown becomes failed with an indeterminate outcome after its deadline. Automatic attempts with recorded retryable outcomes may retry within the original run.

**Rationale** — Replica-local state or timestamps can disagree across restart and failover. Database claims guarantee one logical run and one owner per attempt. External HTTP and the database cannot commit atomically.

**Alternatives considered** — A time bucket can merge distinct episodes. Automatic replay after an ambiguous crash can duplicate side effects. A receiver idempotency key can help cooperating endpoints, but cannot provide universal exactly-once delivery.

## Rule and action ownership

**Decision** — Store optional attachments on the Grafana-managed rule and carry them through legacy and App SDK rule representations and file provisioning. Keep library CRUD and provisioning organization scoped. Require a readable rule context for test runs, even when the author chooses synthetic alert data. Store an immutable action revision and inputs for each run, and recheck current org, rule and execution permissions before dispatch. Deleting an action with attachments returns a conflict until detached. Deletion of a rule or action cancels dispatch of outstanding work for that target.

**Rationale** — Rule edits, exports and tools need one durable attachment representation. A rule context applies the same folder access to test history. Snapshots preserve what was approved.

**Alternatives considered** — Independent attachment writes can race with rule updates. Author impersonation makes behavior depend on account lifecycle. An org-wide test history would bypass the rule-folder rule.

## Executor and redaction

**Decision** — Reuse Grafana notification template and secure settings conventions. Bind action context to the notification template engine. Use the same webhook proxy, dialer and TLS configuration for HTTP actions, with an action-specific destination policy that validates the final rendered URL, the addresses actually dialed and each redirect. Allow explicitly configured internal destinations. Apply the configured deadline across rendering and HTTP redirects. Use a least-privilege org principal for Grafana operations and a same-org, method-and-path allowlist plus the target handler's normal authorization for custom requests.

**Rationale** — Templates determine the actual destination only at execution time. Shared networking preserves deployment policy. A dedicated org principal survives author departure. Secure header values and their reflected copies require one redaction path before persistence or disclosure.

**Alternatives considered** — A raw HTTP client would bypass operator settings. Pre-render-only validation misses dynamic hosts. Blanket Grafana admin privileges exceed the spec.

## Notification and approval links

**Decision** — Issue opaque high-entropy handles stored as hashes with immutable org, rule, instance, operation and parameter bindings. Reuse equivalent live handles where practical. Persist acknowledgement and silence handles for the rule lifetime in the active organization link generation. Disabling links increments the generation and re-enabling issues new handles. Run and approval links require login and live authorization. Approval links reference a run and remain usable for duplicate decision acknowledgement while that run is retained. Use the same confirmation workflow for all channels.

**Rationale** — Link parameters stay server-side and GET previews are read-only. A rule-lifetime handle can outlive its alert episode. Generation checks support immediate revocation. Decision uniqueness and expiration belong to the shared run transaction.

**Alternatives considered** — A short-lived signed URL fails the rule-lifetime requirement. Provider interaction callbacks would require bot registration. A mutable query string cannot bind scope, matchers and duration.

## Limits, rollout and integration

**Decision** — Use a SQL-backed rolling 60-second admission check per organization, consuming one permit per outbound attempt including tests and retries. Read the default limit and history retention from Grafana settings, and persist a separate org-level link preference. Use the feature flag as a server and UI gate. Disable it by default in preview 13.3 and change the default for GA 13.5 in its release change. Publish an OpenAPI contract for the new authenticated APIs and generate frontend clients. Coordinate Terraform release acceptance against the pinned provider version when provider support ships.

**Rationale** — An in-memory limiter multiplies capacity by replica count. Separating feature availability from link generation gives org admins independent revocation. Generated clients follow alerting frontend conventions.

**Alternatives considered** — Per-replica limits cannot enforce the org cap. A fixed minute bucket permits bursts across minute boundaries. A handwritten UI client duplicates the schema.
