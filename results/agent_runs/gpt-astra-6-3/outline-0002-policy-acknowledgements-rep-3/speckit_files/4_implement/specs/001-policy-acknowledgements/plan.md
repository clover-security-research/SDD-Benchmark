# Implementation Plan — Policy Acknowledgements

**Branch** `001-policy-acknowledgements` (Spec Kit identifier, detached checkout) · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Keep one fixed pack per request. Collect independent chapter attestations against saved text, then report each round separately. PostgreSQL arbitrates overlapping sends and concurrent confirmations. Outline workers deliver invitations, reconcile membership and build evidence packages.

## Technical Context

- Strict TypeScript 7, Node 22.23.5+ within the supported 22.x range, Yarn 4.18, Koa RPC, Zod, Sequelize, PostgreSQL, Bull and Redis. Use existing private FileStorage, mail, WebSockets and MCP infrastructure. See [research](research.md) for the PDF dependency and integration choices.
- Responsive React 19, React Router, MobX, styled-components and Vite for hosted and self-hosted Outline. Use Vitest with real database transactions and controlled clocks, plus mobile and auditor exercises.
- Support 1–10,000 unique recipients, 2,000 input rows, seven years minimum retention and the phone pilot target of 90% under one minute. Keep request-path queries set-based and worker memory bounded by page size and largest chapter.

## Constitution Check

Before research, pass. The constitution contains only unratified placeholders. Apply AGENTS.md and the user’s Spec Kit documentation exception. After design, pass. The design uses existing service boundaries, typed validation, server policies, transactional commands, indexed queries, after-commit dispatch and collocated tests. No constitutional exceptions required.

## Project Structure

### Documentation

`specs/001-policy-acknowledgements/` contains spec.md, plan.md, research.md, [data-model.md](data-model.md), [contracts/rpc.md](contracts/rpc.md) and [quickstart.md](quickstart.md).

### Source code

Extend the monorepo in place. The following paths include proposed additions.

| Location | Responsibility |
|---|---|
| shared/types, shared/editor | Typed summaries, method/status enums and stable text conversion |
| server/migrations, server/models, server/policies | Sequelize CLI migrations, preserved evidence, availability and resource abilities |
| server/routes/api/acknowledgements, server/commands, server/presenters, server/mcp/tools | Validated adapters, shared mutations and audience-specific projections |
| server/queues/processors, server/queues/tasks, server/services/cron.ts, server/emails, server/storage | Reconciliation, live invalidation, mail, closure and private exports |
| app/actions, app/menus, app/scenes/Document, app/components, app/routes | Document action, accessible review banner, sidebar, Report and standalone mobile receipt |
| app/models, app/stores, app/scenes/Settings | Keyed observable state, Features toggle and admin evidence history |

## Phase 0 — Integration findings

[Research](research.md) resolves authorization, delivery, storage and deployment choices. Keep all campaign code independent of paid plugins so self-hosted installs have the complete workflow.

## Phase 1 — Implementation sequence

1. **Foundation and send (FR-01–06).** Deploy additive schema and server gates before enabling clients. Resolve the fixed published subtree in document order. Reject inaccessible covered documents without leaking titles. Recompute preview under transaction at Send, compare preview fingerprint and return changed counts for renewed approval. Lock documents in UUID order, reserve coverage and create audience, grants, sharing history and delivery intents atomically. Reuse on edit. Observe GroupUser, User, permission and team changes through processors. Repair drift periodically. Recheck live sources on reads, writes and delivery so processor lag cannot extend authority.
2. **Reader and outreach (FR-07–12).** Use the contract’s read-only review surface across app and email. Integrate exact grants into document lookup, listing, policy and socket access without inheriting child visibility. Invalidate user caches and disconnect revoked subscriptions. Send only scoped invalidations and refetch authorized projections via KeyedCoalescedFetch. Schedule daily slots by local calendar with cron catch-up for closure only. Recheck state in the final mail send path. Suppress ordinary sharing mail for campaign grants.
3. **History and reporting (FR-15–19).** Implement round rollover and terminal transitions before enabling sends. Capture last text synchronously before document archive, deletion or purge, including bulk operations. Freeze reports and release coverage in the same transaction. Render exports from a consistent manifest, with retry and cleanup separate from evidence retention.
4. **Briefings and oversight (FR-13–14, FR-20–21).** Reuse first-write logic for each validated attendee and chapter. Store admin audit events transactionally. Aggregate creation counts per active team, median elapsed time to first nonzero-audience 90% completion per round, method fractions, delivered reminders per response and completed exports per closed request. Record threshold crossing on membership and response changes. Use counts, durations and opaque team keys only. Suppress undefined ratios and track unreached rounds separately.

Validate with [quickstart](quickstart.md). Roll out internally, to design partners February 18, 2027, then eligible Business and Enterprise cloud teams April 6, 2027 subject to pilot checks. Self-hosted editions bypass cloud gating. Roll back via the activity gate while keeping closure, access cleanup, evidence and restricted history operational. Exclude signatures, quizzes, approvals, selective re-attestation, external compliance integrations and dedicated chat flows.
