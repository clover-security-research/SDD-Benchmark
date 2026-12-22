# Implementation plan for Email to Outline

**Feature** `001-email-to-outline` | **Checkout** Detached HEAD | **Date** 2026-12-09  
**Specification** [Email to Outline](spec.md)

## Summary

Add authenticated inbound email to Outline for published collection filing, append-only updates to readable pages and replies to existing comment threads. Use PostgreSQL for durable delivery and provenance, existing Bull workers for processing and the existing document, comment, notification and attachment infrastructure for effects. Expose management through collection and workspace settings.

## Technical context

| Area | Design |
|---|---|
| Language and platform | TypeScript, repository-supported Node.js 22, 24 or 26, Koa, React, MobX and styled-components. Cloud and self-hosted server deployments with desktop and mobile browsers. |
| Dependencies and storage | Sequelize/PostgreSQL, Bull/Redis, existing private attachment object storage, mailparser, AWS SDK storage client and Nodemailer. Add provider client support only where the existing stack needs it. |
| Tests | Collocated Vitest unit, server integration and browser-facing tests with provider fixtures and PostgreSQL/Redis test services. |
| Performance | Median successful new-page latency under 30 seconds. Measure from provider receipt to committed publication. Bound intake, parsing, remote fetches and worker concurrency. |
| Scope | One configured provider per deployment, a workspace availability gate, one active address per collection, 30-day delivery history and durable originals. Existing documents require no backfill. |
| Rollout | January 18 beta for filing, replies and collection setup. February 12 for append and delivery logs, March 12 freeze and April 6 GA. Instrument adoption and reply share for the 60- and 90-day targets. |

## Constitution check

The constitution is an unfilled template. Before research, the operative gates were the repository's TypeScript and framework conventions, Koa validation and policies, transactional writes, scoped storage, collaboration safety and collocated verification. The plan artifacts are scoped to the requested Spec Kit workflow.

Post-design review passes those gates. Inbound routes authenticate the configured provider and independently verify mailbox authority. The design applies current write-time policy, document access at file delivery, bounded parsing and retrieval, canonical IDs, append locking, transactional effects and recoverable background dispatch. New surfaces fit existing application and server layers.

## Project structure

| Existing path | Planned work |
|---|---|
| `server/routes/api/`, `server/env.ts` | Provider ingress with route-specific body limits, collection RPC schemas and instance configuration. |
| `server/models/`, `server/migrations/`, `server/policies/`, `server/presenters/` | Address, delivery, provenance, outbox and replay records. Extend collection presentation, management policy and current document authorization for email attachments. |
| `server/commands/`, `server/converters/`, `server/models/helpers/` | Reuse documentCreator, DocumentConverter and HTML import behavior. Add narrow collaborative append and thread-reply commands. |
| `server/queues/tasks/`, `server/queues/processors/`, `server/emails/templates/` | Process inbox and confirmation jobs, prune diagnostics via scheduled cleanup, and extend comment, reply and mention templates with a gated Reply-To. |
| `app/menus/CollectionMenu.tsx`, `app/scenes/Collection/`, `app/scenes/Document/`, `app/routes/settings.tsx`, `app/stores/`, `shared/types/` | Collection copy and management surfaces, current settings with AI still reachable, page origin and originals, and typed state for workspace and collection APIs. |
| `docs/SERVICES.md` | Extend existing operator documentation with SES and Mailgun setup, approved sender paths and verification procedures. |

## Design sequence

1. Add typed instance configuration and central availability logic for provider, domain, cloud rollout and workspace setting. Use the same gate at management/presentation, final intake commit and notification send. Persist lifecycle events with authenticated collection management operations.
2. Authenticate provider requests before triggering side effects or credentialed retrieval. Persist bounded input and the receipt for durable acceptance, then dispatch and reconcile through existing workers. Resolve routes and verify the sender's outer From against an active account with independent mailbox authority. Use row-level serialization for terminal effect commits and ensure retired addresses can still generate private delivery diagnostics.
3. Convert raw MIME with limits before materialization. Reuse DocumentConverter and ProseMirror helpers. Stage private files, rewrite CID and accepted remote images to stable authorized attachment references, and publish a top-level document through normal create/publish policy checks. If the sender only has read access, verify the enabling manager can still create and publish. Preserve the exact decoded subject or use “Untitled email” when blank. Expose email sender and actor metadata on the page and its activity and revisions.
4. Resolve append targets by canonical URL ID within the workspace. Recheck intake and current target read permission and fall back to ordinary filing when needed. For an eligible target, read collaborative state under a document row lock held through save. Apply the dated section through DocumentHelper.applyToState and normalize the trailing node. Derive the excerpt from the immediately preceding top-level paragraph under that lock. Serialize permissions and lifecycle checks that can race with pending commits, using a consistent lock order.
5. Bind originals and copied files to the destination document and deliver through document-authorized private streaming, including preview ranges. Store resulting page, revision and provenance in one transaction and schedule confirmation after commit.
6. Reuse existing comment creation and event behavior. Parse fresh reply content before altering a root, then lock the root, recheck document commenting permission and commit reply plus reopening atomically. Preserve notification threading and subscriptions. Evaluate Reply-To availability when each notification sends.
7. Expose recent delivery diagnostics and emit bounded-cardinality provider/outcome metrics, receipt-to-publication timing, and top drop reasons. Correlate logs with provider request and message IDs, without logging content or credentials. Track the share of active cloud workspaces with enabled addresses and email-origin replies in workspaces with notifications enabled.

## Transport constraints

Honor provider and SMTP address limits. Use a compact signed thread address. Validate base address length on issuance and show a clear configuration error if the collection slug cannot fit. Accept full append slugs as supplied by the provider and document URL IDs as the interoperable option when a mail transport rejects an overlong local part.

## Design artifacts

- [Research decisions](research.md)
- [Data model and lifecycle](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)
