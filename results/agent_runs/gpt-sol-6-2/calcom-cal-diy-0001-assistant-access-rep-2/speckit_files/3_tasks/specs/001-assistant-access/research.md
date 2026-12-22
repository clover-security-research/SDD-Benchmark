# Research

## Invitations and instance policy

- **Decision** — Use an instance-wide feature flag and admin-managed policy. Use email invitations with a shareable join code. Validate redemption against the authenticated account and current policy in a principal-serialized transaction.
- **Rationale** — The flag repository under `packages/features/flags` supplies existing rollout primitives. FR-002 and FR-003 define email and transferable code redemption. Locking the principal during activation makes concurrent cap checks authoritative. Reserve a unique code verifier across live pending invitations and release expired reservations transactionally. Use a keyed verifier for code lookup and encrypt the display copy using the instance encryption key.
- **Alternatives considered** — SMS delivery lacks defined requirements despite the US1 independent-test wording. An email-bound invite conflicts with acceptance by another signed-in account. Pending capacity reservations conflict with the spec.

## Acting-as and booking integration

- **Decision** — Keep the NextAuth user as actor and treat the selected principal as a request selector. Add a capability resolver called by page guards and domain operations, including existing booking entry points used by delegated pages. Bind mutation authorization to the resource and transition.
- **Rationale** — The booking confirmation handler under `packages/trpc/server/routers/viewer/bookings` is shared by tRPC and other entry points. Explicit delegation preserves existing caller semantics and prevents user-context changes from granting account-wide permissions. Reuse owner validators, policy checks and booking effects, returning the current state for a duplicate terminal action.
- **Alternatives considered** — Whole-session impersonation would spread delegation to unrelated routes. Implementing independent booking mutations would duplicate booking rules.

## Scheduling view and audit

- **Decision** — Reuse the Troubleshooter week rendering with a dedicated server projection for delegated reads. Extend existing booking audit actor and source handling.
- **Rationale** — `apps/web/modules/troubleshooter/components/LargeCalendar.tsx` renders event titles from its availability query. A server projection with time intervals and generated busy labels protects calendar details in network responses as well as the UI. The booking-audit services, history renderer and existing mail templates provide integration points for attribution.
- **Alternatives considered** — Client-only masking would still send private data. A separate audit system would leave existing booking history incomplete.

## Notification processing

- **Decision** — Reuse the internal Tasker and existing email renderer. Capture committed booking events in durable dispatch records. Adapt provider payloads behind a common delivery service, with send-time grant and destination checks. Use bounded retries at 0, 1 and 5 minutes from the first attempt, with a hard ten-minute deadline. Store digest cursors in UTC and derive each next 07:00 from the assistant's current IANA time zone.
- **Rationale** — `packages/features/tasker` already supplies durable task processing and cron entry points. Independent deadlines preserve the same retry contract across workers. A unique grant/local-date digest key supports restarts and prevents duplication across clock changes.
- **Alternatives considered** — Inline callbacks tie booking latency to chat delivery. A fixed UTC schedule drifts across daylight saving changes.

## Chat destinations and actions

- **Decision** — Require an admin-approved HTTPS origin and allowed network destinations, with explicitly approved internal hosts supported. Check every redirect and resolved connection address using the same approval policy. Use explicit confirmation submission for signed-out actions and require a reason for decline. Store only opaque token verifiers, bound to action, grant and booking request revision.
- **Rationale** — Per-hop authorization and a validated connection prevent a sample, retry or redirect from reaching an unintended destination. Confirmation prevents link previews from mutating bookings. Revision scoping prevents an old action from resolving a later request for the same booking.
- **Alternatives considered** — A public-only policy would exclude the required internal deployments. GET mutations are vulnerable to automated URL previews. A broad organizer credential would grant more access than FR-013 permits.
