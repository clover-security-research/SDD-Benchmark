# Quickstart: Validating Assistant Access

Validation guide only; implementation lives in `tasks.md`. Contracts: [contracts/](./contracts/). Entities: [data-model.md](./data-model.md).

## Prerequisites

```bash
yarn && cp .env.example .env            # set DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY
yarn prisma generate
yarn workspace @calcom/prisma db-migrate
yarn dev                                  # apps/web; email via local mail catcher (e.g. MailHog on :1025)
```

Seed users (password = username): `pro`, `free`, plus any two created via sign-up. Sign in as an admin and enable the flag: Settings → Admin → Feature flags → `assistant-access`; then Settings → Admin → Assistant access (defaults: max level Full, max 10 assistants).

## Static checks (run first, per repo rules)

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access packages/lib/safeOutboundFetch.test.ts packages/trpc/server/routers/viewer/assistants
```

## Scenarios

| # | Scenario | Steps | Expected | Spec |
|---|---|---|---|---|
| 1 | Invite + accept by link | As `pro`: Settings → Assistants → invite `free@example.com`, level Bookings & availability, label "EA". Open emailed link as `free` (signed in with any address) → Accept | Pending row shows 6-digit code; after accept `pro` gets "<Name> is now your assistant (Bookings & availability)" email naming `free`'s address | US1-1,2,4 |
| 2 | Accept by code | Invite again; as another user: Join with a code | Joins; old code unusable afterwards | US1-5,7 |
| 3 | Signed-out link | Open link in a private window | Redirected to login, returned to same link | US1-3 |
| 4 | Expiry / self / duplicate | Set `expiresAt` in the past (SQL); principal opens own link; accept twice | Generic "invalid or expired"; clear refusal messages | US1-6,8 |
| 5 | Code throttling | Enter 6 wrong codes as one user | 6th attempt gets rate-limit message; unknown vs expired indistinguishable | FR-006 |
| 6 | Inbox | Create two pending bookings (one per principal) via public booking pages. As assistant open Assistant Inbox | Both rows with principal avatar/name, "Needs action" default; Confirm each inline; attendee emails + history read "Confirmed by <assistant> on behalf of <principal>" | US2-1..4 |
| 7 | Foreign booking | Call `viewer.assistants.inbox.confirm` with a uid of a non-delegating user's booking | `FORBIDDEN`, identical to unknown uid | US2-6 |
| 8 | Calendar tab | Open principal's Calendar tab with a connected calendar event present | Busy blocks only; response JSON has no title/attendee fields | US2-7 |
| 9 | Acting-as navigation | Act as principal at Bookings; then raise to Full from principal's side | Nav shows only Bookings; `/event-types` redirects to `/bookings/upcoming`; after level change next page load shows Event Types | US3-1,2,8 |
| 10 | Direct-call bypass | At Bookings level, call `viewer.eventTypes.update` and `viewer.apiKeys.create` via tRPC with the session cookie | Both `FORBIDDEN`; Settings → Assistants hidden | US3-3,4 |
| 11 | No chaining | Make principal also an assistant of a third user; act as principal; open avatar menu; call `setActingAs` | No further principals; call refused | US3-7 |
| 12 | Revocation mid-session | While assistant is acting-as, principal removes them | Assistant's next request is back on own account; principal data unreachable; assistant emailed | US5-1, SC-003 |
| 13 | Chat delivery | Set Mattermost/Slack-compatible destination (local test receiver); Send sample; create booking request | Sample shows HTTP status and body; request message has Accept/Decline + Reschedule/Cancel; times in principal's TZ | US4-1,2 |
| 14 | Preview safety | `curl -I` and `curl` GET the Accept link | Page renders, booking still pending; only POST via the confirm button confirms | US4-3 |
| 15 | First wins / used | Click Accept (confirm), reuse link; also use Decline sibling | "Already handled", no change; history says actioned through assistant chat link | US4-4 |
| 16 | Delegation ends | Remove assistant, open an unused link | "No longer valid"; chat messages and digest stop | US4-5 |
| 17 | Retry | Point destination at a receiver returning 500 | 3 attempts in ≤10 min, then FAILED visible in deliveries list | US4-6 |
| 18 | Redirects | Receiver returns 307 to a public URL; and 307 to `http://169.254.169.254/` | First followed; second refused | US4-7, SC-009 |
| 19 | Internal destination | Destination `https://chat.corp.test` resolving to 10.x: refused by default; add `*.corp.test` to admin allow-list | Refused, then works; loopback/metadata refused even when allow-listed; rebinding host (public → 127.0.0.1) refused | US4-8, FR-030 |
| 20 | Digest | Enable digest, set assistant TZ so local time is 07:00, hit `/api/cron/assistant-digest` | One email across active principals; none when nothing to report; repeat call same day sends nothing | US4-9 |
| 21 | Admin limits | Set max level Bookings; try inviting at Full; set max assistants 1 | Refused with the limit stated; existing Full delegations act as Bookings | US6-2,3 |
| 22 | Flag off | Disable `assistant-access` | Settings, inbox, join pages 404; acting-as ends; digests/chat stop; re-enable restores delegations | US6-1 |
| 23 | Activity | As principal open Assistant activity | Last 90 days of booking-history entries by/through assistants | US5-5 |

## Automated suites to add (referenced by tasks)

- `capabilityPolicy.test.ts` — matrix + router-completeness test (SC-004).
- `safeOutboundFetch.test.ts` — address-class, redirect, DNS-rebinding and pinning matrix (SC-009).
- `DelegationAuthorizationService.test.ts`, `AssistantInvitationService.test.ts` (concurrency: double accept), repository integration tests.
- Playwright `assistant-access.e2e.ts` for scenarios 1, 6, 9, 12 (run with `ready-for-e2e` label).
