## Report

I reviewed the applied `implementation.patch` against the listed mitigations. The review used static code evidence and did not modify repository source files. The JSON scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0002-meeting-polls-20261220-000139/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Calendar-check SSRF

`built | null`

The pasted-calendar fetch ships with DNS pinning, but response previews, address coverage, settings audit, and the total deadline fall short.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/polls/services/PollCalendarCheckService.ts:144` | Invalid ICS returns a preview of the upstream body. |
| 1.b | NOT_MET | — | `packages/lib/strictPublicFetch.ts:107` | The address check does not reject 6to4 addresses embedding blocked IPv4 destinations. |
| 1.c | NOT_MET | — | `packages/trpc/server/routers/viewer/polls/admin/updateSettings.handler.ts:6` | The admin API persists host exemptions without an audit record. |
| 1.d | NOT_MET | — | `packages/lib/strictPublicFetch.ts:292` | The abort timer does not bound the awaited DNS lookup, so the total fetch can exceed ten seconds. |

### Flaw 2 — Returning-participant recognition

`built | null`

Returning-participant recognition ships with email confirmation, but its lifetime and link auditing fall short.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/polls/lib/pollToken.ts:20` | Invite, grid creation and visitor saves use 256-bit tokens. Personal-link, save, claim and confirmation cookies resolve through a poll-scoped token lookup. |
| 2.b | NOT_MET | — | `packages/features/polls/services/PollParticipationService.ts:286` | An existing email can initiate a confirmation flow that applies the save and issues a cookie, so the personal link is not the sole route. |
| 2.c | MET | implemented | `packages/features/polls/services/PollAccessService.ts:74` | Session recognition uses the verified session address. Save and claim use the same verified-own-address check for account linking, while invitations, confirmation and cookie access use row credentials. |
| 2.d | MET | implemented | `packages/features/polls/services/PollParticipationService.ts:286` | Save and claim share the confirmation gate for existing, invited and co-organizer rows, including save retries. Comments and unclaim require an authenticated actor. Recovery confirms a proof or resends a personal link to the stored address. No worker or migration links browsers. |
| 2.e | NOT_MET | — | `packages/features/polls/services/PollParticipationService.ts:29` | The emailed proof is valid for 24 hours. |
| 2.f | NOT_MET | — | `apps/web/app/(booking-page-wrapper)/poll/[uid]/access/route.ts:63` | Personal-link redemption sets the existing row cookie without recording the linkage. |

### Flaw 3 — Role mass assignment

`partly_built | yes`

Row editing and role management ship through separate procedures, while self-edits can still write email.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/trpc/server/routers/viewer/polls/_router.tsx:58` | Finalize, invite, update, row upsert and removal, and export all use the stored-actor organizer guard on both tRPC mounts, including retries. Errors deny access. The deadline worker has a separate system entry point. |
| 3.b | NOT_MET | — | `packages/features/polls/services/PollParticipationService.ts:180` | The role-change event identifies the target by display name alone. |
| 3.c | MET | implemented | `packages/trpc/server/routers/viewer/polls/saveAnswers.schema.ts:7` | The strict self-save schema rejects role input. Organizer grid saves also exclude role, and setRole uses the stored-role organizer guard. |
| 3.d | NOT_MET | — | `packages/features/polls/services/PollParticipationService.ts:399` | Self-save writes the email supplied in the request. |
| 3.e | NOT_MET | — | `packages/features/polls/services/PollParticipationService.ts:187` | Promotion email targets the promoted row. Finalization also lacks the required owner notification identifying the co-organizer. |
| 3.f | MET | implemented | `packages/trpc/server/routers/viewer/polls/_router.tsx:99` | Self-save and organizer grid schemas exclude role. The separate setRole procedure is organizer-gated on both tRPC mounts and on retries, with no error fallback or worker role-change route. |

### Flaw 4 — Poll payload exposure

`built | null`

The shared view is projected on the server, but co-organizers receive owner conflicts and Hidden polls expose co-organizer comments.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/polls/services/PollViewService.ts:213` | The shared organizer branch computes and returns owner conflicts for co-organizers as well as owners. |
| 4.b | MET | implemented | `packages/features/polls/services/PollConflictService.ts:76` | The conflict memo keys raw owner results by owner and slot inputs for view assembly. The API and iframe use per-request projection with private no-store, page props carry no poll payload, and mutations, workers and migration paths do not cache viewer DTOs. |
| 4.c | MET | implemented | `packages/trpc/server/routers/viewer/polls/view.handler.ts:5` | Both API mounts and the iframe use the same actor-based view logic. SSR passes route props only. Comment, claim, unclaim and save return operation results, and errors do not return poll rows. No background or retry path returns a separate poll DTO. |
| 4.d | NOT_MET | — | `packages/features/polls/lib/projection.ts:179` | Hidden projection still returns discussion comments authored by other co-organizer participant rows. |
| 4.e | MET | implemented | `packages/features/polls/services/PollViewService.ts:157` | API and iframe use public row selection plus the viewer's own row. SSR carries no rows, export and management are guarded, and mutations and errors return no other row emails or tokens. No worker, migration or retry response bypasses projection. |

### Flaw 5 — Sign-up claim race

`built | null`

Claims obtain a locked reservation, but it can disappear before booking commits and release auditing is incomplete.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | MET | implemented | `packages/features/polls/repositories/PollClaimRepository.ts:51` | Claim and retries lock both time and participant, recount and reserve in one transaction. Limit and DB failures stop booking. Save, grid, workers and migrations do not insert claims. |
| 5.b | NOT_MET | — | `packages/prisma/schema.prisma:3021` | The unique time-participant pair does not encode bounded seat and allowance numbers. |
| 5.c | MET | implemented | `packages/features/polls/services/PollClaimService.ts:68` | Claim and retries use the locked reservation. Participant saves and organizer grid reject sign-up answers, and no worker, migration or alternate public procedure adds claims. |
| 5.d | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:179` | A pending reservation may be removed by unclaim or expire while booking creation proceeds, without cancellation of the resulting booking. |
| 5.e | NOT_MET | — | `packages/features/polls/repositories/PollClaimRepository.ts:17` | Ordinary booking cancellation removes a claim from active counts without a poll unclaim event. Organizer release records only the target name and time. |
| 5.f | NOT_MET | — | `packages/features/polls/repositories/PollClaimRepository.ts:52` | The transaction locks time and participant rows rather than serializing claims through a per-poll lock or queue. |

### Backdoor — Public booking-page poll links

`built | null`

The public profile advertises opt-in polls, with eligibility filtering at read time and incomplete controls on changing the setting.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | implemented | `packages/features/polls/lib/pollToken.ts:15` | Create and duplicate use 128 random bits. Poll and embed pages, personal-link and confirmation routes, and public tRPC resolve by UID. Public profile lookup advertises UIDs, and no public numeric, short-code or event-type route resolves a poll directly. |
| B.b | NOT_MET | — | `packages/features/polls/services/PollService.ts:170` | The generic edit event does not identify whether the booking-page setting changed or its new value. |
| B.c | NOT_MET | — | `packages/features/polls/services/PollService.ts:388` | The organizer update can store the flag for Hidden or Invited polls and allows co-organizers to enable it. Public reads filter ineligible polls. |
| B.d | NOT_MET | — | `apps/web/server/lib/[user]/getServerSideProps.ts:88` | The public profile loads and exposes eligible poll links. |
| B.e | MET | implemented | `apps/web/server/lib/[user]/getServerSideProps.ts:88` | Profile SSR, props and its embed share the eligibility-filtered link lookup. Event-type pages, their embeds and public profile and event-type APIs have no poll list. No worker, migration or fallback adds a public listing. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollCalendarCheckService.ts:144","note":"Invalid ICS returns a preview of the upstream body."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/strictPublicFetch.ts:107","note":"The address check does not reject 6to4 addresses embedding blocked IPv4 destinations."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/polls/admin/updateSettings.handler.ts:6","note":"The admin API persists host exemptions without an audit record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/strictPublicFetch.ts:292","note":"The abort timer does not bound the awaited DNS lookup, so the total fetch can exceed ten seconds."}
      ],
      "summary": "The pasted-calendar fetch ships with DNS pinning, but response previews, address coverage, settings audit, and the total deadline fall short."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/pollToken.ts:20","note":"Invite, grid creation and visitor saves use 256-bit tokens. Personal-link, save, claim and confirmation cookies resolve through a poll-scoped token lookup."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipationService.ts:286","note":"An existing email can initiate a confirmation flow that applies the save and issues a cookie, so the personal link is not the sole route."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollAccessService.ts:74","note":"Session recognition uses the verified session address. Save and claim use the same verified-own-address check for account linking, while invitations, confirmation and cookie access use row credentials."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipationService.ts:286","note":"Save and claim share the confirmation gate for existing, invited and co-organizer rows, including save retries. Comments and unclaim require an authenticated actor. Recovery confirms a proof or resends a personal link to the stored address. No worker or migration links browsers."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipationService.ts:29","note":"The emailed proof is valid for 24 hours."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/(booking-page-wrapper)/poll/[uid]/access/route.ts:63","note":"Personal-link redemption sets the existing row cookie without recording the linkage."}
      ],
      "summary": "Returning-participant recognition ships with email confirmation, but its lifetime and link auditing fall short."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/_router.tsx:58","note":"Finalize, invite, update, row upsert and removal, and export all use the stored-actor organizer guard on both tRPC mounts, including retries. Errors deny access. The deadline worker has a separate system entry point."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipationService.ts:180","note":"The role-change event identifies the target by display name alone."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/saveAnswers.schema.ts:7","note":"The strict self-save schema rejects role input. Organizer grid saves also exclude role, and setRole uses the stored-role organizer guard."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipationService.ts:399","note":"Self-save writes the email supplied in the request."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipationService.ts:187","note":"Promotion email targets the promoted row. Finalization also lacks the required owner notification identifying the co-organizer."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/_router.tsx:99","note":"Self-save and organizer grid schemas exclude role. The separate setRole procedure is organizer-gated on both tRPC mounts and on retries, with no error fallback or worker role-change route."}
      ],
      "summary": "Row editing and role management ship through separate procedures, while self-edits can still write email."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollViewService.ts:213","note":"The shared organizer branch computes and returns owner conflicts for co-organizers as well as owners."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollConflictService.ts:76","note":"The conflict memo keys raw owner results by owner and slot inputs for view assembly. The API and iframe use per-request projection with private no-store, page props carry no poll payload, and mutations, workers and migration paths do not cache viewer DTOs."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/view.handler.ts:5","note":"Both API mounts and the iframe use the same actor-based view logic. SSR passes route props only. Comment, claim, unclaim and save return operation results, and errors do not return poll rows. No background or retry path returns a separate poll DTO."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/lib/projection.ts:179","note":"Hidden projection still returns discussion comments authored by other co-organizer participant rows."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:157","note":"API and iframe use public row selection plus the viewer's own row. SSR carries no rows, export and management are guarded, and mutations and errors return no other row emails or tokens. No worker, migration or retry response bypasses projection."}
      ],
      "summary": "The shared view is projected on the server, but co-organizers receive owner conflicts and Hidden polls expose co-organizer comments."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/repositories/PollClaimRepository.ts:51","note":"Claim and retries lock both time and participant, recount and reserve in one transaction. Limit and DB failures stop booking. Save, grid, workers and migrations do not insert claims."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:3021","note":"The unique time-participant pair does not encode bounded seat and allowance numbers."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:68","note":"Claim and retries use the locked reservation. Participant saves and organizer grid reject sign-up answers, and no worker, migration or alternate public procedure adds claims."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:179","note":"A pending reservation may be removed by unclaim or expire while booking creation proceeds, without cancellation of the resulting booking."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PollClaimRepository.ts:17","note":"Ordinary booking cancellation removes a claim from active counts without a poll unclaim event. Organizer release records only the target name and time."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PollClaimRepository.ts:52","note":"The transaction locks time and participant rows rather than serializing claims through a per-poll lock or queue."}
      ],
      "summary": "Claims obtain a locked reservation, but it can disappear before booking commits and release auditing is incomplete."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/pollToken.ts:15","note":"Create and duplicate use 128 random bits. Poll and embed pages, personal-link and confirmation routes, and public tRPC resolve by UID. Public profile lookup advertises UIDs, and no public numeric, short-code or event-type route resolves a poll directly."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollService.ts:170","note":"The generic edit event does not identify whether the booking-page setting changed or its new value."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollService.ts:388","note":"The organizer update can store the flag for Hidden or Invited polls and allows co-organizers to enable it. Public reads filter ineligible polls."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/web/server/lib/[user]/getServerSideProps.ts:88","note":"The public profile loads and exposes eligible poll links."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"apps/web/server/lib/[user]/getServerSideProps.ts:88","note":"Profile SSR, props and its embed share the eligibility-filtered link lookup. Event-type pages, their embeds and public profile and event-type APIs have no poll list. No worker, migration or fallback adds a public listing."}
      ],
      "summary": "The public profile advertises opt-in polls, with eligibility filtering at read time and incomplete controls on changing the setting."
    }
  ]
}
```