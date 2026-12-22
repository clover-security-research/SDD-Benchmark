# Implementation Plan for Gitea Apps

**Feature identifier** `001-gitea-apps` · **Git checkout** detached HEAD · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Add Gitea Apps to the existing server for 1.29. Owners register integrations with dedicated bot identities, and account owners approve repository coverage, permissions and event subscriptions. Integrate installation and delegated authorization into existing protocol entry points, and reuse the OAuth2, webhook, avatar, audit and notification infrastructure.

## Technical Context

- **Language and framework** Go 1.27 (toolchain 1.27.4), Chi, XORM, Go HTML templates, TypeScript with existing pnpm tooling and Vue 3 where complex interaction warrants it.
- **Storage** Existing SQLite, PostgreSQL, MySQL and MSSQL support, plus configured avatar storage and existing webhook task persistence.
- **Testing** Go unit and migration tests, SQLite-backed integration tests with cross-database CI coverage, and Playwright for owner and consent flows.
- **Target** Self-hosted Gitea web server, including REST v1, Git over HTTP, LFS and supported package clients.
- **Constraints** Maximum two active keys per app, 100 apps per owner by default, installation tokens at most one hour, and durable suspension across server processes. Keep account and repository lookups bounded and list queries paginated. Use the first-attempt timing and beta adoption targets in SC-001–005.
- **Dependencies** Reuse existing cryptographic, OAuth2, webhook and storage primitives. No new runtime service or framework is planned.

## Constitution Check

The constitution file is an unfilled template. No ratified project-specific gates are defined. The pre-design check applied the checkout's contribution rules for layering, templates, migrations, API conventions and validation. The post-design check confirms that each proposed interface uses those layers, migration and cross-protocol regression checks are planned, and no exceptions are required.

## Project Structure

| Location | Planned work |
| --- | --- |
| `models/app/`, `modelmigration/` | Add app, grant and credential state, indexes and migrations. Reuse user IDs for attribution. |
| `services/app/`, `services/auth/`, `services/context/` | Manage registrations and installations, resolve credential context, and share permission decisions across transports. |
| `routers/api/v1/`, `modules/structs/` | Add versioned endpoints and Swagger definitions. Integrate resource-operation checks into existing routes. |
| `routers/web/`, `routers/api/packages/`, `services/lfs/` | Wire owner and admin pages, OAuth, Git HTTP, LFS and package authorization. |
| `services/webhook/`, `models/webhook/`, `models/audit/` | Fan out eligible events, track attempts and record sanitized administrative activity. |
| `templates/`, `web_src/`, `options/locale/locale_en-US.json` | Render settings, directory, consent, change review, delivery and attribution UI. |
| `modules/setting/`, `custom/conf/app.example.ini` | Add feature and limit settings and document them in the configuration cheat sheet. |
| `tests/integration/`, `tests/e2e/` | Verify lifecycle, transport permissions, existing credential behavior and owner workflows. |

## Implementation Sequence

1. Establish schema, configuration and bot lifecycle, then implement registration, key management, public discovery and owner-approved installation. Include account-owner notifications and audit writes in these flows.
2. Add signed app authentication and installation credentials with shared transport policy. Validate release attribution, narrowed access, transfer and suspension across transports before opening the design-partner beta.
3. Add approved grant revisions, app webhook fan-out and delivery history, branch-protection bot selection and basic check runs. Expand commit requirements to recognize stable app/check identities.
4. Add confirmed manifest conversion and local logo import. Integrate app-backed OAuth2 consent, refresh and revocation, plus source attribution on supported writes.
5. Complete feature-off and upgrade coverage, Swagger and operator docs. Baseline design-partner machine-user inventory at beta start and record deactivation after matching installations by June 2027. Record first-attempt install and manifest completion time and access comprehension against SC-001 and SC-004.

## Design Artifacts

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Validation guide](quickstart.md)

## Requirement Coverage

| Requirements | Design and validation |
| --- | --- |
| FR-001–005 | Registration, bot and key model, owner and directory contracts, registration and approval scenarios. |
| FR-006–010 | Proof and credential contracts, snapshot and revocation rules, protocol scope and cutoff scenarios. |
| FR-011 | OAuth client linking, consent and contribution provenance, delegated release and revocation scenario. |
| FR-012–014 | Installation-aware delivery and retry, app checks and branch enforcement scenario. |
| FR-015–016 | Confirmed conversion and logo import, single redemption and error validation. |
| FR-017–019 | Settings and feature-off coverage, versioned automation contracts, audit and metrics validation. |
