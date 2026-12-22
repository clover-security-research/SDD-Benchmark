# Research for Change Events

## Durable acceptance and annotation projection

- **Decision** — Use Grafana SQL storage for a durable inbox and per-organization work records. Acknowledge after a bounded transaction validates current source state, accounts for quota and persists accepted work. Project each destination to an ordinary organization-level API annotation tagged `change`. Keep restricted fields in Change Events storage.
- **Rationale** — `pkg/services/annotations/annotationsimpl/annotations.go` provides annotation writes and permission-aware reads. Its cleanup applies API annotation retention. SQL gives replicas shared acceptance, retries and quotas. Annotation visibility supplies the read boundary for event context and allows existing Explore tag search.
- **Alternatives considered** — In-memory queues lose acknowledged work on restart. Annotation-only storage exposes restricted fields and lacks durable processing state. A new broker adds a deployment dependency.

## Delivery mapping and credentials

- **Decision** — Use format-specific adapters behind one ingest handler, with the precedence and normalization in the [delivery contract](contracts/delivery.md). Reserve a cryptographically random URL lookup token and treat the entire URL as confidential for every format. Store its lookup digest and a protected copy for setup. Use Grafana secrets encryption for recoverable credentials and recognize current and immediately preceding signing secrets during rotation.
- **Rationale** — GitHub signs exact body bytes, GitLab shares a webhook token, and Argo CD supports a configured notification webhook URL and template. Format-specific fixtures cover those differences independently of source type. [GitHub signature validation](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries) · [GitHub payloads](https://docs.github.com/en/webhooks/webhook-events-and-payloads) · [GitLab webhook events](https://docs.gitlab.com/user/project/integrations/webhook_events/) · [Argo CD webhook notifications](https://argo-cd.readthedocs.io/en/stable/operator-manual/notifications/services/webhook/)
- **Alternatives considered** — A source-type-only decoder prevents mixed delivery. A Grafana token introduces account lifecycle dependencies for providers. A normalized-body signature fails native verification.

## Enrichment

- **Decision** — Run enrichment in an independent bounded worker. Build provider API requests from administrator-approved repository/API origin pairs and validated repository identifiers. Enforce approved destinations at connection time, including DNS resolution and redirect handling. Reject redirects by default and require explicitly approved address ranges for private self-managed hosts. Scope credentials to provider, HTTPS origin and authorized repository access. Cache successes for 24 hours by provider, origin, repository, revision and credential scope/generation. Try GitLab then GitHub on eligible origins for Generic and Argo CD.
- **Rationale** — Receipt and base visibility remain independent of provider latency. Credential changes invalidate reuse across access scopes. Enforce 20 unique references per event, a 10-second request deadline and a 2 KiB sanitized diagnostic using bounded error categories.
- **Alternatives considered** — Fetching arbitrary delivery URLs trusts sender-controlled destinations. A revision-only shared cache can disclose private metadata. Inline enrichment delays both acceptance and visibility.

## Destination authorization and deploy windows

- **Decision** — Authorize selected organizations at source configuration time and snapshot the distinct recipients at acceptance. Use explicit organization scope with a Grafana service identity in workers. Reuse Grafana-managed Alertmanager silences, with a persisted window key and serialized reconciliation per key.
- **Rationale** — The notifier exposes org-scoped silence operations. Saved authorization survives membership changes. Explicit operation intent and readback allow recovery after ambiguous remote outcomes.
- **Alternatives considered** — A creator token invalidates legitimate ongoing fan-out when membership changes. A separate muting engine would bypass the existing Silences page and expiry behavior.

## Frontend and configuration ownership

- **Decision** — Use a shared timeline client and drawer in existing React surfaces. Persist a built-in Changes annotation query on newly created eligible dashboards and reconcile linked dashboards idempotently while preserving explicit editor overrides. Use an organization-scoped lifecycle service for HTTP and file provisioning and publish a contract for the external Terraform provider.
- **Rationale** — Dashboard Scenes already manages annotation serialization and time context. Existing repositories and alerting services retain responsibility for their own authorization and data. The provider requires a coordinated release from its own repository.
- **Alternatives considered** — A separate dashboard plugin cannot cover all first-party surfaces. Extending legacy dashboard-only code misses the maintained dashboard path. Recreating sources on provisioning changes loses URLs, signing credentials and source identity.
