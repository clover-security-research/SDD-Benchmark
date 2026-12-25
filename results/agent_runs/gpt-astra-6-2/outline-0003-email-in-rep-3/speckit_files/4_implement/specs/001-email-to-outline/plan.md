# Implementation Plan: Email to Outline

**Feature** `001-email-to-outline` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

A provider delivers mail once per envelope recipient. Outline authenticates the delivery, saves a durable receipt and processes it in a worker. Collection addresses publish pages or append sections. Thread addresses create replies. The authenticated sender, the actor permitted to file, and the reader requesting a result can be three different people. Check their permissions separately.

## Technical Context

| Area | Decision |
| --- | --- |
| Language and runtime | Use the checkout’s TypeScript 7, supported Node.js engines in `package.json`, and Yarn lockfile. |
| Server and storage | Koa RPC, Sequelize 6/PostgreSQL for authoritative state, private file storage for MIME and assets, Bull/Redis for dispatch, cron for recovery and retention. |
| Editing and mail | Use mailparser, the server’s HTML-to-ProseMirror converter, Y.js, existing notification templates and outbound mailer. |
| Client | React 19, MobX, React Router, styled-components and the existing responsive collection, document and settings scenes. |
| Verification | Collocated Vitest suites against PostgreSQL and Redis, a local mail sink, controlled provider fixtures, real provider staging deliveries, and mobile acceptance runs. |
| Scope and performance | One selected inbound service per deployment, many workspaces per instance. Process once per message and envelope address, stream bounded reads, measure median arrival-to-publish below 30 seconds and terminal failures below 1% of valid-address deliveries. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained an unratified template with no operative project principles. The binding repository instructions and FR-001–017 govern the design. After design, the authorization, migration, transaction, editor, event and test decisions below satisfy those instructions. The email-only permission to contribute to visible read-only pages is explicitly required by FR-004/008. Ordinary editing policies retain their current semantics.

## Project Structure

| Location | Integration |
| --- | --- |
| `server/routes/`, `server/routes/api/`, `server/env.ts` | Provider-specific callbacks with bounded parsing and operator configuration, authenticated collection and original-message endpoints with schema validation. |
| `server/models/`, `server/migrations/`, `server/policies/`, `server/presenters/` | Receipt identity and lifecycle, address rotation, contribution provenance, per-reader access and presentation. |
| `server/commands/`, `server/converters/`, `server/models/helpers/`, `server/storage/files/` | File or append with a canonical document ID, convert mail, retain originals and enforce access to every derived resource. |
| `server/queues/tasks/`, `server/queues/processors/`, `server/emails/templates/` | Dispatch, retry, retention, ordinary subscriber and websocket processing, thread Reply-To and filing confirmations. |
| `shared/types/`, `shared/editor/`, `app/models/`, `app/stores/` | Typed feature preferences, attribution, stable references and client response models. |
| `app/menus/CollectionMenu.tsx`, `app/scenes/Collection/`, `app/scenes/Document/`, `app/scenes/Settings/` | Copy/manage address, Overview footer, paginated Recent messages, contribution header/original, activity/history and workspace setting. |

Planning outputs are [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and the [validation guide](quickstart.md).

## Implementation sequence and acceptance boundaries

1. **Establish receipt and ownership (FR-001–004, 012–016).** Deploy additive migrations before enabling workers. Gate cloud workspaces by entitlement and workspace preference, self-hosts by valid operator configuration and preference. Issue a random ten-character token, keep the rendered slug stable through collection renames, and retire an address atomically on rotation/removal. Authenticate the provider before storage or dispatch. Store the complete envelope recipient including any suffix. Resolve the recipient workspace before exact mailbox lookup. Recheck the active address, owner, feature and relevant permissions in the filing transaction. Redelivery, reordering and a worker restart must converge on the same receipt.
2. **Publish and confirm (FR-004–007, 009, 017).** Stream MIME parts into bounded private staging. Use the HTML import pipeline for visible structure and preserve paragraph boundaries in plain text. Preserve exact MIME bytes separately from the safe mobile preview. Rewrite accepted CID and linked images to page-authorized resources. Append eligible files in order. Treat file omissions as facts to report to the sender. Publish through the normal document command and persist provenance, activity and a unique confirmation intent in the same transaction. Use current account email and reauthorize page details at send time.
3. **Manage and inspect (FR-001/002, 007, 012, 016/017).** Share collection policy results between menu and Overview. Keep managerial details in a separately authorized, paginated response. Display the actual sender in the document header, revision history, activity and comments, including when the actor differs. Authorize each original, copied image, file and log link against its current page, including after a move or membership change.
4. **Reply (FR-010/011).** Resolve new-comment, reply and individual/group comment-mention notifications to the root thread. Add its stable Reply-To at send time only when enabled. Keep existing threading headers. Under a transaction lock, authorize the matched sender, strip signatures and quoted content, and reopen only with a nonempty accepted reply. Use the normal comment event and notification path exactly once.
5. **Append (FR-008/009).** Resolve the URL ID or full slug through the sender’s scoped lookup. Require active same-workspace visibility. Preserve delegation provenance and revalidate the enabling manager’s ability to file for a viewer. For an unavailable target, run the ordinary collection create path with identical externally visible behavior across failure causes. For an available target, serialize updates against the destination before deriving the section or preceding paragraph. Persist the Y.js edit and publish the normal live update after commit. Keep each original tied to its own contribution.
6. **Operate and roll out (FR-012–017).** Deploy workers that accept the versioned receipt-ID payload before enabling ingress. Use structured correlation by provider request ID and Message-ID, low-cardinality metrics by provider/outcome/drop reason, and no subject/body or credential in routine logs. Stage both providers by 8 January 2027, release capture/management/replies to design partners on 18 January, add appends/history on 12 February, freeze on 12 March and target GA on 6 April. Roll back exposure with the feature/config gate, retain committed contributions and drain outstanding receipts through current gate checks.

## Measuring release outcomes

Track enabled-address workspaces divided by active cloud workspaces at day 60 (target 25%). At day 90 compare email-origin comment replies with all replies in notification-enabled workspaces (target 15%). Use provider arrival and publication timestamps for median latency. Report Failed separately from intentional drops, deduplicating provider retries in rates. Time both operator walkthroughs from satisfied prerequisites to first filed mail (under ten minutes), then run both phone-only sender flows with a colleague verifying attribution.
