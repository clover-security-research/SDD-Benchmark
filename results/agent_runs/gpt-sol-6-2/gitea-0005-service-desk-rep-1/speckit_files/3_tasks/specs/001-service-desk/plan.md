# Implementation Plan — Gitea Service Desk

**Feature branch identifier** `001-service-desk` | **Date** 2026-12-09 | **Spec** [Gitea Service Desk](spec.md)

## Summary

Add opt-in support desks to existing repositories. Email and public web intake create protected issues with shared repository numbering. Agents work them in the Desk tab and can hand off selected information to engineering. Customers follow the public conversation by email or through a mailbox-verified portal.

## Technical Context

| Area | Decision |
|---|---|
| Language and frameworks | Go 1.27 (toolchain 1.27.4), existing Gitea router, XORM, Go HTML templates and TypeScript. Use Vue for interactive components where warranted by the frontend guidelines. |
| Storage | Existing SQLite, PostgreSQL, MySQL and MSSQL support, configured attachment storage, and existing queue infrastructure. |
| Runtime | Existing self-hosted Gitea server and browser clients. Email intake uses existing incoming mail. Web and portal need outgoing SMTP independently. |
| Testing | Go unit and router integration tests, database migration coverage if a migration is required, and focused Playwright coverage. |
| Performance | At least 95% of 20 accepted staging submissions visible within 30 seconds, excluding external delivery. Image fetching and email dispatch run outside the intake transaction. |
| Scope | Five stories and FR-01 through FR-17. One desk per repository. Keep ordinary issue and email behavior compatible. |

## Constitution Check

**Before research** — The constitution is an unfilled template with no ratified principles. Apply the repository instructions, development guides and feature requirements as gates. Reuse existing layers, verify privacy on all output paths and preserve existing issue behavior.

**After design** — Pass. The design stays within the existing application, uses additive storage and scopes privileged operations to the desk. The contracts define access checks for customer and agent paths and restricted egress. Verification includes old-data compatibility, ordinary issue regression, and the visibility matrix on public and private repositories.

## Project Structure

| Repository path | Planned work |
|---|---|
| `models/issues`, `models/unit`, `models/organization`, `models/init.go` | Request metadata, typed conversation visibility, desk permission unit, registration and compatibility with existing teams. Use `models/migrations` when persisted definitions require a migration. |
| `services/issue`, new `services/desk` | Shared issue operations with desk-aware authorization. Desk workflows own intake, participant management, transitions, handoff and delivery. |
| `services/mailer/incoming`, `services/mailer`, `services/attachment` | Mail routing, scoped outbound handling and authorized files. |
| `modules/indexer/issues`, `services/notify`, `services/webhook`, `services/audit`, `routers/web/metrics.go` | Filter discovery and fan-out, record administrative changes and expose restricted operational counts. |
| `routers/web`, `routers/api/v1`, `services/forms`, `services/context` | Repository workspace, settings and public form, instance portal, dashboard and permission-checked API v1. |
| `templates`, `web_src`, `options/locale/locale_en-US.json` | Existing page layout, editors, uploads and translated labels. |
| `modules/setting`, `custom/conf`, `docs` | Instance defaults, example configuration and operator instructions. |
| `tests/integration`, `tests/e2e` | Targeted cross-surface and browser verification. |

## Implementation Sequence

1. **Protected issue foundation (FR-13–16).** Add a desk unit and persisted request classification. Inventory both ID and list queries, counts, renderers, reference resolution, repository/project permissions, attachment endpoints, feeds, notices and event producers. Default generic queries to ordinary issues and opt in only at desk-aware call sites. Apply access checks before pagination, counts, serialization or indexing. Backstop attachment delivery at the object lookup. Keep desk documents out of generic external search indexes and use permission-filtered desk search. Deliver privacy tests with the foundation, before accepting intake.
2. **Email intake and agent workspace (FR-01–07, FR-12).** Reuse the incoming mailbox dispatcher, issue services, attachment policy and editable issue metadata. Commit request/reply, participants, receipt and delivery intents together. Send notifications after commit and fetch images asynchronously. Add queue filters, note/reply mode and action execution after comment save. Keep author attribution separate from caller authorization.
3. **Escalation and inbound engineering events (FR-07–09, FR-13).** Validate the target at submit time. Create target issue, mapped labels and desk link in one transaction using a narrowly scoped internal operation. Send post-commit notifications and mirror target events idempotently. Present the proposed engineering payload before submission.
4. **Portal, form and dashboard (FR-10–11).** Use mailbox-scoped sessions and single-use links with current participant checks. Reuse the intake service and configured captcha for the form. Resolve dashboard access against current verified account addresses.
5. **Integration and operations (FR-12–17).** Document API v1 fields and event visibility, generate Swagger, include admin setup for forwarding, and record audit, restricted debug and per-desk metrics. Run the compatibility and staging scenarios in the quickstart.

## Design Artifacts

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)

## Complexity Tracking

No constitution exceptions.
