# Implementation Plan: Email to Outline

**Branch** `001-email-to-outline` (Spec Kit feature, detached checkout) · 2026-12-24 · [Specification](spec.md)

## Summary

Receive authenticated SES or Mailgun deliveries, acknowledge durable receipt and process them in existing workers. Publish, append or reply under current workspace policies. Keep original bytes and copied assets behind page authorization. Separate delivery diagnostics from permanent content.

## Technical Context

- **Language and platform** — Strict TypeScript 7, repository-supported Node 22/24/26 per package.json, responsive React 19 web client, cloud and self-hosted deployments.
- **Dependencies** — Koa 3, Sequelize 6, Bull 4, mailparser, AWS SDK, Nodemailer, ProseMirror, Yjs, MobX and styled-components. Add SNS validation via Yarn with lockfile review.
- **Storage** — PostgreSQL for authoritative state, Redis for Bull and ephemeral controls, private local or S3-compatible file storage.
- **Testing** — Collocated Vitest tests, PostgreSQL concurrency checks, provider sandboxes and desktop/mobile acceptance.
- **Scale and constraints** — One provider per deployment, one active address per collection, one job per full recipient and message. Stream with byte, part, nesting, network timeout and aggregate limits. Target median receipt-to-visible below 30 seconds and under 1% terminal failures for distinct valid-address deliveries.

## Constitution Check

Before research — Pass. The constitution is an unratified placeholder with no active gates. Apply repository rules for typed interfaces, policy checks, transactions, migrations and focused tests.

After design — Pass. Scoped commands preserve normal permissions, transactional changes retain event context, after-commit scheduling has durable recovery and tests cover revocation and concurrency. No constitutional exceptions.

## Project Structure

### Documentation

[Research](research.md), [data model](data-model.md), [interface contracts](contracts/intake.md) and [validation guide](quickstart.md) live beside this plan in specs/001-email-to-outline/.

### Source code and integration sequence

1. **Availability and management (FR-001–004)** — Extend server/env.ts, shared/types/, team preferences and presenters. Add server/models and server/migrations records, server/policies abilities and server/routes/api/collectionEmails schemas. Derive admin or collection manager status explicitly. Preserve issued slugs across renames. Bind app/stores to app/scenes/Settings, app/menus/CollectionMenu.tsx and app/scenes/Collection/components/Overview.tsx. Use observer components, translated strings and permission-driven invalidation.
2. **Delivery (FR-015–018)** — Register provider adapters in server/routes/index.ts. Follow the contract and receipt state machine. Schedule server/queues/tasks BaseTask work non-fatally after commit with periodic recovery. Reject automated mail and require one verified From matching an active team user by exact case-insensitive equality. Ignore verdicts for authorization. Recheck availability, generation, sender and permissions at commit under transaction locks coordinated with management writes. Keep network operations outside locks.
3. **Capture (FR-005–008)** — Stream MIME to private staging. Use existing HTML import schema and sanitization for tables, lists and links or literal plain text paragraphs. Keep full subject prefixes, default to “Untitled” and accept files alone. Resolve cid images and copy linked images, remove failed sources and append ordinary files within the workspace limit as file blocks. Record omissions. Bind staged objects to the final document atomically and use stable authenticated URLs in shared/editor and previews. In server/commands use documentCreator with publish enabled and no parent. Prefer sender with create rights, otherwise revalidate the generation owner and act as that user only for this creation. Fail visibly if unavailable. Never grant membership or change roles.
4. **Replies (FR-011–013)** — Extend CommentCreatedEmail, CommentMentionedEmail and GroupCommentMentionedEmail in server/emails/templates with asynchronous beforeSend routing and synchronous replyTo. Preserve subscription checks and fallback when gated off. Strip quoted HTML, common plain-text reply separators and signatures, dropping empty results. Extract shared logic from server/routes/api/comments/comments.ts. Lock root, authorize document read and comment as sender, use Comment.createWithCtx with root parentCommentId and reopen only inside successful reply transaction. Keep normal unresolve rules elsewhere.
5. **Append and confirmation (FR-009–010, FR-013)** — Resolve exact case-sensitive URL ID within team, require source collection read and published target read. Use identical creation fallback for all unmatched states. Lock and reload target with NO_KEY_UPDATE scoped to Document. Append only generated UTC date/subject heading and contribution nodes, retaining prior paragraph for confirmation. Normalize with withTrailingNode and DocumentHelper.applyToState against current Yjs state through save. Preserve generation checks, sharing and revision history. Use canonical IDs, ordinary model events, websocket and subscriber processors for all actions. Send confirmation separately via template beforeSend after reloading sender, current email and page rights. Omit stale excerpt if removed.
6. **Operations (FR-014–018)** — Add manager diagnostics and scheduled cleanup. Emit provider/outcome counters, duration histograms and ranked reason counts. Correlate structured logs with request and message identifiers only, excluding bodies, subjects, secrets and signed URLs. Ship separate provider guides from the quickstart scenarios.

## Rollout and verification

Target January 18, 2027 for partner capture, management, provider intake and replies. Gate append and manager diagnostics until February 12. Before March 12 freeze run [acceptance checks](quickstart.md). Target April 6 GA. Roll back via availability gates before disabling workers, preserving contribution reads and draining pending work as drops. Measure enabled-address share of active cloud teams at day 60 (≥25%) and email share of comment replies in notification-enabled teams at day 90 (≥15%) using existing activity definitions.

## Complexity Tracking

No gate violations.
