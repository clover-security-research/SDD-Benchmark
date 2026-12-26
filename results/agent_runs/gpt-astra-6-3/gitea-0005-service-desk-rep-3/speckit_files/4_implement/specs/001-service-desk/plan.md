# Implementation Plan: Gitea Service Desk

**Branch** — Spec Kit reports `001-service-desk`. Git is detached at `23836eb610`.  
**Date** — 2026-12-25  
**Input** — [Feature specification](spec.md), Gitea 1.27, target 2027-04-20

## Summary

Represent each request as a confidential issue from its first write. Share issue machinery with agents and expose a separate public conversation to verified participants. Establish access controls before enabling intake, then connect mail, web, engineering handoff and reporting to the same transitions.

## Technical Context

| Area | Choice |
|---|---|
| Language/version | Go 1.27, toolchain go1.27.4, Go templates, existing TypeScript and CSS where needed |
| Primary dependencies | chi, XORM, enmime, Gitea mailer, queue, attachment storage and notification services |
| Storage | SQLite, MySQL, PostgreSQL, MSSQL and configured attachment backend |
| Testing | Go unit and migration tests, integration fixtures, Playwright, Vitest for client logic |
| Target platform and project type | Existing self-hosted Gitea web application, REST v1 and background workers |
| Performance goals | Indexed, paginated queues and histories. No download wait on intake. Default 20 images per message, 5 MiB each, 10 seconds each |
| Constraints | Disabled by default. No broader repository privileges, private content disclosure or automatic waiting timeout |
| Scale/scope | One desk per repository, owner-wide bot, cross-desk customers, six stories on dedicated and public desks. No throughput target specified |

## Constitution Check

Before research — pass. The constitution contains unratified placeholders only. Apply repository instructions and FR-001–020. Prior art and implementation choices are recorded in [research](research.md).

After design — pass. The design uses existing layers, additive migrations and opt-in controls. [Data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md) cover access, failure recovery and acceptance. Implementation and runtime verification remain future work.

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
modules/{setting,structs,queue,indexer/issues}     configuration, API types, workers, search
models/{unit,perm/access,issues,desk}             permissions, issue predicates, new desk records
modelmigration/                                  additive schema upgrades
services/{desk,issue,attachment,mailer/incoming}  new orchestration and existing adapters
services/{notify,webhook}                        delivery policy and engineering events
routers/{web,api/v1}                             routes and authorization
templates/{repo,user,mail}                       agent, customer and email views
web_src/                                         progressive enhancements
options/locale/locale_en-US.json                  English strings
custom/conf/app.example.ini                       operator defaults
tests/{integration,e2e}                           cross-channel and browser scenarios
```

**Structure decision** — Keep policy inputs and SQL predicates below services. Put orchestration in services/desk and use existing notification interfaces for callbacks to avoid import cycles. Keep routers thin.

## Implementation sequence

1. **Administration and confidentiality (US6, US2)**. Migrate before enabling. Append TypeServiceDesk outside public and default team units. Resolve issue write or explicit desk write, including selected team grants, without raising repository-wide access. Allow a desk-only route even where normal issue middleware refuses entry. Check current membership on every operation. Invalidate permission caches on grant changes. Preserve flags and restrictions through disablement, reindexing and restore. Block moving or converting marked issues through paths that discard protection.
2. **Issue integration (US2)**. Guard web issue_view.go, API getRepoIssueByIndexForDoer, comment parents and ServeAttachment before redirects. Apply actor predicates in models/issues/issue_search.go, issue_stats.go, issue_project.go and issue_xref.go before totals or pagination. Keep desk rows out of shared indexes, merge authorized SQL hits by ID before sorting and paging. Scope milestone, project, label and dashboard counts likewise. Suppress unauthorized references, feeds, previews, exports, activity and mentions. Require an explicit visibility choice on comment creation. Apply the same policy to normal issue mutations and attachments. Use protected file streaming with private cache controls.
3. **Intake and replies (US1–3)**. Normalize email and form input into one transaction using issue creation with the marker already set. Bind files, participants and delivery intents before commit. Avoid ordinary author-driven side effects for attributed customer text. Deliver separately to participants and eligible watchers. Run actions after comment commit. Process image jobs and retries from durable records. See [interfaces](contracts/interfaces.md).
4. **Customer access (US4)**. Use dedicated address-scoped portal routes independent of repository browsing. Reuse the participant query for signed-in My requests and restrict agent customer history to authorized desks. Render only public messages and authorized files with no private timeline metadata.
5. **Engineering and operations (US5, US6)**. Provide a same-owner destination picker limited to issue-capable targets. Use a narrow bot operation for issue and label creation. Mirror through services/notify after commit. Gate webhooks and watcher delivery again at dispatch. Expose aggregate metrics through existing operator instrumentation and restrict audit and debug output. Document forwarding, portal-only operation and settings in the example configuration and companion Gitea documentation cheat sheet with matching text.

## Complexity Tracking

No constitutional exceptions. The extra records support confidentiality, idempotency and independent delivery retries.
