# Implementation Plan for Gitea Apps

**Branch** `001-add-gitea-apps` (Spec Kit feature identifier, detached checkout) | **Date** 2026-12-08 | [Specification](spec.md)

## Summary

Add owner-managed integrations with scoped bot credentials, delegated OAuth2, installation webhooks, required checks and manifest registration. Keep Apps in the Gitea server and enforce app grants at each supported operation's authorization boundary.

## Technical Context

- **Language and platform** — Go 1.27 (toolchain 1.27.4), TypeScript, Go HTML templates and Vue 3 where interactive state warrants it. Node ≥22.18 and pnpm 12.17. Target the existing self-hosted Gitea 1.29 server.
- **Dependencies** — chi, XORM, existing OAuth2, queue, storage, audit, notification and metrics infrastructure. Use Go crypto and existing JWT support.
- **Storage** — SQLite, PostgreSQL, MySQL and MSSQL through portable migrations. Use configured avatar/object storage for normalized logos.
- **Testing** — Go unit and migration tests, HTTP integration tests, minimal Playwright coverage of owner review and manifest confirmation.
- **Performance and scope** — Authorize from indexed, committed state at request admission and webhook dispatch. Paginate listings, batch fan-out, bound logo retrieval to ten seconds and five redirects. Default to 100 apps per owner and two active keys per app. Apply the acceptance and partner measurements in the specification.

## Constitution Check

The constitution file contains template placeholders and establishes no ratified gates. Before research, the repository rules require existing layers and conventions, prior-art review, cross-database portability and focused tests. Post-design, the proposed packages follow those layers, the API uses the v1 Swagger workflow, and the validation plan covers upgrades and authorization across transports. No exceptions are required.

## Project Structure

| Area | Plan |
| --- | --- |
| Models and migration | Add `models/apps` and register additive migrations under `modelmigration`. Reference existing user, OAuth client and repository IDs. |
| Services and authorization | Add `services/apps` for lifecycle, token admission, permissions and handoffs. Carry a typed credential context through `services/auth` and transport routers. Recognized app credentials fail closed in the authentication group. Cover API scope guards, repository assignment and sudo, `routers/web/repo/githttp.go`, LFS server and locks, and package assignment and protocol exchanges. Keep database and low-level packages free of service dependencies. |
| REST and OAuth | Extend `routers/api/v1`, `modules/structs` and Swagger registrations. Reuse authorization-code consent through `routers/web/auth/oauth2_provider.go` with app-specific issuance and validation. |
| Git and packages | Apply repository checks in smart HTTP and `services/lfs`; apply package-level checks in `routers/api/packages` and `services/packages`. |
| Settings and UI | Extend personal, organization, repository and admin settings under `routers/web` and `templates`. Add the public directory and use `options/locale/locale_en-US.json`. |
| Events and checks | Extend `services/webhook`, `models/webhook`, commit status and `services/pull` protection evaluation. Use `services/audit` and existing notification channels. |
| Operator controls | Add an Apps section under `modules/setting` and document it alongside existing configuration. Validate configured lifetimes and apply the installation one-hour cap. Disabling Apps blocks new admissions and deliveries; persist a global credential epoch before returning to service so re-enable cannot revive pre-disable installation tokens. Expose app count, active installation count, token issuance counter and delivery outcome counters without app or repository metric labels. |
| Validation | Use adjacent Go tests and `tests/integration`, `tests/e2e` and the migration harness. |

## Design sequence

1. Define schema, configuration, owner authorization, bot identity, registration and keys. Keep app bots out of interactive authentication, credential creation and seat accounting. Preserve actor IDs when retiring bots.
2. Implement installation review and lifecycle, then introduce typed credentials and explicit operation permissions. Deny unmapped operations, including administrator routes, SSH and ordinary web sign-in. Use current repository identity and grant state on shared REST, Git HTTP, LFS and registry paths. For package writes require an existing covered association or an explicitly authorized repository association committed with creation. Filter listings and reject registry operations whose package association cannot be established.
3. Extend OAuth consent, refresh and revocation with app identity. Intersect current user permission and installation approval on every delegated operation. Persist app attribution for supported resources and API-generated commits without replacing user authorship. Keep standalone OAuth clients on their existing path.
4. Route approved events through the existing webhook worker. Recheck eligibility on every attempt before dispatch. Record lifecycle notices from committed transitions with a minimal payload. Extend branch protection to recognize bot IDs and separately identify required check runs by app and name.
5. Add manifest review and atomic code redemption. Apply the existing outbound destination policy with an explicit trusted-host allowance and validate every redirect and resolved destination. Normalize accepted raster images before storage. Publish Swagger, add operator guidance and run the transport and lifecycle acceptance matrix.

See [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).
