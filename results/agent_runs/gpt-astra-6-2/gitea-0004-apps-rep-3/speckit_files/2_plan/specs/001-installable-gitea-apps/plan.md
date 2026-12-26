# Implementation Plan: Gitea Apps

**Feature** `001-installable-gitea-apps` · **Checkout** detached at `23836eb610` · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

A developer registers one externally hosted app. Each installing account approves its own repository selection and permissions. Implement this distinction throughout Gitea, from token issuance to the worker that sends a queued webhook. Ship installation and incident containment together before enabling design partners to use app credentials.

## Technical Context

| Area | Choice and constraint |
| --- | --- |
| Runtime | Gitea server, Go 1.27 (toolchain 1.27.4), chi routing, XORM, existing JWT v5 and OAuth2 provider |
| UI | Go HTML templates, semantic forms, existing TypeScript features where interaction needs them, English strings in `options/locale/locale_en-US.json` |
| Persistence | Additive versioned SQL migrations for SQLite, MySQL, PostgreSQL and MSSQL. Use configured avatar storage and the existing webhook worker queue. |
| Scale | One registration has at most two active keys, up to 100 registrations per owner by default, and potentially many installations and repositories. Index app/account, installation/repository, token digest, delivery due time and commit/check lookups. Filter lists in SQL before counts or pagination. |
| Timing | Revocation/suspension effective on the next request, maximum installation token lifetime one hour. Limit each logo download to ten seconds and five redirects. Drive time-dependent tests with controlled timestamps. |
| Validation | Go unit, migration and integration tests, SQLite locally and all supported databases in CI. Use Playwright for consent and review screens. Verify Swagger generation and protocol access through real entry points. |

### Instance settings

Document these defaults in `custom/conf/app.example.ini`. Apply `ALLOW_USER_APPS` to personal registration, including manifest confirmation. Organization registration always requires an organization owner.

```ini
[apps]
ENABLED = true
ALLOW_USER_APPS = true
INSTALLATION_TOKEN_LIFETIME = 1h
USER_TOKEN_LIFETIME = 8h
MAX_APPS_PER_OWNER = 100
LOGO_MAX_SIZE = 1MB
```

## Constitution Check

**Before research — pass.** The constitution in `.specify/memory/constitution.md` contains only template placeholders. It establishes no ratified gates. The applicable constraints come from the feature specification and repository instructions. Reviewed the backend, frontend, refactoring, development and testing guides and the GitHub and GitLab precedents in [research.md](research.md).

**After design — pass.** The design uses the existing server, database, authorization-code flow, queue, avatar store and UI. New persistent grants model authority that existing OAuth2 scopes and repository roles cannot express. Changes to existing entry points are conditional on app identity or an app-qualified branch rule. Additive migrations preserve historical authors and existing grants. Verify those compatibility promises with legacy fixtures alongside app scenarios.

## Project Structure

### Documentation (this feature)

`specs/001-installable-gitea-apps/` contains this plan, [research decisions](research.md), the [data model](data-model.md), [REST contracts](contracts/rest.md), [web and event contracts](contracts/web-and-events.md) and the [validation guide](quickstart.md). The specification defines acceptance criteria and rollout dates.

### Source code (repository root)

| Location | Responsibility |
| --- | --- |
| `models/apps/`, `services/apps/` (new), `modelmigration/v29/` | Registration, keys, review, installation coverage, issuance, state transitions and migration registration in `modelmigration/migrations.go` |
| `models/user/`, `models/auth/`, `services/auth/`, `services/oauth2_provider/`, `services/context/` | Bot provisioning, client linkage, request principal, restricted and delegated authentication |
| `routers/api/v1/`, `modules/structs/`, `routers/api/v1/swagger/` | Explicit operation permissions and app management, credential and check-run API contracts |
| `routers/web/`, `routers/private/`, `services/lfs/`, `routers/api/packages/` | Git HTTP and receive hooks, LFS and registry credentials, filtering and operation checks |
| `models/git/`, `services/pull/`, `services/repository/`, `models/issues/`, `models/repo/` | Check runs, protected branches and attribution of authored content |
| `models/webhook/`, `services/webhook/`, `services/notify/`, `services/mailer/`, `services/uinotification/` | Grant-aware delivery, lifecycle records and owner change notices |
| `modules/egress/`, `modules/avatar/`, `modules/storage/` | Policy-checked logo retrieval, normalization and local serving |
| `templates/{admin,explore,org,repo,user}/`, `web_src/js/features/` | Directory, registration, installation, review, provenance and administration UI |
| `modules/setting/`, `custom/conf/app.example.ini`, `models/audit/`, `services/audit/`, `modules/metrics/` | Instance controls, audit event schema and operational reporting |
| `tests/integration/`, `tests/e2e/`, `models/fixtures/` | Cross-surface and UI acceptance with independent installations |

## Implementation sequence

1. **Registration and configuration (FR-001–004, FR-019).** Load the six specified settings, validate lifetime bounds at startup and document defaults in the sample config with the required companion configuration cheat-sheet update. Create app, bot and client in one transaction. Use a serialized owning-account write for quota, unique normalized slug and bot name, and serialized key mutation for the rotation cap. Restrict the reserved bot-name form to the provisioning path. Keep the slug stable as the bot identity. Separate human management authentication from assertion-only endpoints.
2. **Installation and containment (FR-004–009, FR-015, FR-018).** Deliver public discovery, private visibility, request notification, explicit review, callback and owner controls. Implement one grant evaluator accepting the principal, operation and concrete resource. Apply it before data access and writes on all four surfaces, including derived credentials and Git pre-receive. Propagate installation identity to these handlers and exercise each surface against an excluded repository. Atomically invalidate credential generations on suspension. Recheck before allowlist evaluation. Expose this slice for the January 15 beta only when both P1 stories pass.
3. **Grant changes and user consent (FR-010–012).** Diff requested and approved revisions per installation. Send durable in-app and email notices after commit. Revalidate the revision on approval. Cap delegated access at both live user rights and the effective installation grant. Persist app provenance in the same unit of work as each delegated write. Show the user and app on all five specified content types, including after deletion of the registration.
4. **Manifest and delivery (FR-003, FR-013–014, FR-016–017).** Share registration validation and quota checks between manual and manifest confirmation. Bind preview to the signed-in owner and stage normalized logo and encrypted credential handoff separately. Deliver ordinary events only after checking current coverage, permission and subscription. Persist terminal lifecycle notices before deleting installation state and enqueue after commit. Use bounded retries and preserve delivery history per attempt.
5. **Checks, administration and reporting (FR-015, FR-018–020).** Publish basic check runs and statuses, evaluate publisher-qualified requirements for the current head and retain existing branch allowlist semantics. Add instance suspension and admin-only per-app installation counts. Audit changes and issuance without secrets. Aggregate operational counts independently of optional audit output. Evaluate adoption against partner baselines. Generate Swagger and verify user, organization and app-only operations.
6. **Release validation.** At January 19 review, observe owners describing coverage and release authority on the confirmation screen. Before February 5 freeze, run the cross-surface containment matrix, upgrade fixtures, UI attribution, manifest and delivery checks. Target March 12 release. Administrators can roll back operationally by disabling Apps. This retains registrations, suppresses app authentication and outbound sends, and rejects new registrations. Evaluate the 30% adoption target in June 2027.

## Design validation

The [quickstart](quickstart.md) exercises the five stories and containment across installations. Validate absence of data disclosure as well as HTTP status, including response counts, Git/LFS payloads, package listings and queued deliveries. Run `make fmt` after Go changes, scoped linters, `make generate-swagger`, `make swagger-validate` and migration tests during implementation.
