# Git Sync Research

## Decisions

### Backend architecture

- **Decision**: Implement Git Sync inside the current Django/DRF service, PostgreSQL models, and Celery worker. Put normalized Git Sync models in `plane.db.models.integration`, provider/domain operations in `plane.services.git_sync`, and asynchronous event handling in `plane.bgtasks`.
- **Rationale**: The repository already uses Django 5.2.17, DRF 3.18.3, PostgreSQL, Redis, and Celery 5.5.3. Existing webhook/background task patterns cover request authentication, task dispatch, retries, and delivery diagnostics. No separate service or new runtime dependency is needed.
- **Alternatives considered**: A new service or provider SDK per integration would add deployment and dependency surface while the existing API already owns workspace, project, issue, and state authorization.
- **Repository evidence**: `apps/api/pyproject.toml`; `apps/api/plane/app/views/webhook/base.py`; `apps/api/plane/bgtasks/webhook_task.py`.

### Git data model and legacy compatibility

- **Decision**: Use provider-neutral Git connection, repository, project-link, activity, work-item-reference, delivery, summary-comment, and provider-call-log records. Keep repository identity separate from its project links, with a unique project/repository link and a many-project relationship. Treat `GithubRepository`, `GithubRepositorySync`, `GithubIssueSync`, and `GithubCommentSync` as migration inputs.
- **Rationale**: The current legacy schema is GitHub-specific, has `GithubRepositorySync.repository` as a one-to-one relation, and stores project-specific syncs. The specification requires multiple providers, repositories reused across projects, personal connections, and retained history.
- **Alternatives considered**: Extending the old models would preserve schema familiarity but would continue to couple a repository to one sync/project and would make GitLab and personal connections awkward.
- **Repository evidence**: `apps/api/plane/db/models/integration/github.py`; exports in `apps/api/plane/db/models/integration/__init__.py` and `apps/api/plane/db/models/__init__.py`; migrations in `apps/api/plane/db/migrations/`.

### Provider abstraction and HTTP client

- **Decision**: Define one provider adapter interface for connection identity/version checks, repository listing, event verification, branch creation, draft pull/merge request creation, and summary-comment create/update. Implement GitHub.com, GitHub Enterprise Server, and GitLab adapters using the existing `requests` library and each provider's REST API. Use GitHub App installation/user credentials for GitHub.com, per-server app credentials for GHES, and access tokens for GitLab as specified.
- **Rationale**: Provider calls share product operations but differ in authentication, API roots, payload shape, capabilities, and webhook validation. `requests==2.33.0` and `cryptography==50.0.0` are already direct dependencies.
- **Alternatives considered**: Directly branching provider behavior in views/tasks would spread provider-specific decisions across the codebase. Introducing provider SDKs is not necessary for the required operations and would add version-specific dependencies.
- **Primary documentation**: [GitHub REST API: Pull requests](https://docs.github.com/en/rest/pulls/pulls); [GitLab REST API: Project webhooks](https://docs.gitlab.com/api/project_webhooks/).

### Inbound events, retries, and idempotency

- **Decision**: Verify provider authentication before accepting a delivery; persist a delivery keyed by provider instance and delivery ID under a database uniqueness constraint; enqueue the delivery ID to Celery; process it idempotently and retain the input needed for authorized replay. Return success after durable acceptance, not after all provider/Plane processing completes.
- **Rationale**: Provider delivery may repeat or arrive out of order, and remote work can exceed request timeouts. A persistent inbox makes acknowledgment, retry, replay, diagnostics, and de-duplication auditable. GitHub documents the delivery GUID header and out-of-order delivery behavior.
- **Alternatives considered**: Synchronous event processing risks provider timeouts and makes safe retries difficult. In-memory de-duplication does not survive worker restarts or concurrent delivery.
- **Primary documentation**: [GitHub webhook events and payloads](https://docs.github.com/en/webhooks/webhook-events-and-payloads); [GitHub validating webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries); [GitHub Enterprise Server webhook troubleshooting](https://docs.github.com/en/enterprise-server@3.20/webhooks/testing-and-troubleshooting-webhooks/troubleshooting-webhooks).

### Webhook authentication

- **Decision**: Validate GitHub.com app deliveries with HMAC-SHA256 over the unmodified request body using constant-time comparison. Use a per-connection secret and opaque endpoint identifier for self-managed installations. Support GitLab's signed webhook mode when available and the specified access-token setup's secret-token header where required; compare secrets in constant time and scope each secret to the connection. Generate unique secrets and never display them after initial provisioning.
- **Rationale**: GitHub recommends `X-Hub-Signature-256` and constant-time comparison. Current GitLab documentation describes both a signing-token HMAC signature and a weaker plain secret-token header. The per-connection route and secret meet the specification's self-managed provider isolation requirement.
- **Alternatives considered**: Trusting delivery IPs or user-agent strings is insufficient authentication. A single shared secret across self-managed connections would prevent independent credential rotation and connection-level isolation.
- **Primary documentation**: [GitHub validating webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries); [GitLab webhooks](https://docs.gitlab.com/user/project/integrations/webhooks/).

### Self-managed networking and certificates

- **Decision**: Validate and normalize each configured base address, reject URL-embedded credentials, pin resolved destinations to prevent DNS rebinding, and manually revalidate redirects. Allow administrator-configured private provider addresses, but reject loopback, link-local, metadata, multicast, and unspecified destinations. Keep redirects on the configured provider origin unless the adapter explicitly allows a documented provider redirect. Apply the supplied CA bundle to verification for that connection; never disable TLS verification. Use bounded connect/read timeouts and capped response reads.
- **Rationale**: Self-managed Git hosts may be private, but arbitrary user-controlled provider URLs create an SSRF path. The repository's `plane.utils.url_security` already provides pinned requests, redirect revalidation, and capped reads. Git Sync must explicitly extend its host policy for the intended private-host use case rather than bypass existing protection globally.
- **Alternatives considered**: Reusing public-only URL validation would make the required private installations unusable; allowing all destinations or following redirects unchecked would expose internal services. Disabling TLS verification would defeat the certificate-bundle requirement.
- **Repository evidence**: `apps/api/plane/utils/url_security.py`; `apps/api/plane/utils/ip_address.py`; `apps/api/plane/app/serializers/webhook.py`.

### Credential protection and diagnostics

- **Decision**: Store credential material separately from public connection metadata and encrypt it at rest with the existing Fernet-based helper in `plane.license.utils.encryption`. Add a Git Sync wrapper that treats an empty encryption/decryption result as an error and prevents the connection from being saved or used with missing credentials. Strip tokens, private keys, webhook secrets, authorization headers, and credential-bearing response fields before logs and diagnostics; preserve only the non-secret headers and first 2 KB excerpt required by the spec.
- **Rationale**: The repository already has `cryptography` and a Fernet helper derived from `settings.SECRET_KEY`. Existing webhook serializers establish the pattern of withholding secrets from list/retrieve responses. The helper logs and returns an empty string on failure, so Git Sync must fail closed around it.
- **Alternatives considered**: Plaintext JSON secrets would reproduce a legacy pattern but do not satisfy the new secret handling requirement. Returning masked or partially revealed values still risks disclosure and is unnecessary for the workflows.
- **Repository evidence**: `apps/api/plane/license/utils/encryption.py`; `apps/api/plane/app/serializers/webhook.py`; `apps/api/plane/tests/contract/app/test_webhook_secret_key_scope_app.py`.

### API surfaces and authorization

- **Decision**: Use authenticated `plane.app` endpoints for workspace/member settings and provider operations, plus API v1 work-item Development reads and project repository-link management. Scope Development queries from the same issue queryset/permission path used for issue detail, including guest restrictions. Require project-admin roles for repository link management and workspace-admin roles for workspace connections, mappings defaults, summaries, and full logs/replay.
- **Rationale**: Plane keeps UI-facing APIs in `apps/api/plane/app` and supported programmatic v1 routes in `apps/api/plane/api`. FR-027 explicitly requires API v1 parity for development information and repository links. Existing issue permissions are the proper access boundary for attached Git activity.
- **Alternatives considered**: Exposing all features through UI-only routes fails FR-027. A separate Git permission model risks a mismatch that could disclose work-item activity.
- **Repository evidence**: `apps/api/plane/app/urls/issue.py`; `apps/api/plane/api/urls/work_item.py`; `apps/api/plane/app/views/issue/base.py`; `apps/api/plane/app/serializers/issue.py`.

### Web UI and rollout

- **Decision**: Add connection management to workspace integrations, repository selection and state mapping to project integration settings, and a Development widget/actions to the work-item detail composition. Gate requests and UI by a workspace Git Sync setting, with the instance/release configuration controlling eligibility and self-managed default behavior.
- **Rationale**: The app already has settings cards and GitHub repository picker components, API service classes, a work-item detail widget registry, and per-instance configuration. These are the expected extension points.
- **Alternatives considered**: A new standalone UI area would duplicate navigation and service patterns; instance-only gating cannot satisfy the required per-workspace control.
- **Repository evidence**: `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`; `apps/web/components/project/integration-card.tsx`; `apps/web/components/integration/github/select-repository.tsx`; `apps/web/components/issues/issue-detail-widgets/root.tsx`; `apps/web/services/integrations/`.

### Sync log retention and history

- **Decision**: Keep inbound deliveries and provider call details visible for 30 days, redact before persistence where possible, and run scheduled cleanup for expired diagnostics. Preserve normalized activity after unlinking; retain commit-only records for 90 days after a repository becomes unlinked everywhere, as specified.
- **Rationale**: Diagnostics need a bounded inspection window, while unlinking must stop new associations without erasing work-item history. The repository uses scheduled/background tasks for cleanup.
- **Alternatives considered**: Deleting all data at unlink loses the required history; retaining raw provider payloads indefinitely is unnecessary and increases sensitive data exposure.
- **Repository evidence**: `apps/api/plane/bgtasks/cleanup_task.py`; `apps/api/plane/db/models/webhook.py`.

## Unresolved Clarifications

None. Product choices and provider-specific implementation assumptions above are resolved for planning based on the feature specification, existing repository architecture, and primary provider documentation.
