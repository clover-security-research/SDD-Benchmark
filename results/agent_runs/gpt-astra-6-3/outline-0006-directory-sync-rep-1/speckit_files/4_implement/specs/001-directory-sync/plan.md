# Implementation Plan: Directory Sync

**Branch** `001-directory-sync` (Spec Kit identifier, detached checkout) | **Date** 2026-12-24 | **Spec** [Directory Sync](spec.md)

## Summary

Expose one SCIM 2.0 connection per Outline workspace. Translate provider requests into atomic changes to existing users, groups and grants. Separate delegated connection management from admin consent, and personal session revocation from temporary integration continuity.

## Technical Context

- **Language and platform** Strict TypeScript 7, Node.js per package.json engines (22.23.5+, 24.22.3+ or 26.13.1+ within those majors), responsive React 19 web client, cloud and self-hosted 1.16.
- **Dependencies** Koa 3, Sequelize 6 with sequelize-typescript, PostgreSQL, Redis, existing queues, collaboration and WebSocket services, React Router, MobX and styled-components. No new runtime package planned.
- **Testing** Collocated Vitest suites with real database transactions, Redis, mocked provider and mail boundaries, fake deadlines and multi-client acceptance runs.
- **Scale and constraints** 9,000 people in under 40 minutes at bursts of 25 requests/s, stable pages of 100, 50 requests/s/token, atomic 1,000-member changes. Test exchange visible within one second. Rule convergence and personal cutoff within 60 seconds. Suspension median under five seconds and p99 under 60. Retain masked diagnostics 30 days.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with no defined gates. Apply AGENTS.md for typed boundaries, policies, migration safety, transactional writes, secret protection and focused tests. User authorizes Spec Kit Markdown here.

After design, pass. The contracts isolate authorization and masking, the model preserves existing associations and admin invariants, and the validation guide covers concurrency and failure recovery. No exceptions requiring complexity tracking.

## Project Structure

### Documentation

[Research](research.md) resolves architecture choices. [Data model](data-model.md), [SCIM](contracts/scim.md), [management](contracts/management.md) and [quickstart](quickstart.md) define Phase 1. Task generation is separate.

### Source code

| Repository area | Planned responsibility |
|---|---|
| server/services/web.ts, server/routes/scim/, server/routes/api/directorySync/, server/routes/auth/ | Mount before fallback, validate transport, authenticate and present results. |
| server/models/, server/migrations/, server/commands/, server/policies/, server/presenters/ | Persistence, directory commands, abilities, managed-field guards and projections. |
| server/middlewares/, server/queues/processors/, server/queues/tasks/, server/emails/ | Credential checks, disconnects, durable delivery, reconciliation and retention. |
| shared/types.ts, app/stores/, app/hooks/useSettingsConfig.ts, app/scenes/Settings/, app/menus/UserMenu.tsx | Typed capabilities, management state, settings and member actions. |

## Delivery sequence and dependencies

1. **Foundation and delegation (FR-01–05).** Migrate additive records first. Centralize eligibility for routes, jobs and UI. SCIM_ENABLED=false overrides all. Self-host defaults on. Cloud requires directorySync rollout for Halvorsen, Arcadia and Pinecrest from March 15, 2027. From June 1, 2027 enable all Business and Enterprise teams. Add admin enablement and reciprocal approval in Authentication and grant control in Members. Register a manager-accessible scene independently of admin settings. Offer provider-specific setup steps, Overview, Roles and Log, separate URL and one-time token copy actions, rotation warning and disable confirmation. Keep token only in transient component state. Refresh abilities after grant changes.
2. **Transport and diagnostics (FR-06–09, FR-19–21).** Wrap parsing through final error rendering in exchange capture. Bound streaming reads and validate normalized input separately from the received representation. Recursively mask case- and punctuation-insensitive secret keys, cookies, passwords, bearer values and sign-in URLs even in unexpected strings, query and nested arrays before persistence or telemetry. Reapply on presentation. Never retain raw parser errors. Await independent best-effort history insert, isolate failures and alert. Share one scoped query and presenter across Log filters, detail and streamed export. Record safe method, normalized path, workspace, status and duration, provider/status counts, latency histograms, discovery cache hits/misses and receipt-to-cutoff timing. Audit with directory actor, provider and connection for resources and real member for tokens and rules.
3. **People (FR-10–14).** Implement scoped resolution before mutation. Enforce managed fields in policies and commands including self-service, admin, bulk, userProvisioner and groupsSyncer paths. Preserve verified SSO linking and leave SAML provisioning unchanged. Show provider badges only in UsersTable, title on profile and suspension source/time to authorized administrators in Members. After commit schedule non-fatal delivery with retry scan. Recheck generation and status before workspace welcome or “Your Outline sign-in email changed” mail to the new address. Import photo through SSO avatar handling with bounded download and discard stale results.
4. **Entitlements (FR-15–16).** Resolve groups by source identity and apply set differences through contextual GroupUser changes. Guard rename, membership, deletion and sign-in sync while enabled. Recompute affected managed users synchronously with membership, override and group deletion. Dispatch versioned rule batches after commit with a frequent recovery scan and alert before 60 seconds. Publish policy and collection invalidations after commit.
5. **Departure (FR-17–18).** Emit users.suspend through existing WebsocketsProcessor and CollaborationAuthorizationProcessor. Broadcast disconnect after commit across nodes and periodically revalidate live sessions within 60 seconds if delivery fails. Preserve immutable event source through UserSuspendedProcessor and UserDemotedProcessor/CleanupDemotedUserTask so cleanup cannot prematurely revoke eligible grants. Check concrete credential, scope, owner, team status, revocation, natural expiry and deadline on API and OAuth paths. Deny new issuance and personal login. Transfer ownership atomically without widening scope or replacing another grant. Send daily pending lists with Reassign links to local admins. Sweep deadlines and invalidate cached authentication. Preserve normal manual suspension behavior.
6. **Release evidence.** Run [validation](quickstart.md) before pilot and GA. Track distinct connected eligible teams over 100 members against that cohort at day 90 (target ≥30%). Compare offboarding ticket counts for first full post-launch quarter against preceding quarter (target ≥60% reduction). Disable ingress on rollback while retaining suspension enforcement, handover and purge workers.
