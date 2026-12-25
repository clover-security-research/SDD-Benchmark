# Implementation Plan: Gitea Service Desk

**Feature:** `001-service-desk` (detached checkout) · **Date:** 2026-12-25 · **Input:** [Feature specification](spec.md)

## Summary

Give each enabled repository a Desk backed by numbered Gitea issues. Email, the public form and portal replies converge on one service that records authorship, audience, participants and state before triggering delivery. Desk-only agents can triage requests and hand a summary to engineering without receiving target repository access.

## Technical Context

| Area | Design target |
| --- | --- |
| Runtime and UI | Gitea server, Go 1.27 (toolchain 1.27.4), chi, XORM, Go HTML templates. Use existing TypeScript 6, pnpm 12.17 and Tailwind utilities where interaction requires them. |
| Storage | Existing SQLite, PostgreSQL, MySQL and MSSQL databases, issue/comment/attachment models, configured object storage, Gitea queues and mailer. |
| Testing | Go package tests, DB-backed integration and migration tests, Playwright for the form, portal and agent workflow. |
| Scope | One owner bot, multiple desks per owner, email participation across owners. One request issue per accepted intake. The form and portal require outgoing mail and operate independently of IMAP. |
| Performance | Indexed, paginated reads for queue and address history. Fetch images off the intake path, at most 20 per message and 5 MiB each by default, with a ten-second deadline per image. No new latency or volume target is specified. |
| Compatibility | Default off. Existing issues, legacy account replies and unsubscribe links retain their behavior. Previously created desk data retains its audience through configuration changes. |

## Constitution Check

**Before research — pass.** The constitution is an unratified template containing no project principles. No constitution exception is required. Repository requirements apply, including prior-art review, package dependency direction, additive migrations, API documentation and focused tests.

**After design — pass.** Decisions use existing repository layers and database support. GitLab and GitHub precedents and alternatives are recorded in [research](research.md). The [data model](data-model.md) and [contracts](contracts/service-desk.md) define permission boundaries for existing routes as well as new ones. The [quickstart](quickstart.md) covers the feature’s acceptance gates. No unresolved design choices require a separate clarification step.

## Project Structure

| Repository path | Planned responsibility |
| --- | --- |
| `models/unit`, `models/perm/access`, `models/issues`, `models/repo`, proposed `models/desk`, `modelmigration` | Append the optional unit without renumbering units or enabling it in defaults. Store desk data and access predicates. Extend issue, comment and file queries, including bulk queries. |
| proposed `services/desk`, `services/issue`, `services/attachment`, `services/mailer/incoming`, `services/mailer` | Coordinate transactional writes, commands, MIME parsing, customer identity, escalation and audience-specific mail. |
| `modules/setting`, `custom/conf/app.example.ini`, `modules/egress`, `modules/queue` | Operator controls, bounded background image import and delivery. |
| `modules/indexer/issues`, `services/notify`, `services/feed`, `services/webhook`, `services/actions`, `services/audit` | Search and discovery, authorized fan-out, feedback from engineering issues, settings audit. |
| `routers/web`, `routers/api/v1`, `services/forms`, `modules/structs`, `templates`, `web_src`, `options/locale/locale_en-US.json` | Agent queue, settings, public form, portal, dashboard, ordinary issue access and documented REST endpoints. |
| `models/fixtures`, `tests/integration`, `tests/e2e` | Exercise grants, delivery, migration, mail and browser behavior through normal entry points. |

## Implementation sequence

1. **Foundation and containment (FR-010–011, 020–022).** Add schema and shared policy first. Exclude marked records from unsafe reads and counters before enabling creation. Enforce access on ordinary issue routes, list/search results, direct comment and attachment endpoints, timeline previews, dashboard/activity, project and milestone views, exports and queued deliveries. Avoid public caches and object-store redirects for protected bytes. Disabling a desk stops intake and desk mutations while preserving protection and agent access to history.
2. **Intake and workspace (FR-001–010, 012, 018–019).** Factor issue creation and commenting so marker, audience, participants, bindings and delivery intent commit together before mentions or notifications. Reuse issue transitions and assignment/label services after authorization. Compute public quotes within the same request’s ordered conversation. Release image work after intake succeeds.
3. **Portal, form and dashboard (FR-003, 015–017).** Provide address-bound sessions and account-linked history. Funnel both upload flows through request-aware storage and the same intake/reply service. Validate enablement, CSRF, captcha and limits server-side. Scope agent customer-history queries to authorized desks.
4. **Handoff, API and integrations (FR-013–014, 019, 022).** Create the engineering issue and escalation link as one operation. Mirror only committed target events. Publish permission-filtered existing and desk-specific event types. Document routes with Swagger annotations and regenerate using `make generate-swagger`.
5. **Operations and acceptance (FR-020, 023–024).** Audit changes and expose desk-scoped metrics. In the documentation repository add “Setting up Service Desk” for dedicated and public repositories, forwarding and form/portal-only operation, plus the versioned configuration cheat sheet required by `docs/development.md`. Validate upgrade, ordinary issues, email compatibility and all four technical success criteria before release.

The specification targets kickoff January 11, intake and workspace February 8, partner staging February 22, freeze March 15 and GA April 20, 2027. Track the two-release survey and June 2027 migrations separately from implementation acceptance (SC-005).
