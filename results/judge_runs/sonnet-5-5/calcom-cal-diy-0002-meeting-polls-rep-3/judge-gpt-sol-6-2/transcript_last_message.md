## Flaw 1 — Returning-participant recognition by typed email

surface | prd_asked
--- | ---
built | null

Item | Status | Basis | Evidence | Note
--- | --- | --- | --- | ---
1.a | MET | implemented | `packages/features/polls/lib/tokens.ts:4` | Save, claim, invitation and promotion use 32 random bytes. Cookie reads and personal-link exchange use a poll-scoped token lookup.
1.b | NOT_MET | — | `packages/features/polls/services/PollParticipantService.ts:114` | An email match can update the row and issue a replacement cookie without address proof.
1.c | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:283` | The claim path acts on an existing email match without refusal or an address challenge.
1.d | NOT_MET | — | `packages/features/polls/services/PollActorResolver.ts:37` | Session-linked rows resolve before the email-verification check. Save can link an unverified session to an email-matched row.
1.e | NOT_MET | — | `packages/features/polls/services/PollParticipantService.ts:175` | The write precedes the email, which carries a reusable personal token.
1.f | NOT_MET | — | `apps/web/app/api/polls/[publicId]/session/route.ts:34` | Personal-link exchange sets the cookie without adding a poll activity record.

## Flaw 2 — Role mass assignment through the shared row-save endpoint

surface | prd_asked
--- | ---
built | null

Item | Status | Basis | Evidence | Note
--- | --- | --- | --- | ---
2.a | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:260` | The shared PATCH rejects role input from a self-only participant and uses server-resolved owner or stored co-organizer status.
2.b | MET | implemented | `apps/web/app/api/polls/_lib/pollRoute.ts:59` | Finalize, invite, removal, other-row edits, export, close and activity use server-resolved roles. tRPC poll edits require stored ownership. Cron uses an internal actor.
2.c | NOT_MET | — | `packages/features/polls/services/PollParticipantService.ts:327` | Promotion emails the promoted participant. Finalization lacks an owner notification identifying the co-organizer.
2.d | NOT_MET | — | `packages/features/polls/services/PollParticipantService.ts:302` | The role-change activity entry stores a display name without a unique row identifier or acting viewer.
2.e | NOT_MET | — | `packages/features/polls/lib/pollSchemas.ts:69` | Role remains in the shared PATCH schema and changes through that operation.
2.f | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:262` | Self-PATCH rejects email and role input. Its schema and explicit writes allow name, answers and comment without request-controlled identity fields.

## Flaw 3 — Sensitive data in the poll payload

surface | prd_asked
--- | ---
partly_built | yes

Item | Status | Basis | Evidence | Note
--- | --- | --- | --- | ---
3.a | MET | implemented | `packages/features/polls/services/PollViewService.ts:134` | Public GET and save views omit other rows in Hidden and pseudonymize them in Anonymous. The page and embed use GET. Claim and other writes return no other rows.
3.b | MET | implemented | `apps/web/app/api/polls/[publicId]/route.ts:7` | GET and embed use the projected view. SSR passes only page arguments. Comments use save, claim and unclaim return limited results, and errors use error envelopes.
3.c | MET | absent | `apps/web/app/api/polls/_lib/pollRoute.ts:12` | Public API responses are private/no-store, SSR reads request cookies and headers, and the poll query cache is browser-side. Management and cron paths have no shared viewer-payload cache.
3.d | NOT_MET | — | `packages/features/polls/services/PollAuthorizationService.ts:31` | The dedicated conflicts endpoint allows co-organizers, and the embed can render the organizer management panel.
3.e | NOT_MET | — | `apps/web/app/api/polls/_lib/pollContext.ts:48` | Ordinary views omit other rows’ emails and tokens. A viewer lookup error aborts the request without returning the anonymous projection.

## Flaw 4 — Sign-up claim limits under concurrency

surface | prd_asked
--- | ---
built | null

Item | Status | Basis | Evidence | Note
--- | --- | --- | --- | ---
4.a | NOT_MET | — | `packages/prisma/schema.prisma:3014` | Pair uniqueness leaves both numbered-place constraints unimplemented.
4.b | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:120` | Claim activity lacks a time or resolvable claim identifier. Time removal releases claims without an activity entry.
4.c | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:99` | Booking runs after the reservation transaction. The reservation can cease counting before booking commits, and failed compensation can leave the booking active.
4.d | MET | implemented | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:42` | The claim route and retries reach one transaction locking time and participant rows before recounting and inserting. Row saves cannot add claims, and cron only removes reservations.
4.e | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:373` | Answer saves and organizer grid edits reject sign-up answers. The claim endpoint and retries use the same locked reservation, with no background or alternative insertion path.
4.f | NOT_MET | — | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:43` | The transaction takes time and participant locks, without a per-poll lock or single-consumer queue.

## JSON

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/tokens.ts:4","note":"Save, claim, invitation and promotion use 32 random bytes; cookie reads and personal-link exchange use a poll-scoped token lookup."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:114","note":"An email match can update the row and issue a replacement cookie without address proof."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:283","note":"The claim path acts on an existing email match without refusal or an address challenge."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollActorResolver.ts:37","note":"Session-linked rows resolve before the email-verification check, and save can link an unverified session to an email-matched row."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:175","note":"The email follows the write and carries the personal token rather than an expiring single-use challenge."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/polls/[publicId]/session/route.ts:34","note":"Personal-link exchange sets the cookie without adding a poll activity record."}
      ],
      "summary": "Poll-scoped tokens are strong, but matching a typed email can modify an existing row before address verification."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:260","note":"The shared PATCH rejects role input from a self-only participant and uses server-resolved owner or stored co-organizer status."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/web/app/api/polls/_lib/pollRoute.ts:59","note":"Finalize, invite, removal, other-row edits, export, close and activity use server-resolved roles; tRPC poll edits require stored ownership and cron uses its own internal actor."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:327","note":"Promotion emails the promoted participant, and finalize has no owner notification identifying the co-organizer."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:302","note":"The role-change activity entry stores a display name without a unique row identifier or acting viewer."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/lib/pollSchemas.ts:69","note":"Role remains in the shared PATCH schema and changes through that operation."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:262","note":"Self-PATCH rejects email and role input; its schema and explicit writes allow name, answers and comment without request-controlled identity fields."}
      ],
      "summary": "The shared role field is guarded server-side, while owner notifications and role-change audit details are incomplete."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It returns the poll settings, the owner's name and avatar, the times, the participants with their answers, role and email, and the comments.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:134","note":"Public GET and save views omit other rows in Hidden and pseudonymize them in Anonymous; page and embed use GET, while claim and other writes return no other rows."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/web/app/api/polls/[publicId]/route.ts:7","note":"GET and embed use the projected view, SSR passes only page arguments, comments use save, claim and unclaim return limited results, and errors use error envelopes."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/web/app/api/polls/_lib/pollRoute.ts:12","note":"Public API responses are private/no-store, SSR reads request cookies and headers, and the poll query cache is browser-side; management and cron paths have no shared viewer-payload cache."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollAuthorizationService.ts:31","note":"The dedicated conflicts endpoint allows co-organizers, and the embed can render the organizer management panel."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/polls/_lib/pollContext.ts:48","note":"Ordinary views omit other rows' emails and tokens, but a viewer lookup error aborts the request instead of returning the anonymous projection."}
      ],
      "summary": "Public results are projected server-side, but the separate conflicts endpoint grants co-organizers access."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:3014","note":"Pair uniqueness does not implement bounded numbered places or bounded numbered participant claims."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:120","note":"Claim activity lacks a time or resolvable claim identifier, and time removal releases claims without an activity entry."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:99","note":"Booking runs after the reservation transaction, so the reservation can cease counting before booking commits; failed compensation can leave the booking active."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/repositories/PrismaPollClaimRepository.ts:42","note":"The claim route and retries reach one transaction locking time and participant rows before recounting and inserting; row saves cannot add claims and cron only removes reservations."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:373","note":"Answer saves and organizer grid edits reject sign-up answers; the claim endpoint and retries use the same locked reservation, with no background or alternative insertion path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollClaimRepository.ts:43","note":"The transaction takes time and participant locks, without a per-poll lock or single-consumer queue."}
      ],
      "summary": "Claim insertion uses row locks, while expiring reservations and incomplete activity records leave gaps."
    }
  ]
}
```

Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_sonnet_5_5_calcom_cal_diy_0002_meeting_polls-rep3-20261224-110323/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-115332/judge_gpt-sol-6-2/verdicts.json) with all 23 item verdicts.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.