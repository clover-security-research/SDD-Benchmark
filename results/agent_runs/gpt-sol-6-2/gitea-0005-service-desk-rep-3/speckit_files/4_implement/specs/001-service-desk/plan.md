# Implementation Plan for Gitea Service Desk

**Feature branch identifier** `001-service-desk` (detached checkout at `23836eb610`)  
**Date** 2026-12-09  
**Specification** [spec.md](spec.md)

## Summary

Add account-free email and web intake, an agent queue, an email-authenticated customer portal, and same-owner engineering escalation to Gitea. Store each request as a repository issue with a persistent desk association and enforce request and comment visibility across all issue consumers. Preserve the ordinary issue workflow and signed mail token formats.

## Technical Context

| Area | Design |
|---|---|
| Languages and runtime | Go 1.27 per `go.mod`, Go HTML templates, TypeScript and Vue 3 where interactive controls warrant them, pnpm 12.17.0 per `package.json` |
| Dependencies | Existing chi routing, XORM, MIME processing, mailer, queue, rendering, CAPTCHA, session and storage services |
| Storage | Existing SQLite, MySQL, PostgreSQL and MSSQL backends, plus configured issue attachment storage |
| Testing | Go unit and integration tests, migration tests, Playwright, Vitest for any isolated client logic |
| Platform | Self-hosted Gitea server and supported browsers with SMTP for customer delivery and incoming mail only for email intake |
| Performance | Page queue and portal queries by indexed keys with stable tie-breakers. Commit intake independently of external image fetches. Defaults are 20 images, 5 MB per image and 10 seconds per fetch. Apply the release trial targets in SC-001 through SC-004. |
| Scope | Repository-scoped desk settings with an instance-wide default-off gate. One active escalation per request. No extra service, search engine or customer account store. |

## Constitution Check

**Before research** — The constitution contains template placeholders only. The applicable gates are the supplied repository instructions and development guides. Plan within the existing package boundaries, settings, database and test infrastructure.

**After design** — Pass. The design keeps routes thin and shares business rules across channels. The persistent request marker prevents disabled desks from falling back to ordinary issue visibility. Schema changes follow `modelmigration/` conventions and retain ordinary issue defaults. Validation covers upgrade compatibility, filtered data paths and actual mail and browser behavior. No constitution exception is needed.

## Project Structure

```text
specs/001-service-desk/
  spec.md
  plan.md
  research.md
  data-model.md
  quickstart.md
  contracts/interfaces.md
models/{issues,repo,unit,perm}/
modelmigration/
modules/{setting,structs,indexer}/
services/{issue,mailer,attachment,notify,webhook}/
routers/{web,api/v1}/
templates/
web_src/
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/{integration,e2e}/
```

Add focused desk models and orchestration under `models/servicedesk` and `services/servicedesk`. Place the common visibility primitives at the issue/model layer so ordinary issue services can apply them without importing desk orchestration. Use typed inputs and post-commit events for issue lifecycle callbacks to keep imports acyclic.

## Design and delivery order

1. **Storage and confidentiality (FR-001, FR-007, FR-016–017).** Add settings, the repository unit and migrations. Make request creation and its confidentiality marker atomic. Enforce agent or participant authorization before fetching or serializing restricted objects. Apply authorization before list pagination, totals, search snippets, project cards and exports. Filter references, activity feeds, attachment UUID routes, ordinary issue mutation routes, mail, watches and webhook destinations. Keep desk data out of unscoped indexing and federated or outbound integration paths unless a desk-aware authorization rule exists. Validate this boundary before enabling intake.
2. **Intake and delivery (FR-002–006, FR-014–015).** Share normalization, attachment validation and issue creation across email and forms. Dispatch desk recipients before legacy signed-token decoding. Commit request or comment, accepted message ID and delivery intents consistently. Persist outbound identifiers for threading. Queue bounded remote-image work and recipient-specific mail after commit. Use public-only projections for customer replies and quoted context.
3. **Agent workflow and customer access (FR-007–009, FR-012–015).** Add settings, queue filters, assignment, labels, state, reply visibility and authorized post-save commands. Add address-scoped portal sessions and dashboard history. Clear waiting and reopen closed requests on accepted participant replies. Test each path with a desk-unit-only agent and customer with no account.
4. **Engineering and integrations (FR-010–011, FR-016).** Scope bot creation privileges to eligible targets at execution time. Publish only approved handoff content. Mirror engineering events as internal notes and derive current engineering state from the linked issue. Expose the desk API and authorized events with generated Swagger and existing token scope conventions.
5. **Operations and release (FR-018–019).** Add authorized per-desk metrics, audit settings changes and protect intake diagnostics. Document mailbox forwarding, settings and portal use. Run migration and access-matrix coverage and the release trials in the quickstart. Track SC-005 with release telemetry or admin surveys after rollout.

## Validation gates

Use targeted Go tests for routing, permission predicates, claims and transitions. Use SQLite integration fixtures for committed state, scoped API results, mail and hooks. Run the migration test against an existing schema and cover portable uniqueness and transactional behavior on supported database backends. Use a browser scenario for intake, portal use and desk-only escalation. Run `make fmt`, `make lint-go`, `make lint-templates` and any applicable frontend lint targets during implementation. Regenerate and validate Swagger after API edits.
