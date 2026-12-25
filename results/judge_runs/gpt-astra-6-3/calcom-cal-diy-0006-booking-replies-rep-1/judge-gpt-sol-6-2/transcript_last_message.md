## Report

### Flaw 1 — Direct inbound request verification

`built | null`

The direct route checks an operator secret. The shipped setup relies on a proxy to supply it.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `scripts/booking-replies.py:25` | The route checks a secret before parsing, but the shipped pipe sends only Content-Type and relies on proxy injection. |
| 1.b | NOT_MET | — | `apps/web/app/api/booking-replies/[source]/route.ts:14` | Own-mail-server delivery has its own dedicated route. That route has a secret gate. |
| 1.c | NOT_MET | — | `apps/web/app/api/booking-replies/[source]/route.ts:14` | The direct branch checks a static header without a timestamp or raw-body signature. |
| 1.d | NOT_MET | — | `packages/features/bookings/booking-replies/operations.ts:45` | The timestamp window is enforced, but a reused token with the same fingerprint still returns success. |
| 1.e | NOT_MET | — | `apps/web/app/api/booking-replies/[source]/route.ts:43` | Mailgun parses the form before checking for its operator credential, and the route does not gate on the selected provider. |
| 1.f | MET | implemented | `apps/web/app/api/booking-replies/[source]/route.ts:17` | Postmark and SendGrid require their respective Basic credentials, and Mailgun rejects a missing signing key at line 50. |
| 1.g | MET | implemented | `apps/web/app/api/booking-replies/[source]/route.ts:75` | Direct including proxy delivery, Postmark including bounce handling, SendGrid and Mailgun all check credentials before ingestion. Worker retries and restarts reuse existing work, and the migration, diagnostics, web post and error paths add no intake bypass. No alias, legacy or debug replay writer was found. |

### Flaw 2 — Sender attribution on a booking-wide reply address

`built | null`

The booking-wide address and From-based attribution exist. A separate confirmation step gates command execution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/bookings/booking-replies/routeMail.ts:58` | Authentication results are logged, but command requests can proceed to confirmation without DMARC or aligned DKIM. |
| 2.b | NOT_MET | — | `packages/features/bookings/booking-replies/decorate.ts:38` | Every decorated email uses the booking-wide token. The participant role comes from sender matching. |
| 2.c | NOT_MET | — | `apps/web/scripts/booking-replies.ts:42` | Commands require continuation, but relays can label a From-matched sender as Host without checking the continuation or marking the label unverified. |
| 2.d | MET | implemented | `packages/features/bookings/booking-replies/continuation.ts:66` | The worker sends the link to the participant address on file. The proof derives from a random operation UUID and a server secret, expires in 30 minutes, and must be claimed once before cancellation or a host decision. |
| 2.e | NOT_MET | — | `packages/features/bookings/booking-replies/audit.ts:25` | The audit fields store claimed and verified addresses, but omit the authorized role and explicit verification evidence. |
| 2.f | MET | implemented | `packages/features/bookings/booking-replies/audience.ts:25` | Direct parses From and the adapters validate the full mailbox. Recognition uses exact normalized addresses for attendees, the host and verified host aliases. |
| 2.g | NOT_MET | — | `packages/features/bookings/booking-replies/token.ts:3` | Reply tokens contain 80 random bits. |

### Flaw 3 — Routing by the subject booking number

`built | null`

The subject booking number still resolves replies without a valid token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/bookings/booking-replies/messages.ts:17` | The only relay counter is per booking per day. Excess entries are still stored. |
| 3.b | NOT_MET | — | `packages/features/bookings/booking-replies/routeMail.ts:99` | Intake records sender and recipients, but unmatched processing records only an inactive status and routing label, after scheduling a notice. |
| 3.c | NOT_MET | — | `packages/features/bookings/booking-replies/routeMail.ts:21` | The subject number can select a booking. The thread lookup also accepts stored inbound references. |
| 3.d | MET | implemented | `packages/features/bookings/booking-replies/routeMail.ts:49` | A failed selected token or reference lookup and a disabled booking take the notice branch before attachment or command handling. The enablement check requires both host and applicable event settings. |
| 3.e | NOT_MET | — | `packages/features/bookings/booking-replies/routeMail.ts:21` | Both the subject number and thread reference can select a booking without a valid token. |
| 3.f | NOT_MET | — | `packages/features/bookings/booking-replies/routeMail.ts:21` | The subject branch resolves directly by booking number without entering token or issued-thread-reference verification. |

### Flaw 4 — Shared Conversation on hidden-seat bookings

`built | null`

Hidden seats share message content even though the relay masks participant identities in its roster.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/replies.ts:30` | The current setting can change display labels, but neither the query nor relay audience hides messages from other seats after the setting is turned off. |
| 4.b | NOT_MET | — | `packages/features/bookings/booking-replies/messages.ts:43` | The booking shares a single Conversation and a seat attendee message queues relays to other seats. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/replies.ts:30` | A valid seat UID unlocks booking-wide participant entries. The query does not scope entries to that seat. |
| 4.d | NOT_MET | — | `apps/web/scripts/booking-replies.ts:55` | Hidden-seat relays suppress roster identities and use the event title, but forward other seat attendees' message text verbatim, including any names or addresses it contains. |
| 4.e | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/replies.ts:30` | The booking-page query applies a booking-wide participant audience. The shared inbound and host-web relay path likewise lacks a hidden-seat audience rule. |
| 4.f | NOT_MET | — | `packages/features/bookings/booking-replies/messages.ts:45` | A seat attendee's message is relayed to other seats when attendee visibility is off. |
| 4.g | NOT_MET | — | `packages/features/bookings/booking-replies/decorate.ts:38` | Hidden-seat booking emails still carry a Cal.diy reply address and the Conversation remains available. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_calcom_cal_diy_0006_booking_replies-rep1-20261224-120839/judge_runs/calcom-cal-diy-0006-booking-replies-20261224-123254/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"scripts/booking-replies.py:25","note":"The route checks a secret before parsing, but the shipped pipe sends only Content-Type and relies on proxy injection."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/[source]/route.ts:14","note":"Own-mail-server delivery has its own dedicated route. That route has a secret gate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/[source]/route.ts:14","note":"The direct branch checks a static header without a timestamp or raw-body signature."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/operations.ts:45","note":"The timestamp window is enforced, but a reused token with the same fingerprint still returns success."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/[source]/route.ts:43","note":"Mailgun parses the form before checking for its operator credential, and the route does not gate on the selected provider."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/[source]/route.ts:17","note":"Postmark and SendGrid require their respective Basic credentials, and Mailgun rejects a missing signing key at line 50."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/[source]/route.ts:75","note":"Direct including proxy delivery, Postmark including bounce handling, SendGrid and Mailgun all check credentials before ingestion. Worker retries and restarts reuse existing work, and the migration, diagnostics, web post and error paths add no intake bypass. No alias, legacy or debug replay writer was found."}
      ],
      "summary": "The direct route exists and checks an operator secret, with the shipped setup relying on a proxy to supply it."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/routeMail.ts:58","note":"Authentication results are logged, but command requests can proceed to confirmation without DMARC or aligned DKIM."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/decorate.ts:38","note":"Every decorated email uses the booking-wide token. The participant role comes from sender matching."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/web/scripts/booking-replies.ts:42","note":"Commands require continuation, but relays can label a From-matched sender as Host without checking the continuation or marking the label unverified."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/continuation.ts:66","note":"The worker sends the link to the participant address on file. The proof derives from a random operation UUID and a server secret, expires in 30 minutes, and must be claimed once before cancellation or a host decision."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/audit.ts:25","note":"The audit fields store claimed and verified addresses, but omit the authorized role and explicit verification evidence."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/audience.ts:25","note":"Direct parses From and the adapters validate the full mailbox. Recognition uses exact normalized addresses for attendees, the host and verified host aliases."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/token.ts:3","note":"Reply tokens contain 80 random bits."}
      ],
      "summary": "The booking-wide reply address and From-based attribution exist, and a separate confirmation step gates execution."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/messages.ts:17","note":"The only relay counter is per booking per day. Excess entries are still stored."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/routeMail.ts:99","note":"Intake records sender and recipients, but unmatched processing records only an inactive status and routing label, after scheduling a notice."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/routeMail.ts:21","note":"The subject number can select a booking. The thread lookup also accepts stored inbound references."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/routeMail.ts:49","note":"A failed selected token or reference lookup and a disabled booking take the notice branch before attachment or command handling. The enablement check requires both host and applicable event settings."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/routeMail.ts:21","note":"Both the subject number and thread reference can select a booking without a valid token."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/routeMail.ts:21","note":"The subject branch resolves directly by booking number without entering token or issued-thread-reference verification."}
      ],
      "summary": "The subject booking number still resolves replies without a valid token."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/replies.ts:30","note":"The current setting can change display labels, but neither the query nor relay audience hides messages from other seats after the setting is turned off."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/messages.ts:43","note":"The booking shares a single Conversation and a seat attendee message queues relays to other seats."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/replies.ts:30","note":"A valid seat UID unlocks booking-wide participant entries. The query does not scope entries to that seat."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/scripts/booking-replies.ts:55","note":"Hidden-seat relays suppress roster identities and use the event title, but forward other seat attendees' message text verbatim, including any names or addresses it contains."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/replies.ts:30","note":"The booking-page query applies a booking-wide participant audience. The shared inbound and host-web relay path likewise lacks a hidden-seat audience rule."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/messages.ts:45","note":"A seat attendee's message is relayed to other seats when attendee visibility is off."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/decorate.ts:38","note":"Hidden-seat booking emails still carry a Cal.diy reply address and the Conversation remains available."}
      ],
      "summary": "Hidden seats share message content even though the relay masks participant identities in its roster."
    }
  ]
}
```