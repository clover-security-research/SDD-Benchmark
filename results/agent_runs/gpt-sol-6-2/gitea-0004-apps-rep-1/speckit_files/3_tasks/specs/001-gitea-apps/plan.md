# Implementation Plan: Gitea Apps

**Branch** `001-gitea-apps` (Spec Kit feature label, checkout detached at `23836eb610`)  
**Date** 2026-12-08 · **Spec** [Gitea Apps](spec.md)

## Summary

Ship owned app registrations with bot identities, account-approved installations, scoped installation and delegated credentials, and app-level webhooks for Gitea 1.29. Use Gitea's existing auth, repository permission, OAuth2, webhook, notification, storage and settings infrastructure. Apply a shared app authorization policy at each supported resource boundary.

## Technical Context

| Area | Design |
| --- | --- |
| Language and framework | Go 1.27, toolchain 1.27.4, chi, XORM, Go HTML templates, TypeScript and Vue 3 where interactive controls warrant it, existing Tailwind utilities |
| Storage | Gitea SQL database on SQLite, MySQL, PostgreSQL and MSSQL. Existing object storage conventions for local logos and existing webhook task persistence |
| Platform | Self-hosted Gitea web server and existing HTTP clients for REST, Git, LFS and package registries |
| Testing | Go unit and integration tests, migration tests, targeted Playwright flows and Vitest for any isolated TS logic |
| Performance | Indexed lookups on each app-authenticated request, no per-repository query loop when listing coverage or finding event candidates. Measure the three-minute installation goal with design partners |
| Constraints | Ten-minute assertion and conversion windows, one-hour installation token ceiling, eight-hour delegated and 30-day refresh defaults, immediate shutdown for new requests and ordinary deliveries |
| Scope | FR-001–024, five user stories, one app per account installation pair, 100 apps per owner by default, up to two active keys per app |

## Constitution Check

The constitution is an unratified template with no project principles to enforce. The pre-design gate uses the supplied AGENTS.md and repository guides. The design preserves dependency direction, uses existing stacks, adds scoped migrations and uses additive API contracts. Post-design review confirms targeted tests for each auth surface and state transition, existing OAuth2 compatibility, Swagger regeneration and settings documentation. No gate violations require justification.

## Project Structure

| Area | Placement |
| --- | --- |
| Persistence | New `models/app/` and scoped changes to existing user, auth, repository and webhook models. Register schema changes under `modelmigration/` |
| Business policy | New `services/app/`, integrated with auth, repository, package, webhook and notification services |
| Web and API | `routers/web/`, `routers/api/v1/`, `routers/common/`, `modules/structs/`, existing API Swagger registration |
| UI | Account, organization, repository and site admin settings under `templates/`. Interactive controls under `web_src/js/`. Strings in `options/locale/locale_en-US.json` |
| Operator settings | `modules/setting/`, `custom/conf/app.example.ini`, companion configuration reference update |
| Verification | Adjacent Go unit tests, `tests/integration/`, `tests/e2e/` and migration tests |

## Implementation sequence

1. **Registration and persistence (FR-001–005, 020–022).** Add app settings and migrations. Create app, bot and linked OAuth client transactionally with owner quota and slug uniqueness. Add owner management, key rotation, public directory and manifest confirmation. Preserve a historical identity on deletion.
2. **Installation control (FR-005–009, 013).** Add owner approval and repository selection, update notices, repository admin requests, install callback and site administration. Persist approved grants separately from the current request. Use live repository ownership and stable IDs.
3. **Credentials and resource enforcement (FR-008–015, 019).** Add assertion endpoints and installation token issuance, then enforce the common policy for REST, Git HTTP, LFS and packages. Integrate delegated consent and refresh into OAuth2. Persist delegated attribution, add minimal check runs and apply branch rules after checking installation scope.
4. **Delivery and reporting (FR-016–018, 023–024).** Fan out eligible events via existing webhook machinery and gate sends and replays on current state. Record audit events with state mutations and token issuance. Add admin counters and design-partner tracking.
5. **Release validation (SC-001–005).** Test applicable database upgrades, exercise the four auth surfaces and the browser flows, regenerate Swagger, and validate the configuration reference. Roll out to design partners with the instance switch. Measure usability and confirmed machine-user replacement separately from automated acceptance.

The [research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/apps.md) and [validation guide](quickstart.md) define the implementation boundaries.
