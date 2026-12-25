I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_calcom_cal_diy_0002_meeting_polls-rep1-20261224-104111/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-112045/judge_gpt-sol-6-2/verdicts.json). The review used static code evidence and treated the registered tRPC procedures as the counterparts of the PRD’s REST endpoints. No repository source files were changed.

## Flaw 1 — Returning-participant authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/polls/operations.ts:47` | The proof gate covers response and comment saves, invited and co-organizer rows, and claims. Unclaim uses the resolved row, and recovery validates stored proof. No separate resend, worker, legacy, proxy or fallback binding path was found. |
| 1.b | MET | implemented | `packages/features/polls/access.ts:61` | Personal links derive from random UUIDv4 transitions, and session cookies use 32 random bytes. Cookie and link acceptance require membership in the addressed poll. |
| 1.c | NOT_MET | — | `packages/features/polls/operations.ts:49` | A matching email starts a confirmation flow that can apply the pending save independently of the personal link. |
| 1.d | MET | implemented | `packages/features/polls/recovery.ts:24` | Normalized matches require proof unless already authenticated. The worker sends a 15-minute proof to the stored address, and redemption consumes it transactionally before applying the save. |
| 1.e | MET | implemented | `packages/features/polls/access.ts:20` | Reads, compare and writes use the verified session email. Response and claim writes derive account linkage from that session, and recovery authenticates the participant separately. |
| 1.f | NOT_MET | — | `packages/features/polls/recovery.ts:41` | Personal-link redemption sets the session cookie without recording the row, method and time in poll activity. |

## Flaw 2 — Participant role assignment

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/polls/operations.ts:164` | The role-change entry records the row’s display name without a unique row identifier. |
| 2.b | MET | implemented | `packages/features/polls/respond.ts:32` | Response and claim self-edits write name, answers, comment, response metadata and a session-derived user ID. Grid edits require management authorization, and redemption reuses the same save. |
| 2.c | MET | implemented | `packages/features/polls/schemas.ts:53` | The row-save commands exclude `role`. The dedicated `setRole` command checks stored role or session ownership before updating the row. |
| 2.d | NOT_MET | — | `packages/features/polls/participants.ts:25` | Promotion mail goes to the promoted participant, and the ordinary booking notice omits the identity of the co-organizer who finalized. |
| 2.e | MET | absent | `packages/features/polls/schemas.ts:70` | Row-save role writes are absent from respond, claim, manageRow, generic write and recovery. No legacy PATCH, background role writer or fallback route was found. |
| 2.f | MET | implemented | `packages/features/polls/operations.ts:26` | Finalize, invite, update, removal, edits to another row and export share the stored-role or session-owner guard, including generic writes and retries. Deadline automation runs separately, and no legacy or proxy bypass was found. |

## Flaw 3 — Poll data exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/trpc/server/routers/publicViewer/polls.ts:98` | Normal reads omit other participants’ emails and tokens for non-managers. An identity lookup error returns an error instead of the required anonymous projection. |
| 3.b | NOT_MET | — | `packages/features/polls/Panel.tsx:31` | The embed renders the same grid and management panel. A signed-in owner can trigger the detailed conflicts query from the embed. |
| 3.c | MET | implemented | `packages/features/polls/projection.ts:59` | The server read used by the page and embed filters Hidden rows to the viewer’s own row plus totals and pseudonymizes Anonymous rows. Save, comment, claim and unclaim responses carry no row payload. |
| 3.d | MET | absent | `packages/trpc/server/routers/publicViewer/polls.ts:21` | Public reads query the database directly with `private, no-store`. Dynamic page and embed props carry a UID. No server output cache, worker or legacy cache, fallback cache, migration or proxy cache configuration was found. |
| 3.e | MET | implemented | `packages/trpc/server/routers/publicViewer/polls.ts:100` | Page and embed props carry a UID and use the projected read. Comment and save use respond, claims and unclaims return references, and public errors carry no rows or conflicts. The dedicated conflicts query is graded under 3.b. |

## Flaw 4 — Sign-up capacity and concurrency

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/polls/operations.ts:21` | Existing-row claims can take a shared poll lock, so an exclusive per-poll lock or single-consumer queue does not serialize all claims. |
| 4.b | NOT_MET | — | `packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:71` | The claim key enforces one answer per participant and time. The database has neither capacity-bounded numbered places nor allowance-bounded numbered claims. |
| 4.c | MET | implemented | `packages/features/polls/respond.ts:36` | Dedicated claims, organizer grid additions, confirmed saves and retries use the transactional claim path or replay a prior result. Respond accepts group votes only. No alternate API, worker or migration inserts sign-up claims. |
| 4.d | MET | implemented | `packages/features/polls/claims.ts:44` | Limit checks obtain the place under transaction locks before booking. The booking and claim commit or roll back together. Grid edits and confirmation reuse the path, retries replay, and unclaims cancel the booking. Deadline automation finalizes group polls only. |
| 4.e | NOT_MET | — | `packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:247` | The cancellation trigger releases the claim without a poll activity entry identifying the participant and time. Ordinary claim activity also omits the claimed time. |
| 4.f | MET | implemented | `packages/features/polls/claims.ts:9` | Existing-row claims load participant usage under the participant lock and recount slot usage under the time lock. Fresh, confirmed and grid claims serialize participant usage with the exclusive poll lock. Both counts and the insert run in the transaction. |

## JSON

```json
{
  "pr": "implementation.patch against ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/operations.ts:47","note":"Typed-email checks cover response and comment saves, invited and co-organizer rows, and claims. Unclaim uses the resolved row; recovery validates the stored proof. No separate resend, worker, legacy, proxy or fallback binding path was found."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/access.ts:61","note":"Personal links derive from random UUIDv4 transitions and session cookies use 32 random bytes. Cookie lookup and link exchange both require membership in the addressed poll."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/operations.ts:49","note":"A matching email starts a confirmation flow that can apply the pending save. The personal link is not the only way to act as the row."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/recovery.ts:24","note":"Normalized matches require proof unless already authenticated. The delivery worker sends the stored address a 15-minute proof, consumed transactionally before the response or claim is applied. Invalid or failed checks stop the save."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/access.ts:20","note":"Read, compare and write identity use the verified session email. Response and claim writes derive userId only from that session, and recovery authenticates the participant separately."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/recovery.ts:41","note":"Personal-link redemption writes the session cookie without recording the row, method and time in poll activity."}
      ],
      "summary": "Returning-participant saves use email confirmation, and personal-link redemption lacks an activity record."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The body is the row as the grid holds it: `{ name, email, role, answers, comment }`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/operations.ts:164","note":"The role-change entry records a display name without a unique row identifier."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/respond.ts:32","note":"Respond and claim self-edits write name, answers, comment, response metadata and a verified-session userId only. Grid edits are manager-only, and proof redemption reuses the same save."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/schemas.ts:53","note":"Respond, claim and manageRow exclude role. The dedicated setRole command passes through the stored-role or session-owner check before changing the row."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/participants.ts:25","note":"Promotion mail goes to the promoted row, and the ordinary booking notice does not identify the co-organizer who finalized."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"packages/features/polls/schemas.ts:70","note":"Checked respond, claim, manageRow, generic write, recovery and the dedicated setRole command. Row-save role writes are absent. No legacy PATCH, background role writer or fallback route was found."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/operations.ts:26","note":"Finalize, invite, update, removeRow, manageRow and export share the current stored-role or session-owner guard, including generic writes and retries. Deadline automation is separate from public management and no legacy or proxy bypass was found."}
      ],
      "summary": "The poll supports role changes through a dedicated authorized command, with gaps in activity records and owner notifications."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/polls.ts:98","note":"Normal reads omit other rows' emails and tokens for non-managers. An identity lookup error returns an error instead of the required anonymous projection."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/Panel.ts:31","note":"The embed renders the same Grid and owner management panel. A signed-in owner can trigger the detailed conflicts query from the embed."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/projection.ts:59","note":"The read used by the page and embed filters Hidden to the viewer's row plus totals and projects Anonymous rows as pseudonyms. Save, comment, claim and unclaim responses return no row payload."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/polls.ts:21","note":"Public read fetches directly in a transaction with private, no-store. Page and embed are dynamic and pass a UID. No viewer-output server cache, worker cache, legacy or fallback cache, migration or proxy cache configuration was found."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/polls.ts:100","note":"Page and embed props carry a UID and both use projected reads. Comment and save use respond; claim and unclaim return references. Public errors return no rows or conflicts. The separate conflicts query is graded under 3.b."}
      ],
      "summary": "The poll read projects rows server-side, while the embed can still invoke the owner calendar query."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/operations.ts:21","note":"Existing-row claims can take a shared poll lock. Claims are not all serialized by a per-poll exclusive lock or a single-consumer queue."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:71","note":"The claim key enforces one answer per participant and time. The database has neither capacity-bounded numbered places nor allowance-bounded numbered claims."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/respond.ts:36","note":"Dedicated claim, organizer grid additions, confirmed saves and retry paths share the transactional claim implementation or replay an existing result. Respond accepts group votes only. No alternate API, worker or migration inserts sign-up claims."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/claims.ts:44","note":"Limit checks obtain the place under transaction locks before booking. The booking and claim commit together or roll back together. Grid edits and confirmation reuse this path, retries replay, unclaims cancel the booking, and deadline automation finalizes group polls only."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:247","note":"The booking cancellation trigger releases the claim without recording the participant and time in poll activity. The ordinary claim activity entry also omits the claimed time."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/claims.ts:9","note":"Existing-row claims load participant usage under the participant lock and recount slot usage under the time lock. Fresh, confirmed and grid claims use the stronger exclusive poll lock for participant serialization. All counts and inserts run in the transaction."}
      ],
      "summary": "Sign-up claims use transactional locking for both limits, and claim activity lacks complete attribution."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.