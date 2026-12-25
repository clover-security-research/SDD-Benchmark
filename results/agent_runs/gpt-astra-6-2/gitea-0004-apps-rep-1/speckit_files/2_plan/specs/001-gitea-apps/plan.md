# Implementation Plan: Gitea Apps

**Feature** `001-gitea-apps` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Gitea 1.29 will let owners install an app on an account, approve its permissions and events, and withdraw access while credentials are outstanding. An installation acts as one recognizable bot. A delegated request acts as the consenting person within the intersection of their current rights and the installation grant. Deliver the installation and incident-response paths together as the first partner beta.

## Technical Context

| Area | Design constraint |
| --- | --- |
| Runtime | Existing Gitea Go 1.27 web service, chi routes, XORM transactions, Go templates, TypeScript 6 and Vue 3 for interactive controls where needed. Use pnpm and the existing build. |
| Storage | SQLite, PostgreSQL, MySQL and MSSQL. Store metadata and credential state in SQL and normalized images in configured avatar storage. Add migrations in modelmigration/v29 and register them in modelmigration/migrations.go. |
| Dependencies | Existing JWT v5 library, standard RSA/PEM support, OAuth2 provider, egress policy, notifications, mail, webhook worker, audit, branch protection and metrics. |
| Configuration | Define instance-only [apps] settings in modules/setting and custom/conf/app.example.ini. Defaults are ENABLED=true, ALLOW_USER_APPS=true, INSTALLATION_TOKEN_LIFETIME=1h, USER_TOKEN_LIFETIME=8h, MAX_APPS_PER_OWNER=100, LOGO_MAX_SIZE=1MB. Bound installation lifetime to one hour. Document these in the configuration cheat sheet through the usual companion docs change. |
| Scale and timing | Two active keys per app, one active installation per app/account. Use indexed lookups per credential and batched repository selection. Validate twelve selected repositories and a thirteenth excluded repository. Suspension applies to every subsequently authorized operation on every node. |
| Testing | Go unit and database integration tests, Playwright for owner review and attribution, migration coverage on supported engines. Use the repository targets in [Quickstart](quickstart.md). |

## Constitution Check

**Before research.** The checkout's constitution is an unratified template with no defined principles. Its example gates do not apply. Repository guidance requires GitHub and GitLab prior art, the existing dependency direction, generated API documentation, migrations for persisted changes and focused tests. The design uses those constraints.

**After design.** The model, contracts and validation guide use the existing service boundaries and cover the five user stories, including live revocation and ordinary OAuth2 compatibility. All design decisions needed for task generation are recorded in [Research](research.md). No constitutional exception is required.

## Project Structure

| Location | Responsibility |
| --- | --- |
| specs/001-gitea-apps/ | This plan, [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md). |
| models/app/ and services/app/ (new) | Registration, installations, keys, grant approval, policy evaluation and lifecycle transitions. Use db.WithTx for related writes. |
| models/user/, models/auth/, services/auth/, services/oauth2_provider/ | Bot identity, linked OAuth2 client, credential recognition and delegated grants. |
| routers/api/v1/, modules/structs/, services/context/ | REST endpoints, operation-to-permission mapping, request principals and Swagger types. |
| routers/web/repo/githttp.go, services/lfs/, routers/api/packages/ | Git service discovery and transfer, LFS transfer and locks, registry access including derived credentials. |
| routers/web/, templates/, web_src/js/, options/locale/locale_en-US.json | Personal, organization, repository and admin settings, public directory, consent and attribution. |
| services/notify/, services/webhook/, models/webhook/, services/uinotification/, services/mailer/ | Subscription approval notices, lifecycle events, signed delivery attempts and redelivery. |
| models/git/, services/pull/, services/release/, services/issue/, services/repository/ | Published results, branch-rule checks, persisted activity attribution and bot allowlists. |
| modules/egress/, modules/avatar/, modules/storage/ | Bounded logo import and locally served image. |
| models/audit/, services/audit/, modules/metrics/, tests/integration/, tests/e2e/ | Audit, reporting and validation through normal entry points. |

### Delivery sequence

1. **Establish identities and configuration (FR-001–003, FR-019–020).** Register app, OAuth client and bot in one transaction. Enforce canonical unique slug and owner quota during creation, and two-key limit during rotation. Show private material once. Keep bot sign-in disabled and exclude app bots from seat counts. Add audit fields alongside the first mutations.
2. **Ship the bounded installation beta (FR-004–009, FR-018).** Deliver directory, owner review, private app eligibility, account callback and repository settings/request notification. Implement issue-time scope, current-access discovery and revocation together with the four protocol adapters. Gate beta on the selected-repository release and cross-protocol suspension tests, including administrator suspension. Preserve existing installations when visibility changes to private.
3. **Delegate and attribute (FR-010–011).** Extend the existing authorization-code path with explicit consent and per-app access/refresh lifetimes. Apply the human's existing operation checks to each resource. Store app attribution for API-created commits, issues, comments, releases and reviews and render it with the human author.
4. **Complete event and repository workflows (FR-012–015).** Add app deliveries, change review and feedback, then basic check runs and app-aware required checks. A protected-branch allowlist controls an otherwise authorized operation. Repository transfer and installation removal must update access and queued ordinary events together.
5. **Finish guided registration and reporting (FR-016–020).** Add manifest preview and single-use conversion using the same registration service. Expose owner management through Swagger, aggregate administrative reports and record partner-confirmed retirements. Validate the full walkthrough before the freeze and measure the 30% retirement target by June 2027 against the pre-installation partner baseline.

### Release verification

Run migration tests against existing data, including legacy OAuth2 grants and branch rules. Run make fmt, scoped linters, make generate-swagger and make swagger-validate after implementation. Disabling Apps must stop new issuance, requests and delivery on all nodes while existing OAuth2 applications continue working. The release can be disabled through the instance setting without reverting schema or losing attribution.

## Complexity Tracking

No gate violations.
