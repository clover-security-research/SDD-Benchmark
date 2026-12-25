# Implementation Plan: Policy Acknowledgements

**Branch** `001-policy-acknowledgements` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-23 · [Feature specification](spec.md)

## Summary

Build a workspace policy cycle around fixed published chapters, a changing audience and immutable per-chapter receipts. Share server commands across the responsive app, mailbox verification, manager attendance and MCP. PostgreSQL owns lifecycle and evidence. Workers deliver notifications and assemble protected offline reports.

## Technical Context

- Strict TypeScript 7, Node.js 22.23.5+ on the supported 22 line or compatible package.json engines, Yarn, React 19, MobX, styled-components, Koa, Zod and Sequelize 6.
- PostgreSQL for durable records, Redis for ephemeral verification and existing queues, private file storage for ZIPs. Existing ProseMirror content, WebSockets, fast-csv and email templates. Proposed PDFKit addition described in [research](research.md).
- Cloud and self-hosted web, mobile browsers and MCP. Vitest with collocated tests, real PostgreSQL concurrency checks, Redis, captured mail and manual browser acceptance.
- Support 10,000 distinct recipients and 2,000 attendance rows. Use set-based joins, bulk writes, paginated results, bounded worker batches and streamed archives. Target 90% mobile completion within 60 seconds and zero duplicate counts, unauthorized reports or post-completion reminders.

## Constitution Check

Before research — Pass. The checked-in constitution is an unratified placeholder with no binding gates. Apply AGENTS.md and the specification for repository and feature constraints.

After design — Pass. The design uses typed contracts, server policies, transactional writes, targeted tests, scoped notifications and retention independent of live records. No constitutional exceptions.

## Project Structure

| Location | Responsibility |
|---|---|
| specs/001-policy-acknowledgements/ | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/rpc.md), [validation](quickstart.md) and this plan |
| shared/types/ | Team preference, plan feature, event types and projection interfaces |
| server/migrations/, server/models/, server/policies/ | Additive CLI migrations, associations, retention and abilities |
| server/routes/api/acknowledgements/, server/commands/, server/presenters/ | Thin validated routes, transactional commands and audience-specific projections |
| server/mcp/tools/, server/mcp/index.ts | Tool definitions and registration |
| server/queues/tasks/, server/queues/processors/, server/emails/templates/ | Reconciliation, expiry, delivery, export and cleanup |
| app/models/, app/stores/, app/scenes/, app/components/ | MobX projections, settings, document and mobile experiences |

Keep the feature inside Outline’s existing application and worker processes. Register models, routes, stores, policies and event handlers in their existing indexes. Collocate tests with the affected modules.

## Implementation sequence

### Availability, creation and access (FR-01–07)

Expose the admin-only default-on switch in Settings → Features. Enforce availability in server commands, MCP and workers. Add Request acknowledgement to the document menu for active editors and admins, excluding viewer/guest roles. Preview active published non-template root and optional eligible descendants. Disclose only permitted exclusions. Show live deduplicated audience, default deadline today +14 days, message, typed-name rule and proposed shares. Block Send on missing authority with affected chapters and repair guidance.

Resolve canonical IDs and lock documents in UUID order before request and participant rows where both are needed. Use targeted NO_KEY_UPDATE locks for non-key updates. Revalidate preview, live roles and selections in the transaction. Bulk insert reservations, sources, grants and invitation intents together. Roll back on overlap or failure. Schedule non-fatally after commit with a sweeper for stranded intents. Reconcile group, workspace, sharing and suspension events against live sources. Notify owners of blocked additions or revoked access with a pending list. Never silently reinstate removed rights.

### Reading and recording (FR-08–16)

Add To confirm and responsive chapter banners with requester, message, due date, personal count, next link and “I’ve read and understood”. Present the locked-in review text before assent and replace actions with dated receipts until closure. Use accessible keyboard controls, focus handling and translated UI strings. Use keyed coalesced MobX fetches and narrow observers. Provide a separate signed-out mobile route per contract.

Serialize confirmation against edits, lifecycle and competing methods. Check live access before returning existing receipts, then compare the reviewed version before new inserts. On mismatch require renewed review. Record in person appears for live GroupUser managers of selected groups or any group under Everyone. Intersect active assignment with membership in that same managed group. Disable for personal-name requests. Parse bounded authorized uploads with @fast-csv/parse before writing. Require email header, reject over 2,000 rows, normalize exact case-insensitive matches and validate real local dates through today. Default missing dates to today. Bulk resolve eligible rows and recheck authority under lock. Skip invalid, duplicate, already recorded and ineligible rows without exposing directory membership.

### Delivery and lifecycle (FR-10–12, FR-15–16, FR-19)

Send mandatory invitations on entry and reask. Render latest title, deadline, message, first 600 characters at most of next unfinished text and both actions. Respect inbox and chat preferences separately. Evaluate local calendar slots at −3, 0 and positive multiples of seven days from due date. Recalculate on edits, skip elapsed slots and suppress disabled intervals. Share daily reservations with nudges. At final handoff serialize against completion using the participant lock, check live eligibility and current slot, and suppress stale jobs. Keep provider handoff bounded and prevent replay of uncertain attempts. Close on archive, deletion or expiry even when disabled. Apply [round transitions](data-model.md) for owner controls and withdrawals.

### Evidence and rollout (FR-17–21)

Place Report beside History and expose independent admin workspace history. Use filtered, paginated server projections and invalidate open views on changes. Capture a consistent export manifest and reference snapshots in one database snapshot. Stream version files, CSVs and PDF into private storage. Reauthorize before processing, completion email and download. Send an authenticated application link. Surface failures and retries. Keep sensitive details out of generic events, logs and WebSockets.

Write admin audit events for creation, changes, confirmations by method, briefing recorder, reask, closure, withdrawal and export with actor, timestamp, request and round. Compute starts per active workspace, median elapsed time to first 90% crossing per round, method shares, dispatched reminders per confirmation and exports per closed request using deduplicated events. Track unreached rounds separately. Roll out additive schema and workers before enabling clients. Validate [release checks](quickstart.md) before widening cloud cohorts. Roll back via capability suppression while retaining evidence, cleanup and expiry workers.
