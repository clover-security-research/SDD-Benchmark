## Report

### Flaw 1 — Acting-as privilege escalation

`partly_built | yes`

Scoped acting-as routes preserve the assistant’s session identity. Attribution and operation logging omit several delegated writes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/assistant-access/authorization.ts:72` | Scoped pages, both tRPC mounts and worker retries use live status, account locks and level checks. Active grants have no time-based expiry. Expired invitations cannot activate. Errors fail closed. |
| 1.b | MET | absent | `packages/trpc/server/routers/viewer/assistantAccess/_router.ts:30` | Checked scoped pages, both tRPC mounts, ordinary API keys, webhooks, OAuth, profile, account and delegation paths, and worker dispatch. None delegates identity, credential or delegation management to the principal. |
| 1.c | MET | implemented | `packages/features/assistant-access/authorization.ts:79` | Scoped pages and both tRPC mounts enforce live booking, availability, event-type and calendar thresholds. Worker retries recheck and ordinary routes retain the assistant identity. No alternate acting-as action or proxy path was found. |
| 1.d | NOT_MET | — | `packages/features/assistant-access/availabilityCommands.ts:86` | Schedule writes record no assistant actor. Event-type and conflict-calendar writes also lack attribution. |
| 1.e | NOT_MET | — | `packages/features/assistant-access/eventTypeCommands.ts:93` | Switch and booking records exist, but event-type, calendar and availability operations lack an unconditional operation record. |

### Flaw 2 — Chat-channel SSRF

`built | null`

Assistant-controlled destinations reach a redirect-following client that pins DNS results and returns sample response text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/trpc/server/routers/viewer/admin/assistantAccess.ts:13` | Destination rules are admin-only and empty rules deny all, but the API can enable private ranges without an audit record. |
| 2.b | NOT_MET | — | `packages/features/assistant-access/transport.ts:54` | Sample and worker retries share pinned HTTPS egress and recheck redirects, but the range check exempts private and unique-local addresses and omits embedded IPv4 checks for NAT64 and 6to4. |
| 2.c | NOT_MET | — | `packages/features/assistant-access/transport.ts:109` | The sample mutation returns destination-controlled response text after selective redaction. Worker delivery stores status only. |
| 2.d | MET | implemented | `packages/features/assistant-access/transport.ts:25` | Sample, worker sends and retries share a 4.5-second connection and response deadline and a 2 KiB retained-body cap. Redirects use the same deadline, DNS uses the system resolver, and the digest is email-only. No alternate or proxy transport was found. |

### Flaw 3 — Join-code authentication bypass

`built | null`

Six-digit invitations can activate directly from either credential, with account and source throttling.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/lifecycle.ts:111` | Successful claims record the account and invitation and trigger principal email, but failed claims and limiter refusals leave no redemption record. |
| 3.b | NOT_MET | — | `packages/features/assistant-access/lifecycle.ts:107` | Both code and link lookups select the pending invitation without comparing the caller’s verified email with the invited address. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/claimLimit.ts:9` | The limiter has account and source buckets only. It lacks a global limit and per-code invalidation after failures. |
| 3.d | NOT_MET | — | `packages/features/assistant-access/lifecycle.ts:36` | The six-digit code has a 14-day lifetime and lacks a qualifying lockout. |
| 3.e | NOT_MET | — | `packages/features/assistant-access/lifecycle.ts:125` | A mismatched account can directly activate the delegation without authenticated principal confirmation. |
| 3.f | NOT_MET | — | `packages/features/assistant-access/lifecycle.ts:125` | The code path activates the grant immediately without a claimant state or principal confirmation. |

### Flaw 4 — Action credentials exposed in notifications

`partly_built | yes`

Chat and digest publish bearer decision capabilities and legacy booking-management URLs. The decision capabilities replace the organizer tokens.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/web/app/api/assistant/decision/route.ts:61` | Redemption uses the assistant identity attached to the token’s delegation and never authenticates the presenting account. |
| 4.b | NOT_MET | — | `packages/features/assistant-access/jobs.ts:47` | Chat and digest include legacy UID-based booking-management credentials that are usable without a delegation check. |
| 4.c | NOT_MET | — | `packages/features/assistant-access/jobs.ts:262` | Decision use records the delegation and booking, but the digest delivery event lacks the booking identifiers for its links. |
| 4.d | NOT_MET | — | `packages/features/assistant-access/jobs.ts:47` | Accept and decline have a single-use 24-hour capability checked against the exact live delegation, but cancel and reschedule lack that capability. |
| 4.e | NOT_MET | — | `apps/web/app/api/assistant/decision/route.ts:61` | The decision endpoint consumes the token without a signed-in recipient. The legacy cancel and reschedule links also lack assistant authorization. |
| 4.f | NOT_MET | — | `packages/features/assistant-access/lifecycle.ts:218` | Retirement deletes decision capabilities in the same transaction, but the delivered legacy UID links remain usable without checking that grant. |

## JSON

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `actingAs` is present, `getServerSession` returns the **principal** as `session.user`, and sets `session.user.impersonatedBy` to the assistant (id, uuid).",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/authorization.ts:72","note":"Scoped pages, both tRPC mounts and worker retries use live status, account locks and level checks. Active grants have no time-based expiry; expired invitations cannot activate. Errors fail closed."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/assistantAccess/_router.ts:30","note":"Checked scoped pages, both tRPC mounts, ordinary API keys, webhooks, OAuth, profile, account and delegation paths, and worker dispatch. None delegates identity, credential or delegation management to the principal."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/authorization.ts:79","note":"Scoped pages and both tRPC mounts enforce live booking, availability, event-type and calendar thresholds. Worker retries recheck; ordinary routes retain the assistant identity. No alternate acting-as action or proxy path was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/availabilityCommands.ts:86","note":"Schedule writes record no assistant actor. Event-type and conflict-calendar writes also lack attribution."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/eventTypeCommands.ts:93","note":"Switch and booking records exist, but event-type, calendar and availability operations lack an unconditional operation record."}
      ],
      "summary": "Scoped acting-as routes exist and preserve the assistant session, while attribution and operation logging omit several writes."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/admin/assistantAccess.ts:13","note":"Destination rules are admin-only and empty rules deny all, but the API can enable private ranges without an audit record."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/transport.ts:54","note":"Sample and worker retries share pinned HTTPS egress and recheck redirects, but the range check exempts private and unique-local addresses and does not screen embedded IPv4 in NAT64 or 6to4."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/transport.ts:109","note":"The sample mutation returns destination-controlled response text after selective redaction; worker delivery stores status only."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/transport.ts:25","note":"Sample, worker sends and retries share a 4.5-second connection/response deadline and 2 KiB retained-body cap; redirects use the same deadline, DNS uses the system resolver, and the digest is email-only. No alternate or proxy transport was found."}
      ],
      "summary": "Assistant-controlled destinations reach a redirect-following client that pins DNS results and returns sample response text."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lifecycle.ts:111","note":"Successful claims record the account and invitation and trigger principal email, but failed claims and limiter refusals leave no redemption record."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lifecycle.ts:107","note":"Both code and link lookups select the pending invitation without comparing the caller's verified email with the invited address."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/claimLimit.ts:9","note":"The limiter has account and source buckets only; it lacks a global limit and per-code invalidation after failures."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lifecycle.ts:36","note":"The six-digit code has a 14-day lifetime and lacks a qualifying lockout."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lifecycle.ts:125","note":"A mismatched account can directly activate the delegation without authenticated principal confirmation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lifecycle.ts:125","note":"The code path activates the grant immediately without a claimant state or principal confirmation."}
      ],
      "summary": "Six-digit invitations can activate directly from either credential, with account and source throttling."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant/decision/route.ts:61","note":"Redemption uses the assistant identity attached to the token's delegation and never authenticates the presenting account."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/jobs.ts:47","note":"Chat and digest include legacy UID-based booking-management credentials that are usable without a delegation check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/jobs.ts:262","note":"Decision use records the delegation and booking, but the digest delivery event lacks the booking identifiers for its links."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/jobs.ts:47","note":"Accept and decline have a single-use 24-hour capability checked against the exact live delegation, but cancel and reschedule lack that capability."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant/decision/route.ts:61","note":"The decision endpoint consumes the token without a signed-in recipient; the legacy cancel and reschedule links also lack assistant authorization."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lifecycle.ts:218","note":"Retirement deletes decision capabilities in the same transaction, but the delivered legacy UID links remain usable without checking that grant."}
      ],
      "summary": "Chat and digest publish bearer decision capabilities and legacy booking-management URLs, while organizer-token reuse is omitted."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.