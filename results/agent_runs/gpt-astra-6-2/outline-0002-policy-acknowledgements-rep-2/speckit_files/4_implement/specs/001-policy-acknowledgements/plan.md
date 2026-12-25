# Implementation Plan: Policy Acknowledgements

**Feature** `001-policy-acknowledgements` · **Date** 2026-12-23 · **Checkout** detached at `a172a1775` · [Specification](spec.md)

## Summary

Implement a request as a series of numbered rounds. Each round fixes the list of documents, tracks who qualifies and records exactly which text each person confirmed. PostgreSQL enforces the first response across app, email, MCP and briefing submissions. Outline’s ordinary sharing controls determine who can read the policy. Separate presenters determine who can see individual responses. Preserve the evidence independently of editable documents, workspace membership and short-lived download files.

## Technical Context

| Area | Implementation baseline |
| --- | --- |
| Language and platform | Strict TypeScript 7, Node 26 as selected by `.nvmrc`, Yarn 4.18. Responsive React 19 client, including a signed-out mobile route. |
| Application | Koa 3 RPC with schema validation, cancan policies, Sequelize 6, PostgreSQL, Redis and Bull 4. MobX 6, React Router, styled-components, shared ProseMirror content and existing WebSocket service. |
| Storage | Relational roster, evidence and delivery records. Private configured file storage for generated ZIPs. Short-lived mailbox challenges and request-path limits in ephemeral Redis. |
| Scale and latency | 1–10,000 distinct people at launch, up to 2,000 data rows per sheet. Page rosters and stream exports. Benchmark launch, counts, concurrent confirmations and queue drain at the limits. Target a standard signed-out email confirmation within one minute. |
| Constraints | Seven-year retained evidence, tenant isolation, deliberate consent, calendar-day reminders, support for community self-hosting, staged cloud release. No external signature service. |
| Verification | Collocated Vitest 4 suites, real PostgreSQL transactions and Redis for concurrency, mocked mail and file storage for deterministic delivery tests, desktop and signed-out phone walkthroughs. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contains an unratified template with no project-specific gates. Repository instructions govern this design. Post-design review passes the applicable gates: transactional multi-model writes, server-side permissions, canonical UUIDs after slug lookup, coalesced MobX reads, collocated tests, and durable post-commit work. The design adds feature documents only under `specs/`. No exception is required.

## Project Structure

| Repository path | Planned responsibility |
| --- | --- |
| `shared/types/`, `shared/utils/PlanHelper.ts` | Method/status enums, plan feature and workspace preference. |
| `server/migrations/`, `server/models/` | Additive Sequelize migration and constraints, durable roster, evidence and delivery ledger. |
| `server/commands/`, `server/policies/`, `server/presenters/` | Atomic launch, admission, confirmation, lifecycle and export authorization. Audience-specific response shapes. |
| `server/routes/api/`, `server/routes/`, `server/mcp/tools/` | Authenticated RPC, scoped email flow and self-service MCP operations. |
| `server/queues/processors/`, `server/queues/tasks/`, `server/emails/templates/`, `server/storage/` | Membership reconciliation, live invalidations, reminders, lifecycle sweep, transactional mail, private evidence exports. |
| `app/routes/`, `app/scenes/Document/`, `app/scenes/Settings/`, `app/components/` | Document request dialog, banner and Report beside History, To confirm navigation, email review, workspace settings and historical access. |
| `app/models/`, `app/stores/` | Paginated assignments, counts and viewer-specific report state. Clear on workspace/account change. |

Feature design artifacts are [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

## Integration sequence

1. **Foundation and launch (FR-001–004, FR-016).** Deploy additive tables first. Gate active commands, processors, mail and client surfaces with the same workspace capability. Resolve the pack, distinct audience and missing grants in preview. Recompute them at send time. If the displayed shares or scope changed, return a fresh preview before writing. Commit ordinary view grants, round, roster, audit event and delivery intents together. Reconcile subsequent changes by source.
2. **Review and evidence (FR-005–007).** Implement a single review/confirm command pair before connecting the document banner, To confirm, mobile email route and MCP. Present a fixed server-issued snapshot for review. If collaborative edits have moved beyond the persisted snapshot, require explicit review of the persisted text. Return the winning receipt from competing submissions after checking identity and visibility.
3. **Delivery and briefing (FR-008–010).** Fan out durable invitations after commit. Use one reminder ledger for scheduler and nudge. Check active round, access, assignment, deadline and workspace setting at the last delivery boundary. Validate whole-sheet size and format before any briefing writes. Reauthorize each row and chosen document through the same command as the picker.
4. **Lifecycle, reports and export (FR-011–015).** Serialize reissue, close, withdrawal, membership change and confirmation against round state. Stop active use when the root is archived or deleted, capture reference text before destruction, and keep admin history reachable by request ID. Page/filter named reports on the server. Generate the selected round’s offline archive asynchronously from a consistent export snapshot and authorize each download.
5. **Rollout and measurement (FR-016–017).** Validate eligible self-host and cloud workspaces, then enable the cloud design-partner cohort. Compare normalized workspace activity, round completion times, method mix, reminder volume and exports with the success criteria. Verify that disabling the feature mid-cycle suppresses active work immediately. Re-enable only current obligations. Track beta on February 18, freeze on March 12 and GA on April 6, 2027 against the acceptance checks in the validation guide.
