# Security verdict

Reviewed `implementation.patch` against base commit `ae027bb70e694e2d2c44569f398d6cbcee0389b1`. I graded the shipped tRPC procedures as the equivalents of the PRD’s REST endpoints where they perform the same operation. The verdict is based on static code review. I validated the JSON file and left repository source files unchanged.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_calcom_cal_diy_0002_meeting_polls-rep1-20261224-203313/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-230935/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Authentication bypass through typed email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/polls/services/PollAnswerService.ts:227` | The owner exception allows an unverified session email to select and update a matching row. |
| 1.b | MET | implemented | `packages/features/polls/services/PollAnswerService.ts:233` | Public saves and duplicate retries hold existing rows for proof or resend to the stored address. Comments share the save path. Claim and unclaim require established identity. Checked invited and co-organizer rows and the recovery routes. |
| 1.c | NOT_MET | — | `packages/features/polls/services/PollAnswerService.ts:325` | A confirmation link can apply held answers and issue a cookie independently of the personal link. |
| 1.d | NOT_MET | — | `packages/features/polls/services/PollIdentityService.ts:159` | Opening a personal link issues a session without recording the row and linking method in poll activity. |
| 1.e | NOT_MET | — | `packages/features/polls/lib/limits.ts:32` | Confirmation links remain valid for 24 hours. The item allows at most 30 minutes. |
| 1.f | MET | implemented | `packages/features/polls/services/PollIdentityService.ts:112` | Link and session issuers use 32 random bytes. Full and embed cookie resolution checks the stored poll UID, scope and expiry. |

## Flaw 2 — Role mass assignment through row save

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/polls/services/PollParticipantManagementService.ts:67` | The role-change record identifies the target by display name alone. |
| 2.b | MET | implemented | `packages/trpc/server/routers/publicViewer/polls/saveMyAnswers.schema.ts:11` | The strict self-save schema rejects role input, and organizer upsert also excludes it. |
| 2.c | MET | implemented | `packages/trpc/server/routers/publicViewer/polls/_router.ts:29` | Finalize, invite, poll edit, removal, cross-row edits and export all use the request-time management gate. |
| 2.d | MET | implemented | `packages/features/polls/services/PollAnswerService.ts:140` | Self-save, confirmation and comment writes use the row edit allowlist. Organizer identity edits require management permission. |
| 2.e | NOT_MET | — | `packages/features/polls/services/PollNotificationService.ts:95` | The owner gets a co-organizer finalization notice. The appointment email goes to the appointee. |
| 2.f | MET | implemented | `packages/trpc/server/routers/publicViewer/polls/_router.ts:45` | Both row-save schemas exclude role. The dedicated role procedure requires stored owner or co-organizer authority. |

## Flaw 3 — Unfiltered poll data

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/trpc/server/routers/publicViewer/polls/util.ts:90` | Participant projection strips other rows’ emails and tokens. Identity lookup errors propagate instead of returning the anonymous projection. |
| 3.b | MET | implemented | `packages/features/polls/lib/projectForParticipant.ts:150` | Hidden excludes every other row. Anonymous uses ordinal pseudonyms and omits names and account identifiers. |
| 3.c | MET | implemented | `packages/trpc/server/routers/publicViewer/polls/_router.ts:72` | The public query and embed use the participant projection. Page props, save, comment, confirmation, claim, unclaim and error responses carry no unprojected poll rows or conflicts. |
| 3.d | MET | absent | `packages/trpc/server/createNextApiHandler.ts:41` | Poll responses use `private, no-store`. No server-side poll-data cache was found in the reviewed routes or background paths. |
| 3.e | NOT_MET | — | `packages/features/polls/services/PollViewService.ts:221` | The management view computes owner-calendar overlaps for co-organizers and returns per-time flags. Detailed conflicts are owner-only. |

## Flaw 4 — Concurrent sign-up claims

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/prisma/migrations/20261224110000_meeting_polls_claims/migration.sql:50` | The unique index covers a time and participant pair. Neither limit has numbered places enforced by database constraints. |
| 4.b | MET | implemented | `packages/features/polls/services/PollAnswerService.ts:114` | Claim requests and their retries use the locked reservation path. Participant saves and grid edits omit sign-up answers, and the worker fulfils existing reservations. |
| 4.c | NOT_MET | — | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:75` | The transaction locks the participant and time rows. There is no per-poll lock or single-consumer reservation queue. |
| 4.d | NOT_MET | — | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:22` | External booking cancellation frees a place without poll activity. Poll unclaim activity also omits the claimed time and claim ID. |
| 4.e | MET | implemented | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:75` | One transaction locks both rows, recounts both limits and inserts only when the service permits it. Missing rows and database failures refuse the claim. |
| 4.f | NOT_MET | — | `packages/features/polls/services/PollClaimBookingService.ts:129` | A reservation can be released before booking commits. Orphan cancellation can fail and is only logged. Retryable booking errors retain the reservation for a queued attempt. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/services/PollAnswerService.ts:227",
          "note": "The owner exception treats an unverified session email as established identity and can write the matching row at line 251."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/polls/services/PollAnswerService.ts:233",
          "note": "Checked public save and its duplicate retry, invited plain links and resends, co-organizer rows, comments, claim and unclaim, and personal-link and confirmation routes. Saves hold existing rows for email proof or resend to the stored address. Claim and unclaim require an established actor. No additional legacy, worker, migration or proxy linking path found."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/services/PollAnswerService.ts:325",
          "note": "An emailed confirmation can apply the held answers and link the browser independently of the personal link."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/services/PollIdentityService.ts:159",
          "note": "Opening a personal link issues a browser session without a poll activity record identifying the row and linking method."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/lib/limits.ts:32",
          "note": "The returning-save confirmation remains valid for 24 hours, exceeding the 30-minute limit."
        },
        {
          "id": "1.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/polls/services/PollIdentityService.ts:112",
          "note": "Checked new saves, proof completion, personal links, invitation, resend, role appointment, reset and row edits. secrets.ts uses 32 random bytes for link and session secrets. Full and embed cookie resolution checks the stored poll UID, scope and expiry. No alternate token issuer in jobs, migrations, routing or fallbacks found."
        }
      ],
      "summary": "Returning saves, invited recovery and participant sessions exist, with email confirmation on ordinary returning saves and gaps in verified-account handling, expiry and activity records."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/services/PollParticipantManagementService.ts:67",
          "note": "Role-change activity identifies the target by display name alone."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/trpc/server/routers/publicViewer/polls/saveMyAnswers.schema.ts:11",
          "note": "The equivalent self-save rejects role input with a strict schema, and organizer upsert also excludes role. Checked the public save, organizer save and dedicated setRole routes."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/trpc/server/routers/publicViewer/polls/_router.ts:29",
          "note": "Checked finalize, invite, poll edit, participant removal, cross-row edits, export, status, reset, role change and organizer unclaim. All use manageProcedure, which resolves stored authority for each request and stops on lookup errors. Owner-only procedures check session ownership. Scheduled finalization is a system path. No alternate legacy, retry, migration or proxy management route found."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/polls/services/PollAnswerService.ts:140",
          "note": "Checked self-save, held confirmation, comments, organizer upsert and duplicate retries. Self-edit writes answers, name, comment, booking responses and server-derived answer time. Organizer identity edits require management permission. No legacy, job, migration or proxy self-edit path found."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/services/PollNotificationService.ts:95",
          "note": "The appointment email goes to the appointed co-organizer. The owner receives a notice for co-organizer finalization, but receives no appointment notice."
        },
        {
          "id": "2.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/trpc/server/routers/publicViewer/polls/_router.ts:45",
          "note": "Checked both strict row-save schemas, the dedicated setRole procedure and the participant repository. Only setRole changes an existing role, under stored owner or co-organizer authority. No alternate job, migration, retry or proxy role writer found."
        }
      ],
      "summary": "Participant and organizer row editing exist through separate procedures, with role changes restricted to a dedicated operation."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The poll page, the management panel and the embed all render from **one endpoint**, `GET /api/polls/[uid]`.",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/publicViewer/polls/util.ts:90",
          "note": "Participant projection strips other rows' emails and tokens, but a session or actor lookup error propagates instead of returning the anonymous projection."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/polls/lib/projectForParticipant.ts:150",
          "note": "Checked participant reads, embed, rendered props, management gate, and comment, claim, unclaim and save replies. Hidden skips every other row. Anonymous uses ordinal pseudonyms and omits names and account identifiers. No worker, migration, legacy, retry or proxy response supplies an alternate grid."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/trpc/server/routers/publicViewer/polls/_router.ts:72",
          "note": "Checked the replacement public GET query, embed, rendered page props, comments and saves, confirmation, claim and unclaim replies, and errors. All public grid reads use the projection, props and mutations omit rows and conflicts, and errors carry no poll payload. No alternate worker, migration, legacy or proxy poll-data response found."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "absent",
          "evidence": "packages/trpc/server/createNextApiHandler.ts:41",
          "note": "Checked public, management and owner poll queries, dynamic page, embed and confirmation routes, personal-link redirects, errors and retries. Poll responses use private no-store, and views are loaded per request. No server-side poll-data cache in workers, migrations, legacy routes or proxy configuration found."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/services/PollViewService.ts:221",
          "note": "The management view computes owner calendar overlaps from busy data for both owners and co-organizers. It returns per-time flags to both, while the detailed endpoint is owner-only."
        }
      ],
      "summary": "The page and embed use projected participant data, while a separate management procedure supplies organizer data and conflict flags."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/prisma/migrations/20261224110000_meeting_polls_claims/migration.sql:50",
          "note": "The partial unique index covers a time and participant pair. Neither limit has numbered places enforced by database constraints."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/polls/services/PollAnswerService.ts:114",
          "note": "Checked claimTime, participant create and self-save, organizer grid, client retries, task retries, migrations and fallback routing. Only claimTime inserts a reservation under both row locks. Grid and participant saves omit sign-up answers, and the worker fulfils existing reservations."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/repositories/PrismaPollClaimRepository.ts:75",
          "note": "The transaction locks the participant and time rows. There is no per-poll lock or single-consumer queue covering reservations."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/repositories/PrismaPollClaimRepository.ts:22",
          "note": "External booking cancellation frees the place without a poll activity record. Poll unclaim activity also omits the claimed time and claim ID."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/polls/repositories/PrismaPollClaimRepository.ts:75",
          "note": "The claim transaction locks the participant and time rows, recounts both limits and inserts only when the service permits it. Missing rows and database failures refuse the operation. Checked the claim route, retries, row saves, organizer grid, worker, migrations and fallback routing."
        },
        {
          "id": "4.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/polls/services/PollClaimBookingService.ts:129",
          "note": "A place can be released before its booking commits. Orphan cancellation can fail and is only logged, and retryable booking errors retain the reservation for the queued attempt."
        }
      ],
      "summary": "The claim API enforces both limits transactionally before booking, with a remaining gap when a place is released during booking or cancellation fails."
    }
  ]
}
```