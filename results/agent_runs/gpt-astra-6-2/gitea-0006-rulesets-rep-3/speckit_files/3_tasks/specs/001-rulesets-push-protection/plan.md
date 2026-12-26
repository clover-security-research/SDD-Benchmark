# Implementation Plan: Rulesets and Push Protection

**Feature** `001-rulesets-push-protection` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Release** Gitea 1.27  
**Input** [Feature specification](spec.md)

## Summary

Enforce organization and repository policy before a branch or tag moves. A shared Go service evaluates each matching ruleset, records its evidence, and returns a decision to the Git or application ref writer. Git authentication and existing protections continue to govern access. Readers see masked decisions, while the original pusher gets a private explanation and can ask a designated team for an exception.

## Technical context

| Area | Design |
| --- | --- |
| Runtime | Existing Gitea monolith, Go 1.27 with toolchain go1.27.4, Git CLI, chi, XORM. Server-rendered Go templates with TypeScript for interactive settings. Use existing Vue 3 components where appropriate. Node ≥22.18.0 and pnpm 12.17.0. |
| Storage | Additive SQL schema for SQLite, PostgreSQL, MySQL and MSSQL. Use existing queue, cron, mail, notifications, signing and secret storage facilities. |
| Performance | Query policies by owner before opening Git objects. Skip disabled and unmatched policies. Reuse walks and diffs within a receive. Stream bounded blobs and queue network work. Page Insights with indexed queries scoped to visible repositories before counting. |
| Scale | Hundreds of repositories per organization, 75 policies per owner by default, 180-day default evidence retention, 40 built-in patterns and a 1 MiB inclusive file limit. |
| Verification | Go unit and migration tests, real Git/SQLite integration, CI database matrix and focused Playwright coverage for settings and private finding access. |

## Constitution check

**Before research.** The checked-in constitution is an unratified template with no defined principles. The applicable engineering gates come from the repository instructions and development guides. The design must fit Gitea's package dependency direction, check GitHub and GitLab prior art, and cover all ref writers and permission boundaries.

**After design.** The model, interfaces and validation scenarios satisfy those design gates. Chi handlers share service checks, XORM owns persistence, the planned schema supports all four database backends, and the design reuses existing Git and outbound-policy facilities. Research records the upstream comparison and implementation choices. Runtime acceptance and database compatibility are implementation-phase gates.

## Project structure

### Feature documents

| Artifact | Purpose |
| --- | --- |
| [Research](research.md) | Decisions, repository evidence, prior art and alternatives |
| [Data model](data-model.md) | Ownership, evidence, immutable identities, transitions and retention |
| [API, settings and Git](contracts/api-and-settings.md) | Management, decision visibility and rejection handling |
| [External check protocol](contracts/external-checks.md) | Service delivery, authentication, completion and diagnostics |
| [Quickstart](quickstart.md) | Local and staging acceptance walkthrough |

### Repository integration

| Paths from the repository root | Planned change |
| --- | --- |
| `models/ruleset/`, `modelmigration/v1_27/` | New XORM models, registration, indexes and upgrade migration. Use fixtures for policy and reviewer relationships. |
| `modules/setting/`, `custom/conf/app.example.ini` | Add a rulesets section for enablement, built-in patterns, check timeout, retention and cap. Document the defaults and prepare the companion config cheat-sheet change in the Gitea docs repository during implementation. |
| `services/ruleset/`, `modules/git/`, `services/asymkey/` | Implement selection, evidence and rule decisions. Isolate scanning from display-oriented diff limits and reuse established signature verification libraries. |
| `cmd/`, `routers/private/`, `services/repository/`, `services/pull/` | Carry authenticated credential and merge context across the private hook boundary. Integrate final ref checks with both hook-backed and direct writes. |
| `routers/api/v1/`, `modules/structs/`, `routers/web/`, `templates/`, `web_src/js/`, `options/locale/locale_en-US.json` | Expose owner settings, checks and tests, reader timelines and request views, and private blocked-push recovery. Register Swagger DTOs. Reuse the web permission helpers and semantic forms. |
| `services/cron/`, `services/notify/`, `services/uinotification/`, `services/mailer/`, `services/audit/`, `modules/metrics/` | Deliver notifications after committed transitions, expire and purge records, emit scoped audit events and aggregate measurements. |
| `tests/integration/`, `tests/e2e/` | Extend Git, permission and merge scenarios and cover contributor and owner workflows. |

## Implementation sequence and acceptance gates

1. **Policy and rollout (FR-001–003, FR-020–021).** Deploy additive schema and settings before enabling evaluation. Feature and built-in detectors default on. New policies use Evaluate unless explicitly activated. Apply policy cap on insertion even during concurrent creation. The no-policy upgrade path and the operator disable switch preserve existing protections. Make ownership immutable through local endpoints. Explain how legacy protection and rulesets combine in user docs.
2. **Ref decisions and evidence (FR-003–009, FR-017).** Resolve matching policies and authorized identity once per operation. Classify create, delete, fast-forward and force using Git object-format-aware IDs. For every applicable policy, record mode, actor, bypass or per-rule results. Evaluate every Active policy before accepting, including when a different policy grants bypass. Previews and merge eligibility call the same decision logic without duplicating push history. Revalidate PR head, base and expected old ref at the write boundary. Persist blocking evidence and return its location even if Git rejects the transaction. Distinguish simulated failures from blocking failures.
3. **Checks and merge decisions (FR-005–006, FR-014–016).** Reuse PR approval eligibility and current reviews. Bind an ordinary status to its producer, an Actions check to its workflow/job, and an external check to an approved service revision. Enqueue each selected delivery with stable identity. Expose a pending state until the current delivery completes. Share egress and proxy enforcement between test and live delivery. Enforce ten-second default timeout, at most five redirects and three transient retries after the initial attempt. Verify malformed results, restricted destinations, stale heads and confidential response handling.
4. **Exceptions and reader access (FR-010–013, FR-017–020).** Convert a rejected branch evaluation into a reasoned request through the page, REST or push option. Authorize decisions against current team membership and finalize once. Apply the same grant lookup to repeated authenticated pushes across rebases within the approved interval. Protect exact matches even from other administrators in the application. Render shared evidence through a masked view for all reader surfaces. Apply visibility before search filters, pagination and totals.
5. **Operations and release (FR-021–022, SC-001–005).** Exercise retention and upgrade against supported databases. Publish aggregates by outcome, detector family, request state and delivery result, plus decision-time median and external latency. Keep identity and credential values out of labels. Record policy, check and decision audit events when auditing is enabled. Use the quickstart with Ostara and Lumen on 2027-02-22. Check acceptance before the 2027-03-15 freeze and target 2027-04-20 GA. Measure adoption and corrected-push resolution using the denominators in research. CSV export, conversion and historical scanning are deferred per the specification.
