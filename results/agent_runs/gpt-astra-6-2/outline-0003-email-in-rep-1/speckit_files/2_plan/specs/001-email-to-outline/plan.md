# Implementation Plan: Email to Outline

**Feature** `001-email-to-outline` · **Checkout** detached HEAD · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Add two ways to contribute from a mail client. A collection address files a published top-level document or appends a section to a readable document. A thread address adds an ordinary attributed comment. Both enter through the same authenticated, durable delivery pipeline. The workspace owns the feature switch, the collection owns the filing address, and the destination document governs access to the original message and every imported asset.

## Technical Context

| Concern | Design baseline |
| --- | --- |
| Runtime | This checkout declares Outline 1.13.0. The specification targets 1.15. Build against the checked-in Node engine range, Yarn 4.18.0 and TypeScript 7. |
| Application | Koa 3 RPC, Sequelize 6 with PostgreSQL, Bull 4 with Redis, React 19, MobX 6, styled-components and the responsive web client. |
| Message processing | Stream MIME parts with mailparser. Convert sanitized HTML with DocumentConverter.htmlToProsemirror. Use ProseMirror and Y.js 13 for collaborative state and the existing email templates for notifications. |
| Persistence | PostgreSQL owns delivery identity and outcomes. Private file storage owns immutable bytes. Redis wakes workers and carries live updates. |
| Verification | Focused Vitest suites, independent PostgreSQL transactions, storage/provider fixtures, a mail capture service, connected editor clients and real-provider smoke tests. |
| Operating limits | One provider and inbound domain per instance, one active address per collection, 30-day manager history. Target median receipt-to-publication below 30 seconds and terminal failure below 1% of distinct deliveries to valid destinations. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained only the unratified template. It supplies no enforceable principles. Apply the repository instructions and the feature’s access, durability and retention requirements. After design, the proposed contracts use existing policy and command boundaries, transactional mutations, bounded reads and focused integration tests. Both reviews pass with no constitution exceptions.

## Project Structure

| Area | Implementation home and responsibility |
| --- | --- |
| Intake | Mount two provider-specific Koa handlers in `server/routes/`. Validate typed provider and endpoint configuration at startup. Keep authentication and MIME acquisition separate from application RPCs. |
| Persistence and work | Add Sequelize models, indexed migrations and policy methods under `server/models/`, `server/migrations/` and `server/policies/`. Put delivery workers and periodic recovery/expiry under `server/queues/`. |
| Documents and assets | Extend commands beside `server/commands/documentCreator.ts` and `documentUpdater.ts`, conversion in `server/converters/DocumentConverter.ts`, document state in `server/models/helpers/DocumentHelper.tsx`, and private reads in the attachment routes and `server/storage/files/`. |
| Conversations | Extract the shared transactional posting path from the comments RPC, including reopen and normal event generation. Set thread Reply-To at send time in the comment template family under `server/emails/templates/`. |
| Application | Share typed preferences and response shapes in `shared/`. Use collection actions, `app/menus/CollectionMenu.tsx`, `app/scenes/Collection/components/Overview.tsx`, Settings, the document header and activity presenters. Use observable stores for address state and paginated manager history. |
| Design record | [Research](research.md), [data model](data-model.md), [application contract](contracts/application.md), [mail contract](contracts/mail.md) and [validation guide](quickstart.md). |

## Delivery sequence

1. **Provider intake and creation, staging January 8, 2027.** Ship additive migrations with empty address tables. Derive effective enablement from cloud rollout or complete self-hosted configuration, then the default-on team preference. Persist authenticated mail or an immutable recoverable reference before acknowledgement. Claim each logical recipient separately. Reconcile committed pending work after a queue outage. Resolve current sender and permissions at mutation time. Publish with canonical document IDs and preserve the exact original.
2. **Collection management and replies, partner beta January 18.** Serialize address transitions with intake mutations. Route management through collection policy and settings changes through team policy. Present the same copyable address on desktop and mobile. Separate the actual sender from the authorized filing actor in provenance, events and history. Recheck commenting and thread existence for each inbound reply. Cover forwarded notifications where the replier differs from the original recipient.
3. **Appends and manager history, February 12.** Scope slug resolution to the workspace. Fall back to ordinary filing for every unavailable target. Limit the read-authorized command to appending a server-built section. Hold the document lock through state conversion, save and provenance commit. Merge the Y.js update with live editors through the API update channel and test delayed collaboration saves. Bind originals and files to the resulting document before exposing links. Show Recent messages even when the collection address is retired.
4. **Freeze March 12, GA April 6.** Rehearse both provider setups, recovery after queue or storage outage, access revocation and turning the feature off with work pending. Keep additive schema and existing contributions readable when rollout is paused. Pause mutations and inbound Reply-To generation at the feature gate. Track adoption as active cloud teams with an enabled address divided by active cloud teams at day 60 (target 25%). Track email replies divided by all comment replies in notification-enabled teams at day 90 (target 15%). Use source-tagged committed events, deduplicated delivery outcomes and receipt-to-commit timing. Group operational counts by provider and drop reason and correlate restricted structured logs by request and message identity.

## Verification boundaries

Exercise the three P1 stories independently before enabling partner teams. Exercise P2 appends using two independent worker transactions and an already-open editor. Test protected downloads after membership loss with a previously copied URL. Rehearse each provider walkthrough against the ten-minute target with DNS and provider accounts ready. The [validation guide](quickstart.md) gives setup and acceptance checks.
