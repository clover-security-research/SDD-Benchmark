# Research decisions

## Session and authorization

**Decision** — Keep NextAuth as the source of the real actor. Resolve a session-bound delegation selection with a fresh policy, account and relationship read at each page, server action and tRPC boundary. Use explicit resource ownership and operation checks in a shared service and enforce them again when committing a mutation.

**Rationale** — `packages/features/auth/lib/getServerSession.ts` caches session data. `packages/trpc/server/createContext.ts` and the App Router pages provide separate request entry points. A fresh check enforces revocation and level changes across both.

**Alternatives considered** — Replacing session identity would lose attribution and broaden access. Storing permissions in the session would delay enforcement.

## Invitations, lifecycle and policy

**Decision** — Use the operational feature flag and persist policy limits in PostgreSQL. Read both authoritatively for protected operations. Use opaque link credentials, keyed six-digit code digests and DB-backed throttling. Serialize activation under the principal lock with a partial unique index for active pairs. Cover all account lock/delete writers transactionally and retain historical actor snapshots.

**Rationale** — Existing flag cache and `packages/lib/rateLimit.ts` fallback cannot enforce immediate disablement and durable limits on all self-hosted installs. Locking currently has several writers, including admin, repository and API-key auto-lock paths. A lock followed by unlock must leave old delegations terminal.

**Alternatives considered** — Reusing team invitations would inherit team membership semantics. Counting outside the transaction permits concurrent over-allocation. Testing only current account lock state would restore prior grants after unlock.

## Booking paths, history and privacy

**Decision** — Reuse canonical booking decisions through explicit web-only delegation entry points. Resolve current booking state, retain existing business rules, and conditionally commit one winning transition with delegated activity and delivery intent. Project the activity into existing history and enrich attendee templates with both people. Reuse the Availability Troubleshooter computation and week rendering with a server-side busy-interval projection.

**Rationale** — Viewer confirmation is shared with legacy/API callers. Existing booking audit production skips individual bookings. The calendar week view can receive titles and source data in its existing path.

**Alternatives considered** — Granting generic booking access would expand shared callers. Extending only organization audit would omit personal actions. Client-only masking would send private calendar details to the browser.

## Delivery, scheduling and reporting

**Decision** — Use Tasker cron and durable delivery rows. Queue only opaque IDs. Use claim leases, an event/destination idempotency key where supported, and retries at increasing delays under a ten-minute deadline. Schedule digest per assistant/local date with current per-principal access and preferences. Use instance email and encrypted admin-approved endpoints. In V1 reject redirects for sample and live chat sends. Revalidate the approved endpoint and network scope at send time. Record safe operational outcomes and persist reporting facts separately from logs.

**Rationale** — Tasker logs payloads, its default retry timing is fixed and batch retrieval does not claim rows. The existing provider delivery adapters can inform payload formatting, while delegated shared-channel decisions require a fresh web authorization check. Local-date scheduling can handle timezone changes and repeated local times.

**Alternatives considered** — Inline sends lack durable recovery. Generic webhook forwarding lacks the delegated policy checks. Following redirects would require the same checks and credential isolation on every hop. Fixed UTC scheduling drifts relative to assistant local time.
