# Implementation Plan: Gitea Service Desk

**Feature** `001-service-desk` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Represent a support request as a native Gitea issue with a protected conversation. Agents use existing issue tools in the Desk workspace. Customers use email or an address-scoped portal. Put request authorization, message audience and attachment checks in place before enabling any intake channel. This ordering matters even for a public repository with no agents signed in.

## Technical Context

| Area | Choice |
|---|---|
| Runtime and application | Extend the Gitea server in this checkout. Go 1.27, toolchain go1.27.4, chi, XORM, Go HTML templates and existing TypeScript feature modules. Use existing semantic form and upload components. |
| Persistence | Existing SQLite, PostgreSQL, MySQL and MSSQL support, attachment storage, queues, audit events and mail services. No additional running service beyond the mail infrastructure needed by the chosen intake channels. |
| Scale | One desk per enabled repository, one bot per owner, indexed cross-instance participant lookup and paginated agent queues. Batch permission resolution and apply visibility before totals or limits. |
| Performance | Complete intake without waiting on remote hosts. Default to 20 remote images per message and 5 MiB per image with a ten-second wall-clock budget per fetch. No additional throughput target in the specification. |
| Configuration | Proposed [service_desk] keys ENABLED (false), PORTAL_LINK_LIFETIME (168h), MAX_REMOTE_IMAGES (20), MAX_REMOTE_IMAGE_SIZE (5 MiB, parsed as bytes). New desks default to remote retrieval on and public form off. Outgoing mail is needed for mailbox proof, acknowledgements and updates. Only mail intake requires IMAP. |
| Tests | Go unit tests for routing, permissions, transitions and projection, SQLite-backed integration tests plus migration CI across supported engines, Playwright for distinct browser sessions. Use fixed clocks, controlled HTTP transports and mail sinks. |
| Delivery | Target January 11 kickoff, February 8 intake/workspace, February 22 staging beta, March 15 freeze and April 20, 2027 release. Adoption and design-partner migration require follow-up outside automated tests. |

## Constitution Check

**Before research — pass.** The constitution at `.specify/memory/constitution.md` contains unratified template placeholders and no enforceable project principles. The repository instructions and approved feature scope supply the applicable constraints. Development targets and the backend, frontend, development, refactoring and testing guides were checked. GitHub and GitLab prior art is recorded in [research](research.md).

**After design — pass.** The design keeps router → service → model → module dependencies, uses native storage, introduces additive schema changes, preserves personal reply/unsubscribe routing, and makes protected reads independent of the enable switch. Quickstart scenarios cover each user story and the access boundaries on both repositories. No constitutional exception or unresolved design decision remains.

## Project Structure

### Documentation

| Artifact | Purpose |
|---|---|
| [spec.md](spec.md) | Approved scope and acceptance criteria |
| [research.md](research.md) | Phase 0 integration choices, reasons and alternatives |
| [data-model.md](data-model.md) | Phase 1 records, invariants, lifecycle and retry behavior |
| [contracts/interfaces.md](contracts/interfaces.md) | Web, mail, API, hook and reporting contracts |
| [quickstart.md](quickstart.md) | Local setup, acceptance runs and expected measurements |

### Source code and delivery sequence

1. **Foundation and access (FR-020–022).** Append a non-default desk unit in `models/unit`. Use `models/perm/access` for issue and desk write checks plus explicit selected teams. Configure `modules/setting` and `custom/conf/app.example.ini`. Keep request metadata beside the issue models in `models/issues`, desk configuration in `models/repo`, schema changes in `modelmigration`. Centralize audience-aware orchestration in a proposed `services/desk`. Initialize one owner bot atomically and reject name conflicts. Preserve existing issues and default team permissions on upgrade.
2. **Native issue surfaces and side effects (FR-010–011, FR-018–020, FR-023).** Extend issue query, count, comment, reference and project-card reads and writes. Apply eligibility in repository, global and dashboard lists, API v1 and search. Merge permission-filtered request and ordinary results with stable sort, deduplication and authorized totals. Invalidate old index documents on changes. Restrict direct ID lookups, raw attachments, previews, activity streams, feeds, exports and backlinks. Build a customer projection from public messages, excluding agent metadata. Route events through `services/notify`, mail, UI notifications and webhooks only after privacy metadata commits. Suppress fanout to mentions, automation and default subscribers lacking desk approval.
3. **Email and attachments (FR-001–009, FR-018).** Extend `services/mailer/incoming`, `services/mailer/token`, `services/mailer/sender` and `services/attachment` as described in research. Store normalized participants, envelope references and delivery intents in the creation transaction. Acknowledge committed intake, preserve the preceding public message for quoting and use a durable source key on retry. Apply existing upload count/type/size settings to intake and portal files. Attach bounded image diagnostics to the same message with its audience. Use application-authored diagnostic text capped at 2 KiB. Keep HTML, email and Markdown renderers free of live remote image references.
4. **Agent workspace and handoff (FR-010–014).** Extend `routers/web/repo`, `templates/repo` and `web_src/js/features` for the Desk tab, filters, participant history, explicit public/internal composer and confirmation dialog. Limit the target picker to ID and name of current same-owner repositories with internal Issues enabled. In one scoped service call verify source authority and both repository owners, create missing labels and target issue as bot, and persist the link. Mirror target comments as attributed internal notes and closure/reopening as internal events. Never copy customer files, addresses or notes in the handoff. Recheck command authority at execution and keep target state independent of request state.
5. **Customer and admin surfaces (FR-015–017, FR-021–025).** Register portal routes in `routers/web/web.go` outside repository access middleware. Use purpose-bound customer sessions, protected multipart uploads and `services/context` captcha for the public form. Integrate My requests in `routers/web/user`. Add repository settings, counters, audit and restricted operator logs. Localize new strings only in `options/locale/locale_en-US.json`. Expose desk routes in `routers/api/v1` using DTOs in `modules/structs`. Register Swagger options/responses and regenerate. Publish “Setting up Service Desk” in Gitea's administrator documentation, covering support forwarding, SMTP and IMAP, dedicated support repositories, public code repositories and desk team setup. Include the companion configuration cheat sheet update described in `docs/development.md`.
6. **Release validation.** Use the [quickstart](quickstart.md) against the enabled feature and repeat native issue/mail regression checks with the feature disabled. Exercise signed-in and mailbox principals separately, including newly revoked agents and private target repositories. Run relevant lint, formatting, Swagger and migration checks. Measure SC-005 with a denominator of surveyed existing helpdesk administrators over two releases and confirm partner migrations by June 2027.

## Complexity Tracking

No gate exceptions. The design uses the existing Gitea process, issue index, mail transport, storage and database.
