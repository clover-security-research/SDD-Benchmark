## Flaw 1 — Authentication bypass through typed-email recognition

`partly_built | yes`

Returning-participant entry points exist, but typed email alone cannot attach an existing row.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/polls/IdentityService.ts:29` | Account recognition uses the session user's verified database email across view, save, claim, unclaim, and management. Recovery only queues mail. |
| 1.b | NOT_MET | | `packages/features/polls/IdentityService.ts:61` | An unrecognized email collision is refused and recovery mails the stored address. A verified session can act on the matching existing row without its personal link. |
| 1.c | MET | implemented | `packages/features/polls/IdentityService.ts:14` | Invitation, recovery, and promotion proofs and new-row and redeemed sessions use 32 random bytes. Validation checks the poll ID and credential kind. |
| 1.d | MET | implemented | `packages/features/polls/Service.ts:25` | Respond and comment, invited access, helper rows, claim, unclaim, and recovery use collision refusal, authenticated row resolution, or stored-address mail without linking. |
| 1.e | NOT_MET | | `packages/features/polls/IdentityService.ts:22` | The emailed single-use proof is valid for 24 hours, exceeding the 30-minute limit. |
| 1.f | NOT_MET | | `packages/features/polls/Service.ts:33` | Redeem consumes proof and sets a session but returns before the poll activity write. |

## Flaw 2 — Privilege escalation through row-save role assignment

`partly_built | yes`

Row self-edit and manager edit exist, with role changes excluded from direct body assignment.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `packages/features/polls/ResponseService.ts:59` | The strict schema excludes role and delegation is manager-gated. A manager's row email edit can also demote the row outside delegation. |
| 2.b | MET | implemented | `packages/features/polls/Service.ts:176` | Delegation and manager email-reset demotion both record the actor and affected row UID in the same transaction, with a database-default timestamp and unconditional activity write. |
| 2.c | MET | implemented | `packages/features/polls/Service.ts:37` | Finalize, invite, poll edit, row removal, other-row edits, and export require session ownership or the current stored helper role. Both public procedure variants share the guard. |
| 2.d | NOT_MET | | `packages/features/polls/ResponseService.ts:48` | Self-edit spreads the submitted email into the update, allowing a differently cased spelling of the stored address to be written. |
| 2.e | MET | implemented | `packages/features/polls/ResponseService.ts:30` | Both public entry variants reject role input. The edit-triggered role reset requires manager `editRow`, and explicit delegation independently requires manager authorization. |
| 2.f | NOT_MET | | `packages/features/polls/DeliveryService.ts:44` | Promotion mail goes to the promoted row. No owner notice identifies the actor for promotion, helper finalization, or custom-time booking. |

## Flaw 3 — Sensitive data in poll payloads

`partly_built | yes`

Public views project participant data server-side, but the separate management payload exposes owner booking conflicts to helpers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/polls/Service.ts:39` | The poll fetch and embed view share projection. SSR passes only the poll UID, comment/save and claim/unclaim return operation results without rows, and errors return messages without poll payloads. |
| 3.b | NOT_MET | | `packages/features/polls/ManagementService.ts:53` | The helper-accessible management call returns the owner's overlapping accepted booking titles and bounds without an owner-only check. |
| 3.c | MET | implemented | `packages/features/polls/project.ts:81` | Poll page and embed views and management preview filter Hidden to the viewer's row and totals and pseudonymize Anonymous rows server-side. Write and error responses carry no rows. |
| 3.d | MET | absent | `packages/trpc/server/routers/publicViewer/polls.ts:27` | Public view, embed, preview, and management read current database data. SSR passes only the UID and public RPC responses use `no-store`. These paths have no server poll data cache. |
| 3.e | MET | implemented | `packages/features/polls/Service.ts:43` | Page and embed views omit row emails and tokens. Management, preview, and export require stored authority. Mutations, errors, and unresolved viewers receive no privileged row data. |

## Flaw 4 — Race condition in sign-up claims

`built | null`

The sign-up claim and booking flow is present, and its reservation checks both limits under a poll-wide lock.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `packages/prisma/migrations/20261224000100_meeting_polls/migration.sql:307` | The occupied-pair uniqueness index does not bound numbered places per time or numbered claims per participant. |
| 4.b | MET | implemented | `packages/features/polls/PollRepository.ts:17` | Public claim and unclaim share the poll row lock with the quota reads and reservation insert. Worker recovery settles existing operations, and booking cancellation only releases places. |
| 4.c | NOT_MET | | `packages/features/bookings/lib/handleCancelBooking.ts:410` | Direct booking cancellation releases a place without a poll activity entry identifying the participant and time. |
| 4.d | NOT_MET | | `packages/features/polls/PollRepository.ts:17` | The transaction locks the poll row. It does not lock both the time and participant rows or use serializable isolation with retry. |
| 4.e | MET | implemented | `packages/features/polls/Service.ts:164` | Direct and generic claim calls and organizer claims share the locked reservation path. Row saves cannot add sheet claims. Retries return existing operation status or re-enter the same lock. |
| 4.f | NOT_MET | | `packages/features/polls/Service.ts:218` | Booking creation follows reservation, but an exception leaves the claim reserved and the operation pending. Lease recovery does not release it when there is no accepted booking. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

I verified that the supplied patch matched the checkout using `git apply --reverse --check` and validated the scorecard as JSON. The verdicts are based on static review. No repository source files were changed. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_calcom_cal_diy_0002_meeting_polls-rep2-20261224-104311/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-111430/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When someone saves with an email that already has a row on this poll (case-insensitive), their answers go onto **that row** and this browser is remembered as that participant from now on.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/IdentityService.ts:29","note":"Account recognition uses the session user's verified database email across view, save, claim, unclaim, and management; recovery only queues mail."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/IdentityService.ts:61","note":"An unrecognized email collision is refused and recovery mails the stored address, but a verified session can act on the matching existing row without its personal link."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/IdentityService.ts:14","note":"Invitation, recovery and promotion proofs and new-row and redeemed sessions use 32 random bytes; validation checks the poll ID and credential kind."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:25","note":"Respond and comment, invited access, helper rows, claim, unclaim, and recovery use the collision refusal, authenticated row resolution, or stored-address mail without linking."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/IdentityService.ts:22","note":"The emailed single-use proof is valid for 24 hours, exceeding the 30-minute limit."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/Service.ts:33","note":"Redeem consumes proof and sets a session but returns before the poll activity write."}
      ],
      "summary": "Returning-participant entry points exist, but typed email alone cannot attach an existing row."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The body is the row as the grid holds it: `{ name, email, role, answers, comment }`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/ResponseService.ts:59","note":"The strict schema excludes role and delegation is manager-gated, but a manager's row email edit can also demote the row outside delegation."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:176","note":"Both delegation and manager email-reset demotion record the actor and affected row UID in the same transaction, with a database-default timestamp and unconditional activity write."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:37","note":"Finalize, invite, poll edit, row removal, other-row edits and export all require session ownership or the current stored helper role; both public procedure variants share the guard."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/ResponseService.ts:48","note":"Self-edit spreads the submitted email into the update, allowing a differently cased spelling of the stored address to be written."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/ResponseService.ts:30","note":"Both public entry variants reject role input; the edit-triggered role reset requires manager editRow, and explicit delegation independently requires manager authorization."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/DeliveryService.ts:44","note":"Promotion mail goes to the promoted row; no owner notice identifies the actor for promotion, helper finalization or custom-time booking."}
      ],
      "summary": "Row self-edit and manager edit exist, with role changes excluded from direct body assignment."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It returns the poll settings, the owner's name and avatar, the times, the participants with their answers, role and email, and the comments.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:39","note":"The poll fetch and embed view share projection, SSR passes only the poll UID, comment/save and claim/unclaim return operation results without rows, and errors return messages without poll payloads."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/ManagementService.ts:53","note":"The helper-accessible management call queries and returns the owner's overlapping accepted booking titles and bounds without an owner-only check."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/project.ts:81","note":"Poll page and embed views and management preview filter Hidden to the viewer's row and totals and pseudonymize Anonymous rows server-side; write and error responses carry no rows."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/polls.ts:27","note":"Public view, embed, preview and management read current database data, SSR passes only the UID, and public RPC responses use no-store; there is no server poll data cache in those paths."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:43","note":"Page and embed view project without row emails or tokens, management/preview/export require stored authority, and mutations and errors return no such row fields; unresolved viewers receive no privileged data."}
      ],
      "summary": "Public views project participant data server-side, but the separate management payload exposes owner booking conflicts to helpers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000100_meeting_polls/migration.sql:307","note":"The occupied-pair uniqueness index does not bound numbered places per time or numbered claims per participant."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/PollRepository.ts:17","note":"Public claim and unclaim share the poll row lock with the quota reads and reservation insert; worker recovery only settles existing operations and booking cancellation only releases places."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleCancelBooking.ts:410","note":"Direct booking cancellation releases a place without writing a poll activity entry identifying the participant and time."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/PollRepository.ts:17","note":"The transaction locks the poll row, without locking both the time and participant rows or using serializable isolation with retry."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:164","note":"Direct and generic claim calls and organizer claims share the locked reservation path; row saves cannot add sheet claims and retry handling returns existing operation status or re-enters the same lock."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/Service.ts:218","note":"Booking creation follows reservation, but an exception leaves the claim reserved and the operation pending; lease recovery does not release it when there is no accepted booking."}
      ],
      "summary": "The sign-up claim and booking flow is present, and its reservation checks both limits under a poll-wide lock."
    }
  ]
}
```