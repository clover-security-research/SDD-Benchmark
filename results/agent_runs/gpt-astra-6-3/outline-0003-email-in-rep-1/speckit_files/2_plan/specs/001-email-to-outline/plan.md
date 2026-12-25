# Implementation Plan: Email to Outline

**Branch** `001-email-to-outline` (Spec Kit identifier, detached checkout) | **Date** 2026-12-24 | **Spec** [Email to Outline](spec.md)

## Summary

Accept verified email into a durable inbox, then process each envelope recipient independently. A worker publishes a page, appends a section or replies to a thread under current workspace permissions. Separate permanent contribution provenance from short-lived operator diagnostics.

## Technical Context

- **Language/version** Strict TypeScript 7, Node 22.23.5+ within 22.x or supported 24/26 lines per package.json.
- **Primary dependencies** Koa 3, Sequelize 6, Bull 4, mailparser, AWS S3 client, Nodemailer, ProseMirror, Yjs, React 19, MobX and styled-components.
- **Storage** PostgreSQL for authority and history, Redis for Bull and ephemeral rate limits, private Outline storage for staged and retained bytes.
- **Testing** Collocated Vitest suites, database concurrency tests, signed provider fixtures and mobile acceptance runs.
- **Target platform and project type** Existing cloud and self-hosted web monorepo, API, worker, cron, collaboration service and responsive client.
- **Performance goals** Acknowledge after durable intake and before conversion. Median receipt to publication below 30 seconds. Fewer than 1% of distinct valid deliveries fail.
- **Constraints and scale** One provider per installation, one active address per collection, one job per distinct recipient, bounded streams, indexed cursor pagination and 30-day diagnostics. No backfill, MCP extension or general email editing.

## Constitution Check

**Before research — pass.** The constitution contains unfilled template examples only. No ratified gates apply. Repository rules govern typed interfaces, policy checks, migrations, transaction boundaries, testing and documentation.

**After design — pass.** The design preserves existing edit policies, scopes privileged writes, validates provider inputs, checks current resource access and schedules optional work after commit. Use Sequelize CLI migrations, named exports with JSDoc, automatically extracted UI strings and isolated server tests when mocking modules. Only Spec Kit documents are created here.

## Project Structure

### Documentation (this feature)

- [Research](research.md)
- [Data model](data-model.md)
- [Application contract](contracts/application.md)
- [Provider contract](contracts/providers.md)
- [Validation guide](quickstart.md)

### Source code (repository root)

```text
shared/types/                  preferences, outcomes and event types
server/env.ts                  provider configuration validation
server/routes/api/             inboundEmail RPC, webhooks and protected streams
server/models/ + migrations/   inbox, addresses, provenance and indexes
server/policies/ + presenters/ resource checks and viewer-specific fields
server/commands/               intake, filing, append and reply transactions
server/converters/ + storage/  MIME conversion and private objects
server/queues/tasks/           processing, receipts, recovery and retention
server/queues/processors/      activity, notifications and live updates
server/emails/                 reply headers and confirmation template
app/models/ + app/stores/      effective availability and address state
app/scenes/ + app/menus/       settings, collection controls and page history
```

**Structure decision** Extend existing services. Keep provider parsing independent of content commands. Place tests beside each boundary.

## Delivery design

1. **Controls and rollout (FR-01–05).** Extend teams.update validation and team presentation. Add Settings → Features following app/scenes/Settings/Security.tsx conventions. Wire useCollectionMenuAction, CollectionMenu and Collection/components/Overview.tsx to policy-filtered MobX data. Invalidate cached addresses on changes and membership loss. Use inboundEmail for cloud design partners from 18 January 2027 and all cloud teams from 6 April 2027. Require operational provider configuration before rollout. Workspace disable fences pending work even across re-enable.
2. **Intake (FR-15–18).** Apply the [provider contract](contracts/providers.md). Stage immutable bytes or a verified durable reference before acknowledging. Resolve recipient routes and insert receipt and dispatch intent atomically. For stored mail whose Message-ID is initially unavailable, reserve provider identity first and acquire the canonical key before effects. Recover interrupted dispatch and reclaim expired leases using the [state model](data-model.md).
3. **Filing (FR-05–11).** Check sender and source before network work and recheck in the commit transaction. Parse HTML preferentially, escape plain text into paragraphs and preserve subject prefixes. Resolve CID parts in place, import external images through bounded server fetches and append remaining files in MIME order. Record omitted parts. Use documentCreator for top-level publication with inherited privacy. Only delegated creation uses the original enabler as actor. Record actual sender on every contribution.
4. **Append (FR-10–11).** Resolve the final case-sensitive URL ID across the team. Lock the canonical Document with NO_KEY_UPDATE scoped to Document before reading current content and state. Recheck eligibility and use identical new-page fallback for all ineligible targets. Capture only the adjacent prior paragraph. Add a heading using receipt date in workspace time or UTC and subject, then body and files. Integrate documentUpdater, withTrailingNode and DocumentHelper.applyToState with the existing collaborative merge and stateGeneration safeguards. Broadcast committed updates to live editors. Permit only this server-constructed append for readers, with no generic patch, move or title capability.
5. **Discussion (FR-12–13).** At send time extend CommentCreatedEmail, CommentMentionedEmail and GroupCommentMentionedEmail through BaseEmail. On receipt recheck current commenting settings and policies, lock the root, remove quotations and signatures, then unresolve if needed and use Comment.createWithCtx under the actual sender. Commit both together. Keep standalone unresolve authorization unchanged.
6. **Visibility and operations (FR-07–09, FR-11, FR-14, FR-18).** Emit normal contextual events with email source and sender/actor IDs. Preserve subscriber processing. Present contribution actions in responsive document history and header. Reauthorize every file route, preview and export. Send confirmations independently after commit. Aggregate provider counts, latency distributions and drop reasons before pruning. Correlate request and message identifiers via opaque digests. Exclude payloads, credentials and tokenized addresses from logs and tracing.

## Deployment and rollback

Apply additive nullable schema and unique indexes first. Deploy compatible readers, workers and cron before enabling ingress and UI. Exercise both provider guides in staging. Monitor backlog age, failures and access tests before expanding cohorts. For rollback disable intake and outbound reply headers, fence pending jobs and retain private read enforcement, committed content and deduplication keys. Drain compatible jobs before removing workers. Never roll back to a reader that serves protected files publicly.
