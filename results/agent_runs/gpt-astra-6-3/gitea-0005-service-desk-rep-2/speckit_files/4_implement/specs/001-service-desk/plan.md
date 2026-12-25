# Implementation Plan: Gitea Service Desk

**Branch** `001-service-desk` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Service Desk](spec.md)

**Input** [Feature specification](spec.md)

## Summary

Create marked issues through a shared email and form service. Keep issue tooling for agents and expose a separate, address-scoped public conversation to participants. Establish access checks before enabling intake. Deliver customer mail, media retrieval and engineering updates from committed records.

## Technical Context

| Area | Decision |
|---|---|
| Language/version | Go 1.27, toolchain go1.27.4 per go.mod, Go templates, TypeScript and CSS |
| Primary dependencies | Existing Gitea web and API v1 routers, XORM, enmime, mailer, queue, notification and webhook services. Use Go HTML parsing for a bounded Markdown conversion of mail text, links, lists, quotes and images |
| Storage | Existing SQLite, MySQL, PostgreSQL and SQL Server support, configured attachment storage |
| Testing | Go unit and migration tests, tests/integration, Vitest for interactive logic and Playwright in tests/e2e |
| Target platform | Existing self-hosted Gitea server, browsers, SMTP and optional incoming mailbox |
| Project type | Monolithic web application with REST, webhooks and background workers |
| Performance | Paginate authorized results before loading details. No remote fetch on intake path. Limit each fetch to 10 seconds, default 20 images at 5 MiB per message image |
| Constraints | Default off. Preserve ordinary issue, reply and unsubscribe behavior. Revocation applies to reads and pending deliveries |
| Scale/scope | One desk per repository, one bot per owner, cross-desk portal. Validate 20 threaded conversations and two ten-person trials per spec. No SLA automation |

## Constitution Check

**Before research — pass.** The constitution contains placeholders only. No ratified gates apply. Repository instructions require prior art, existing conventions and focused tests. The [research record](research.md) documents both product comparisons and local integration choices.

**After design — pass.** The [model](data-model.md) preserves ordinary defaults. The [interfaces](contracts/interfaces.md) define separate agent, participant and integration permissions. The [validation guide](quickstart.md) covers disclosure, revocation, upgrades and mail regressions. No unresolved decisions or exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md
```

### Source Code (repository root)

```text
modules/setting/                  instance limits and switches
custom/conf/app.example.ini       documented defaults
models/{unit,perm/access,issues,desk}/  grants, query filters and desk records
modelmigration/                   additive schema upgrade
services/{desk,issue,mailer,notify,webhook}/  workflow and delivery
modules/indexer/issues/           exclude protected records
routers/{web,api/v1}/             page and integration routes
templates/{repo,desk,mail}/       staff, portal and customer messages
web_src/js/features/              form and composer behavior
options/locale/locale_en-US.json  user-facing strings
tests/{integration,e2e}/          cross-surface validation
```

**Structure decision** — Add desk model and service packages within Gitea. Keep permission predicates below services so issue queries can use them without importing workflow code. Keep external side effects outside transactions.

### Integration sequence

1. **Isolation and administration (FR-001–002, 017, 019).** Append TypeServiceDesk after TypeActions, omit from public and default grants, and distinguish explicit team writes from unit fallback. Use repository-scoped team assignments, including for private desk-only navigation. Check issue write or explicit desk write on each operation. Restrict configuration to repository admins. Preserve grants on disable. Add settings and audit writes atomically.
2. **Issue boundary (FR-004, 010–011, 017).** Set the marker in services/issue/creation.go before any indexing or notification. Filter issue_search, issue_stats, issue_xref and issue_project, feeds, timelines, exports and API lookups before counts or snippets. Merge authorized SQL matches with ordinary indexed results by stable sort and ID before pagination. Guard comment, status, assignment and file services including raw storage redirects. Suppress unrestricted activity, mentions, Actions and webhook fanout. Route desk-only edits through constrained operations. Keep ordinary issue permissions unchanged.
3. **Intake and conversation (FR-003–009, 015–016).** Share validation, account proof, participant normalization and attachment staging across channels. Reuse incoming reply extraction and mail_issue_common.go sender conventions. Commit message and delivery work together. Retry by stable work ID and clean abandoned uploads. Resolve remote images in workers using the contract. Build portal sessions independently of account login. Add My requests using current verified account addresses.
4. **Agent workflow and engineering (FR-010–014).** Build Desk queue and explicit audience composer. Persist the comment first, then execute authorized commands in order with private results. Let services/issue perform target creation under a scoped owner-bot operation. Record link and issue together before notifications. Consume target comment and state events once through services/notify, excluding mirrored records to prevent loops.
5. **Integrations and rollout (FR-018–019).** Register API routes and Swagger schemas, gate event destinations and expose scoped reports. Add “Setting up Service Desk” covering SMTP, forwarding, incoming pattern, form-only operation and disablement. Prepare the companion configuration cheat-sheet update in the Gitea docs repository per docs/development.md. Roll out behind the instance switch after upgrade and privacy tests. Disable intake for rollback and retain schema and reader guards. Never run an older unguarded binary against populated desks.

## Complexity Tracking

No constitutional violations.
