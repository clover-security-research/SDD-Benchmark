# Implementation Plan: Gitea Service Desk

**Spec Kit feature** `001-service-desk` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Implement Service Desk inside Gitea 1.27. An enabled repository receives support mail or a web form submission as a confidential, indexed issue. Agents work in the Desk tab. Customers use email or a mailbox-scoped portal. A constrained owner bot can hand a reviewed summary to engineering while keeping the support conversation private.

## Technical Context

| Area | Implementation constraint |
|---|---|
| Language and runtime | Go 1.27 (checkout toolchain go1.27.4), Gitea web/API routers, server templates, existing TypeScript and CSS conventions for interactive controls. |
| Dependencies | Reuse XORM, the IMAP/enmime pipeline, instance mailer, Gitea queues, egress policy, attachment service, session and captcha facilities. Use the Go HTML parser for the supported email-to-Markdown subset. |
| Storage and platform | Existing SQLite, PostgreSQL, MySQL and SQL Server installations and configured attachment storage. Support multi-process mail ingestion and queue workers through database uniqueness and transactional claims. |
| Performance and scale | Index per-desk open queues and cross-desk mailbox membership. Page results after applying access predicates. Bound remote image processing to 20 images per message, 5 MiB each, ten seconds per image by default. Workers perform remote I/O outside intake transactions. |
| Testing | Go table tests for routing, identity, transitions and projection, real-database integration tests for permissions, mail, retries and migration, focused Playwright coverage for the two audiences. |
| Deployment | Instance switch off by default, separately enabled per repository. Outbound mail supplies acknowledgements and sign-in. Only email intake requires IMAP. |

## Constitution Check

Before research, inspection of `.specify/memory/constitution.md` found an unratified template with no adopted principles. The applicable constraints are the repository instructions and [feature requirements](spec.md). Initial check passed for planning in the existing stack and checking GitHub and GitLab prior art.

Post-design check passed. The design maps all five stories to validation, uses native issue and attachment storage, isolates customer reads, preserves legacy routing and includes migration, permission and delivery verification. No constitution exception is required.

## Project Structure

| Area | Existing or proposed location |
|---|---|
| Design artifacts | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/service-desk.md), [validation guide](quickstart.md) |
| Persistence and permissions | Existing `models/issues/`, `models/repo/`, `models/unit/`, `models/organization/`, `models/perm/`, `models/audit/`. New desk-specific records under `models/servicedesk/`. Versioned schema work in `modelmigration/`. |
| Coordination | Proposed `services/servicedesk/` calls existing `services/issue/`, `services/attachment/`, `services/mailer/`, `services/notify/` and `services/webhook/`. Keep issue model visibility predicates in a dependency direction usable by ordinary issue queries. |
| Interfaces | `routers/web/`, `routers/api/v1/`, `modules/structs/`, `templates/`, `web_src/`, `options/locale/locale_en-US.json`, `modules/setting/` and `custom/conf/app.example.ini`. |
| Checks | Existing package tests, `models/fixtures/`, `tests/integration/`, `tests/e2e/` and migration fixtures. |

## Implementation sequence

1. **Establish the privacy boundary (FR-010, 011, 019–021).** Add schema defaults preserving ordinary issue behavior, the optional unit, agent predicate and parent-bound file authorization. Update common issue listing, counts, references, activities, searches, exports, API lookups and project cards before introducing any producer. Include feeds, mentions, watcher delivery, hook previews/redelivery and legacy reply tokens. Disallow moving/transferring a desk issue through generic operations that would strip its classification. Keep desk data restricted when a team is removed or a desk is disabled.
2. **Land intake and agent replies together (FR-001–012, 018).** Share a transactional create/append service between email, form, API and portal. Separate persistence from the existing issue service's immediate mention and notify calls; emit after the outer commit. Persist initial visibility before any indexer or subscriber sees a row. Process verified agent commands as independent post-save actions with per-line outcomes. Store a stable reference to the preceding public message when enqueuing customer mail. Deliver to each participant individually, and deduplicate overlapping watcher/participant sends within the same audience.
3. **Expose customer and admin flows (FR-015–017, 020–021).** Add the mailbox session and public-only projection, dashboard verified-address union, multipart form and settings screens. Validate form enablement, captcha and attachment ownership on submit. Let admins configure acknowledgements, agent teams, remote downloads and intake. Deliver the “Setting up Service Desk” guide and config cheat-sheet update through the repository’s companion documentation process. Explain alias forwarding, preserved routing recipient, SMTP, IMAP, portal access and form-only operation.
4. **Connect engineering and integrations (FR-013–014, 022).** Revalidate same owner and native issue capability at execution. Permit only the scoped handoff operation under the bot. Store target issue, labels and link atomically. Mirror committed target events once. Wire REST and webhook contracts to the same application services, including existing issue/comment APIs for desk-only agents.
5. **Instrument and validate (FR-023, SC-001–005).** Aggregate counts and median from committed events per desk, audit settings and restrict diagnostic logs. Execute the [acceptance guide](quickstart.md) on staging by 2027-02-22. Use the privacy and handoff exercises as release gates for freeze on 2027-03-15 and release on 2027-04-20. Track the two-release administrator survey and June pilot migrations with the release owner; these require adoption evidence after deployment.

During implementation run the targeted suites, `make fmt` after Go edits, applicable Go/JS/CSS/template lint targets, and Swagger generation and validation for API changes. Test upgrades on existing databases and confirm that the operator can switch off new intake while historical confidentiality holds.
