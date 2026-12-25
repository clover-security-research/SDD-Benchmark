# Implementation Plan: Gitea Apps

**Feature** `001-gitea-apps` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Give each integration a durable bot identity and each installing account control over its repositories, permissions and events. Implement registration, installation and delegated consent in the existing Gitea process. Carry the app and installation identity through authentication, resource authorization, authorship, webhook delivery and branch checks. Ship these surfaces together so that suspending an installation stops its next operation on every supported transport.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and dependencies | Go 1.27 (toolchain 1.27.4), Chi routes, XORM, golang-jwt/jwt/v5, Go templates and the existing TypeScript/Vite frontend |
| Storage and platform | Existing self-hosted Gitea server, instance SQL database and avatar storage. Use portable migrations for SQLite, PostgreSQL, MySQL and SQL Server. Reuse the webhook queue. |
| Testing | Go model, service and integration tests, migration fixtures, focused Playwright coverage for browser confirmation and consent. Validate generated Swagger. |
| Performance | Index current access by installation and resource. Batch repository snapshots on issuance. Bound logo requests to ten seconds and avoid synchronous network fan-out during registration edits. |
| Scope | Gitea 1.29, one instance, six user stories, FR-001 through FR-022. The twelve-repository trial and independent second installation exercise narrowing and isolation. |
| Limits | Two active keys. App JWT interval ≤10 minutes with 60 seconds of tolerance. Installation token ≤1 hour. Manifest exchange ≤10 minutes. User refresh lifetime 30 days. |

## Constitution Check

**Before research:** Pass. The constitution is an unratified template with no enforceable gates. The repository requires prior-art review and design within its existing languages and structure.

**After design:** Pass. Research covers GitHub and GitLab precedents. The design uses existing service boundaries, portable schema migrations, instance settings, generated Swagger and repository test targets. No new runtime or external service is required. The owner approval, emergency cutoff and one-time credential handoff have explicit validation scenarios.

## Project Structure

### Documentation

| Artifact | Purpose |
| --- | --- |
| [research.md](research.md) | Integration choices, evidence and alternatives |
| [data-model.md](data-model.md) | Entities, constraints and state changes |
| [contracts/interfaces.md](contracts/interfaces.md) | HTTP, settings and delivery contracts |
| [quickstart.md](quickstart.md) | End-to-end acceptance and regression checks |

### Source code

| Repository location | Planned work |
| --- | --- |
| `models/`, `modelmigration/v29/`, `modelmigration/migrations.go` | Register app tables, uniqueness constraints and indexes. Add optional associations to existing OAuth2, hook and authorship records. Existing rows retain their current meaning. |
| `services/auth/`, `services/oauth2_provider/`, proposed `services/apps/` | JWT verification, issuance, registration transactions, consent, owner checks, selection and approval. Share one resource authorization decision across transports. |
| `modules/setting/`, `modules/egress/`, `modules/avatar/`, `modules/storage/` | Instance settings, validated outbound requests, bounded image normalization and local logo storage. |
| `routers/api/v1/`, `modules/structs/`, `routers/web/`, `templates/` | API DTOs and Swagger annotations, directory, account and repository settings, consent, owner review and site administration. Use `options/locale/locale_en-US.json` for interface strings. |
| `routers/web/repo/`, `routers/private/`, `services/lfs/`, `routers/api/packages/`, `services/context/` | Resolve repository, package and operation for HTTP Git, hook callbacks, LFS and package protocols. |
| `services/notify/`, `services/webhook/`, `models/webhook/`, `services/uinotification/`, `services/mailer/` | App deliveries, lifecycle snapshots, delivery inspection and approval notices. |
| `models/git/`, `services/pull/`, `services/release/`, `models/issues/` | Protected refs, check runs and provenance of writes. |
| `services/audit/`, `modules/metrics/`, `tests/integration/`, `tests/e2e/` | Record lifecycle and issuance, expose aggregate measurements, exercise protocols and user stories. |

## Implementation sequence

1. **Register the app (FR-001–004, 021).** Add additive schema migrations and the instance-only `[apps]` section. Default ENABLED and ALLOW_USER_APPS to true, INSTALLATION_TOKEN_LIFETIME to 1h, USER_TOKEN_LIFETIME to 8h, MAX_APPS_PER_OWNER to 100 and LOGO_MAX_SIZE to 1 MB. Apply limits before committing manual or manifest registration. Publish the same ownership checks to web and API handlers. Restrict registration edits and key rotation to the personal owner or current organization owners.
2. **Approve and enforce installation access (FR-005–010).** Ship selection, callback, requests and suspension together with token snapshots and live resource checks. Map each supported action to its category and required level. Filter lists, searches and pagination before returning totals. A public repository or a bot's ordinary rights cannot expand a grant. Reject unclassified operations. Recheck repository ownership after transfers. Resolve release creation and tag mutation independently where the operation creates a tag.
3. **Support user delegation (FR-011–012).** Link app registrations to existing OAuth2 consent and token exchange. Route app-linked access/refresh through app lifetimes and grant checks. Record app provenance beside normal user authorship, including repository and object ID for API-created Git commits. Render it wherever the specified objects display authors.
4. **Route events and verify checks (FR-013–015).** Filter by effective subscriptions and installation coverage at enqueue and send, including redelivery. Suspend ordinary queued work permanently across a suspension/resume cycle. Preserve required lifecycle deliveries independently. Validate covered bots when setting and using branch allowlists, and require matching app check results on the candidate head.
5. **Complete vendor and owner workflows (FR-016–020).** Share validators and the registration transaction across preview, confirmation and direct registration. Add safe logo diagnostics, atomic one-time conversion, reviewed permission diffs and owner notifications. Publish and validate all contracted routes through Swagger.
6. **Release and measure (FR-021–022, SC-001–005).** Give site admins app counts, installations and site suspension. Keep the feature flag on every app entry point and delivery worker. Verify a disabled instance still accepts existing OAuth2 applications. Aggregate registered apps, active installations, hourly issuance and delivery success from durable changes or outcomes. Report distinct baseline machine users deactivated after an explicitly matched installation, divided by baseline inventory, for the June 2027 30% target.

## Verification

Use the [validation guide](quickstart.md) on the implemented feature. Include concurrency cases for registration limits, key slots, confirmation and redemption. Exercise newly migrated and existing databases. Run focused tests through normal web, REST, Git, LFS and package entry points and assert the persisted result of each denied mutation. For changes to Go, Swagger, templates, JavaScript or CSS, use the corresponding format, generation and lint targets in `make help`. Generate the task backlog in the separate Spec Kit tasks step.
