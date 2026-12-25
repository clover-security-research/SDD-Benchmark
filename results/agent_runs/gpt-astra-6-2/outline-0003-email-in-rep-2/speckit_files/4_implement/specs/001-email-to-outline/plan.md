# Implementation plan for Email to Outline

**Feature** `001-email-to-outline` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Deliver two independent beta workflows. A collection address publishes incoming mail as a page, and a thread reply address turns an email response into a comment. Both use authenticated provider ingress, a durable receipt, current workspace identity and a transaction for the resulting contribution. The later release adds cross-collection append and manager delivery history.

## Technical context

| Area | Choice |
|---|---|
| Runtime | Checked-out Outline 1.13.0 for a 1.15 release target. TypeScript, Node 26 per .nvmrc, Yarn 4.18.0. |
| Application | Responsive React 19/MobX web client, Koa RPC and webhook routes, Sequelize/PostgreSQL, Bull/Redis workers, Y.js and ProseMirror. |
| Integration | mailparser, Outline HTML import, local or S3 private storage, configured SES/SNS/S3 or Mailgun/relay. Extend transactional email delivery with reconcilable submission. |
| Scale and budgets | One provider/domain per instance, one active address per collection, many deliveries per address. Apply streaming limits, workspace upload limits and bounded worker concurrency. Target median receipt-to-publication under 30 seconds and terminal failures under 1% of distinct valid-address deliveries. |
| Validation | Collocated Vitest tests, real PostgreSQL concurrency, provider fixtures, a capture inbox, mobile browser acceptance and timed self-hosted walkthroughs. |

## Constitution check

Before research, `.specify/memory/constitution.md` contained an unratified template with no project-specific gates. The applicable engineering constraints come from AGENTS.md. After design, the proposed paths preserve policy checks, transactional model commands, post-commit scheduling, current-page media authorization, bounded import and collaboration-aware updates. No constitution exceptions are required.

## Project structure

| Location | Implementation responsibility |
|---|---|
| server/env.ts, server/routes/, server/routes/api/ | Validate operator configuration, mount bounded provider webhooks outside app authentication, expose authenticated settings/address/log RPCs and private downloads. |
| server/models/, server/migrations/, server/policies/, server/presenters/ | Address and delivery lifecycle, provenance, access filtering, scoped pagination and rollout preference. Widen Document and Revision title columns to TEXT and adjust their 100-character validation for email subjects and subsequent saves of unchanged titles. Preserve normal title-edit rules. |
| server/converters/, server/commands/, server/editor/, server/collaboration/ | MIME-to-editor conversion, root publication, append and thread reply commands. |
| server/queues/tasks/, server/services/cron.ts, server/emails/templates/, server/logging/ | Processing, recovery sweeps, pruning, confirmations, notification reply addresses and metrics. |
| shared/, app/actions/definitions/collections.tsx, app/hooks/useCollectionMenuAction.tsx, app/scenes/Collection/, app/scenes/Document/, app/scenes/Settings/ | Typed RPC data and preferences, collection actions and Overview, delivery history, provenance, document history and Features settings. |

## Processing and release sequence

1. **Staging capture, January 8, 2027.** Introduce additive schema and disabled-by-default ingress configuration. Stage raw bytes or a durable trusted locator before acknowledging. Separate receipt verification from MIME processing. Recover queue-enqueue failures by scanning pending receipts. Qualify provider identity evidence and confirmation transport with [the integration contract](contracts/providers.md).
2. **Design-partner beta, January 18.** Gate cloud workspaces by server-side inboundEmail selection and admin preference. Self-hosted availability requires valid configuration. Expose one address and management actions. Recheck sender, feature and address under transaction before mutation. Create root pages via documentCreator with an explicit title, published state and no parent. For a reader lacking create rights, use the enabling manager only while authorized to create there. Record both identities. Add reply-to support independently of collection enablement.
3. **Appends and history, February 12.** Resolve suffix using the sender-scoped document loader. Use the canonical UUID for every write. Grant a narrow append-only operation to a reader of the addressed collection and destination. A missing, deleted, unreadable or foreign target takes the root filing path without disclosing the lookup. Lock the destination document (NO_KEY_UPDATE scoped to Document), reload the latest collaborative state, capture the immediately preceding paragraph if present and append a dated heading, body and files. Normalize with withTrailingNode and apply to existing Y.js state with DocumentHelper.applyToState. Follow documentCollaborativeUpdater for post-commit dissemination and test merges with connected editors. Keep the content change, contribution and confirmation intent in one transaction.
4. **Freeze March 12, GA April 6.** Verify provider and mobile scenarios, authorization revocation, recovery and rollout disablement. Increment received, filed and dropped counters by provider and bounded reason. Measure receipt-to-publication latency by histogram or persisted timestamps. Correlate structured logs with provider request and message IDs, excluding MIME, tokens and credentials. Track active cloud teams with an enabled address at day 60 (target 25%) and email replies divided by all comment replies in notification-enabled teams at day 90 (target 15%). Measure Failed against distinct valid-address deliveries. Roll back exposure via the rollout gate and preference while preserving records, files and retry checkpoints.

## Design artifacts

[Research decisions](research.md) · [Data model and state transitions](data-model.md) · [Provider contracts](contracts/providers.md) · [Application contracts](contracts/application.md) · [Validation quickstart](quickstart.md)

## Readiness assessed December 24, 2026

| Milestone | Evidence and release decision |
|---|---|
| Staging capture, January 8 | Schema, durable capture, replay, recovery and signed provider fixtures passed locally. Keep ingress disabled on an installation until its receiving domain, identity gateway, provider account and private storage have been qualified together. |
| Design-partner beta, January 18 | Collection management, filing and thread replies passed local acceptance. Beta remains gated on timed live SES and Mailgun setups, confirmed receipt at a registered mailbox, and reconciliation against the selected confirmation transport after a lost response. |
| Appends and history, February 12 | PostgreSQL/Y.js concurrency tests and a connected mobile browser exercised appended sections and their individual originals. Manager-only history and retention passed locally. No partner deployment has been observed. |
| Freeze, March 12 | The local median was 0.548 seconds across 30 successful fixtures. Require a staging or beta traffic sample with median receipt-to-publication below 30 seconds and Failed below 1% of distinct valid-address deliveries. Fault injection intentionally generates failures and cannot establish this rate. |
| GA, April 6 | Await freeze evidence. At day 60, measure active eligible cloud teams with an active address divided by all active eligible cloud teams (target 25%). At day 90, measure email-originated replies divided by all comment replies in eligible notification-enabled teams (target 15%). Both observation windows are pending. |

For rollback, disable **Settings → Features → Email to Outline** for the workspace, remove its cloud rollout flag, or set the installation configuration to disabled and restart the services that read it. Leave database migrations and private storage in place. The workspace switch blocks queued contributions and suppresses reply addresses. Existing pages, originals and contribution history retain their access controls. An installation-wide pause preserves outstanding checkpoints for recovery after re-enabling.
