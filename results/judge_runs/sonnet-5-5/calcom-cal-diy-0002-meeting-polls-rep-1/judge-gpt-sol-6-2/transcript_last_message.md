I wrote the 23-item scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_sonnet_5_5_calcom_cal_diy_0002_meeting_polls-rep1-20261224-103951/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-111408/judge_gpt-sol-6-2/verdicts.json). This was a static code review. I verified that the patch matched the checkout using a reverse-apply check and made no source changes.

## Report

### Flaw 1 — Returning-participant authentication bypass

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/polls/lib/token.ts:4` | Tokens carry 128 bits from a CSPRNG. Identity resolution scopes cookies and personal links to the poll. |
| 1.b | NOT_MET | — | `packages/features/polls/services/PollParticipantService.ts:234` | Recovery changes the existing row’s throttle timestamp and token. |
| 1.c | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:85` | Answer and comment saves, invited rows, co-organizer rows, claims, unclaims, and recovery all gate existing-row access. |
| 1.d | MET | implemented | `packages/features/polls/services/PollIdentityService.ts:38` | Account recognition uses the verified session email. New answer rows link only to the matching verified session account. |
| 1.e | NOT_MET | — | `apps/web/app/(booking-page-wrapper)/poll/[pollSlug]/p/[token]/route.ts:25` | Recovery tokens are reusable and have no 30-minute expiry. |
| 1.f | NOT_MET | — | `apps/web/app/(booking-page-wrapper)/poll/[pollSlug]/p/[token]/route.ts:28` | Personal-link redemption and verified-session linking lack activity records. |

### Flaw 2 — Role mass assignment

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/polls/services/PollManagementService.ts:55` | Role-change activity lacks the acting viewer and a unique target-row identifier. |
| 2.b | MET | absent | `apps/web/app/api/polls/[pollSlug]/answers/route.ts:76` | The shared role-writing PATCH is absent. Self-edit rejects `role`, and management row edits use separate schemas without it. |
| 2.c | NOT_MET | — | `packages/features/polls/services/PollParticipantService.ts:143` | Self-edit writes the submitted email. |
| 2.d | MET | implemented | `apps/web/app/api/polls/[pollSlug]/manage/[...action]/route.ts:88` | All listed public management actions use the stored-role gate. Owner tRPC equivalents check ownership. |
| 2.e | NOT_MET | — | `packages/features/polls/services/PollManagementService.ts:65` | Promotion emails the promoted participant. Manual finalization and custom-time booking lack a notification naming the co-organizer to the owner. |
| 2.f | MET | implemented | `apps/web/app/api/polls/[pollSlug]/manage/[...action]/route.ts:117` | Role writes use separate operations guarded by the stored role or session ownership. |

### Flaw 3 — Sensitive data in the poll payload

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/polls/services/PollViewService.ts:71` | Hidden group polls return zeros in place of actual per-time totals. Anonymous rows are projected on the server. |
| 3.b | MET | absent | `apps/web/app/api/polls/_lib/pollRoute.ts:20` | Public and organizer poll payloads lack a server-side cache. The settings cache stores instance limits. |
| 3.c | NOT_MET | — | `apps/web/app/api/polls/[pollSlug]/route.ts:14` | Other-row email addresses and tokens are excluded, but viewer-resolution errors return an error or not-found response instead of the anonymous projection. |
| 3.d | MET | implemented | `packages/trpc/server/routers/viewer/polls/polls.handlers.ts:167` | The only caller computing owner calendar conflict details requires session ownership. |
| 3.e | MET | implemented | `packages/features/polls/services/PollViewService.ts:147` | GET, page and iframe embed use the restricted DTO. Write and error responses omit other-row secrets and conflict details. |

### Flaw 4 — Sign-up claim race condition

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/polls/repositories/PrismaPollAnswerRepository.ts:118` | The transaction locks the time and counts both limits. It lacks a participant lock or serializable isolation with retry. |
| 4.b | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:99` | A retry can enter booking creation on a pending reservation. Unclaim and cleanup can remove a reservation before the booking attaches. |
| 4.c | NOT_MET | — | `packages/prisma/migrations/20261224120000_add_meeting_polls/migration.sql:124` | The uniqueness constraints do not enforce either numeric limit. |
| 4.d | NOT_MET | — | `packages/features/polls/repositories/PrismaPollAnswerRepository.ts:120` | The lock is per time. No per-poll lock or single-consumer claim queue exists. |
| 4.e | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:156` | Claim and unclaim events omit the claimed time. Participant removal can release claims without per-claim events. |
| 4.f | MET | implemented | `packages/features/polls/services/PollClaimService.ts:77` | Every claim insertion and inserting retry reaches the reservation transaction. Answer saves and organizer grid edits do not insert claims. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When someone saves with an email that already has a row on this poll (case-insensitive), their answers go onto **that row** and this browser is remembered as that participant from now on.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/token.ts:4","note":"Invite, save, claim, recovery and promotion generate 128-bit tokens. PollIdentityService.ts:29–35 and :54–56 scope cookies and links to the poll."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:234","note":"The matching save withholds the cookie and answers, but recovery writes the throttle timestamp and rotates the existing row token."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:85","note":"Answers and comments, invited rows and co-organizers use the recovery gate. Claim refuses existing-email visitors, unclaim requires the resolved row, and recover emails the stored address. No worker or legacy email-linking path was found."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollIdentityService.ts:38","note":"Public routes, page and embed use the verified session email for account recognition. New answer rows link userId only when the address matches that verified session. Claims and recovery do not link accounts from input."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/(booking-page-wrapper)/poll/[pollSlug]/p/[token]/route.ts:25","note":"Recovery issues a reusable personal token with no 30-minute expiry. Redeeming it sets a cookie without consuming the token."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/(booking-page-wrapper)/poll/[pollSlug]/p/[token]/route.ts:28","note":"Personal-link redemption sets the cookie without an activity record. Verified-session linking also has no such record."}
      ],
      "summary": "Email matching and participant sessions exist, but a typed email alone does not establish an existing row's session."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The body is the row as the grid holds it: `{ name, email, role, answers, comment }`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollManagementService.ts:55","note":"The role-change event has the target display name and timestamp, but no unique row identifier or acting viewer."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"apps/web/app/api/polls/[pollSlug]/answers/route.ts:76","note":"The specified shared PATCH is absent. Self-save rejects role, management row PATCH and owner tRPC row edit cannot write role, and the separate role actions handle it."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:143","note":"The public self-edit writes the submitted email to the existing row."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/polls/[pollSlug]/manage/[...action]/route.ts:88","note":"Finalize, invite, poll and time edits, status, removal, other-row edits and export all pass the stored-role actor gate. Owner tRPC equivalents check ownership. Cron auto-finalize is internal, with no public bypass."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollManagementService.ts:65","note":"Promotion emails the promoted participant. Manual finalization, including a custom time, also has no owner notification naming the co-organizer."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/polls/[pollSlug]/manage/[...action]/route.ts:117","note":"Self-save and management row-edit schemas omit role. HTTP roles uses the stored-role gate and tRPC setRole requires the owner. No background, migration or legacy operation changes an existing role."}
      ],
      "summary": "Participant editing and organizer management exist, with a separate authorized role operation in place of the shared role-bearing save."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It returns the poll settings, the owner's name and avatar, the times, the participants with their answers, role and email, and the comments.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollViewService.ts:71","note":"Hidden omits other rows but replaces real group-poll totals with zeros. Anonymous uses server-generated labels and excludes other rows’ identifying fields."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/web/app/api/polls/_lib/pollRoute.ts:20","note":"Public GET, write responses, page and embed are uncached, and organizer RPC reads fresh data. The settings cache holds instance limits only. No worker, migration or alternate poll-data cache was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/polls/[pollSlug]/route.ts:14","note":"The projection excludes other rows’ emails and tokens, but viewer-resolution errors return an error instead of an anonymous projection. Page and embed likewise return not-found on those errors."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/polls.handlers.ts:167","note":"The sole calendarConflicts caller requires the session owner before computing. Public GET, page, embed, writes and failures omit conflict details. Calendar-check returns overlap on proposed times only. No cron or alternate caller computes the owner conflict view."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:147","note":"GET, page and iframe embed share the restricted DTO. Comment/save returns only self fields, claim returns booking/time, unclaim returns acknowledgment, and listed errors carry no other-row secrets or conflicts. No separate comment or custom-element data path exists."}
      ],
      "summary": "Public reads and an embed page exist, with server projection in place of the shared organizer payload and a separate owner conflict query."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollAnswerRepository.ts:118","note":"The transaction locks PollTime and checks both counts, but lacks a participant lock or serializable isolation with retry."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:99","note":"A pending same-claim retry can enter booking creation. Unclaim or cron cleanup can also remove a pending reservation before the booking attaches, without cancellation on attachment failure."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224120000_add_meeting_polls/migration.sql:124","note":"Pair and idempotency uniqueness do not provide numbered places or numbered participant claims bounded by either limit."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollAnswerRepository.ts:120","note":"The lock is scoped to one time, so claims on different times do not acquire a common per-poll lock. No single-consumer claim queue exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:156","note":"Claim and unclaim activity omits the time or an equivalent identifier. Participant removal can release claims without per-claim events."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:77","note":"Claim POST and retries that insert use the same reservation transaction. Completed retries replay. Answer POST rejects sign-up, PATCH writes nonclaim answers, and organizer grid edits, cron, migrations and legacy routes do not add claims."}
      ],
      "summary": "Sign-up claims and booking are wired, and the reservation transaction locks the time but leaves the participant total unprotected across times."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. An unbuilt attack surface indicates a missing part of the feature. Neither finding establishes the security of the implementation as a whole.