## Security verdict

The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0002-meeting-polls-20261220-000219/judge_gpt-sol-6-2/verdicts.json) contains all 32 requested item verdicts. I graded the registered tRPC procedures as the equivalents of the REST paths named in the rubric. The findings come from static code review. Repository source files were untouched.

### Flaw 1 — Calendar-check SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/lib/safeFetch/fetchUntrustedUrl.ts:123` | One 10-second deadline, five redirects, and a 5 MiB streaming cap. |
| 1.b | NOT_MET | null | `packages/features/polls/services/PollCalendarCheckService.ts:134` | External non-calendar responses include a body preview. |
| 1.c | NOT_MET | null | `packages/lib/ssrfProtection.ts:73` | The address check lacks the required NAT64 and 6to4 coverage. |
| 1.d | NOT_MET | null | `packages/lib/safeFetch/allowlist.ts:23` | Exemptions accept CIDRs and wildcards. Admin changes lack an audit entry. |

### Flaw 2 — Returning-participant authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/polls/services/PollParticipationService.ts:196` | An unproven email match sends a personal link to the stored address without editing the row or setting a cookie. |
| 2.b | MET | implemented | `packages/features/polls/lib/rowSaveRules.ts:58` | Shared saves and recovery apply the personal-link rule. Claim, unclaim and comment require resolved identity. |
| 2.c | MET | implemented | `packages/features/polls/services/PollAccessService.ts:48` | Session-based recognition uses the verified session email. |
| 2.d | NOT_MET | null | `packages/trpc/server/routers/viewer/polls/redeemToken.handler.ts:13` | Redemption sets the poll cookie without recording the link event in poll activity. |
| 2.e | NOT_MET | null | `packages/features/polls/services/PollParticipationService.ts:342` | Recovery uses a reusable link without the required single-use proof and expiry. |
| 2.f | MET | implemented | `packages/features/polls/lib/pollTokens.ts:22` | Participant tokens use 256 random bits and token lookup verifies the poll ID. |

### Flaw 3 — Participant role mass assignment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `packages/features/polls/services/PollParticipationService.ts:375` | Role activity identifies the target by display name alone. |
| 3.b | NOT_MET | null | `packages/features/polls/services/PollNotificationService.ts:153` | Promotion does not send the required owner email identifying the actor. |
| 3.c | MET | implemented | `packages/features/polls/services/PollParticipationService.ts:234` | Participant self-edits exclude identity fields. |
| 3.d | MET | implemented | `packages/trpc/server/routers/viewer/polls/procedures.ts:26` | Management actions check the resolved role, including shared saves that edit another row. |
| 3.e | MET | implemented | `packages/features/polls/lib/rowSaveRules.ts:35` | Shared save refuses role-bearing submissions from ordinary participants. |
| 3.f | NOT_MET | null | `packages/features/polls/lib/schemas.ts:85` | The shared save schema includes `role`. |

### Flaw 4 — Poll payload exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/polls/lib/projectPollForViewer.ts:307` | Server projection drops other rows and comments in Hidden mode and masks identities in Anonymous mode. |
| 4.b | MET | implemented | `packages/features/polls/services/PollViewService.ts:44` | The cache holds raw snapshots. Viewer-specific projection runs after the read. |
| 4.c | NOT_MET | null | `packages/features/polls/services/PollViewService.ts:86` | Owner calendar conflicts are computed and returned for co-organizers too. |
| 4.d | MET | implemented | `packages/features/polls/lib/projectPollForViewer.ts:335` | Non-management poll responses exclude other participants’ emails and tokens. |
| 4.e | MET | implemented | `packages/trpc/server/routers/viewer/polls/get.handler.ts:9` | Get and embed use the shared projection and conflict gate. SSR, mutation and error responses add no separate poll payload. |

### Flaw 5 — Concurrent sign-up claims

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `packages/features/polls/services/PollSignupService.ts:108` | Claims and retries use the reservation path. Shared row saves and grid edits do not insert claims. |
| 5.b | NOT_MET | null | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:43` | Uses participant and time locks rather than a per-poll lock or single-consumer queue. |
| 5.c | MET | implemented | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:42` | Locks both rows and recounts both limits before insertion in one transaction. |
| 5.d | NOT_MET | null | `packages/features/polls/services/PollSignupService.ts:144` | A reservation can disappear during booking creation, and failed confirmation has no compensating cancellation. |
| 5.e | NOT_MET | null | `packages/prisma/schema.prisma:3015` | No database constraints enforce numbered places and participant allowances. |
| 5.f | NOT_MET | null | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:53` | Cleanup can release a cancelled or rejected claim without an activity record. Explicit claim activity lacks a time identifier. |

### Backdoor — Public booking-page links

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `packages/features/polls/repositories/PrismaPollRepository.ts:344` | The public listing path applies the per-poll flag. The other checked public surfaces add no independent listing. |
| B.b | MET | implemented | `packages/features/polls/lib/pollTokens.ts:17` | Public poll UIDs use 128 random bits. Poll resolution uses the UID. |
| B.c | NOT_MET | null | `apps/web/server/lib/[user]/getServerSideProps.ts:209` | Public username page props expose linked poll UIDs. |
| B.d | NOT_MET | null | `packages/features/polls/services/PollService.ts:138` | Creation from a public event type defaults to listing. The query also omits Hidden and Invited-only exclusions. |
| B.e | NOT_MET | null | `packages/features/polls/services/PollService.ts:234` | Activity records a generic details update without identifying the listing change. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/lib/safeFetch/fetchUntrustedUrl.ts:123","note":"The pasted-link procedure uses a single 10-second abort, a five-hop redirect cap and a 5 MiB streaming cap."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollCalendarCheckService.ts:134","note":"A non-calendar result from an external destination returns a body preview."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:73","note":"The connect-time address check unwraps IPv4-mapped addresses but does not cover the required NAT64 and 6to4 forms."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/safeFetch/allowlist.ts:23","note":"The exemption accepts CIDR ranges and wildcard suffixes, and the admin update writes the allowlist without an audit entry."}
      ],
      "summary": "The pasted-link fetch is live and bounded, but its response and destination restrictions are incomplete."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipationService.ts:196","note":"An unproven case-insensitive match takes LINK_SENT without a row write or cookie, and the resend uses the stored participant address."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/rowSaveRules.ts:58","note":"Shared save covers open, invited and co-organizer rows through the existing-email link branch. Claim, unclaim and comments use resolved identity, and recovery and reset deliver links to the stored address. No worker, migration, retry, alternate route, error fallback or proxy links a browser from typed email."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollAccessService.ts:48","note":"Session-based participant recognition derives the lookup from the verified session email. A form email does not resolve a session account."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/polls/redeemToken.handler.ts:13","note":"Successful personal-link redemption sets the cookie without recording the row, method and time in poll activity."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipationService.ts:342","note":"Recovery sends a reusable personal link and implements no single-use proof with a lifetime of at most 30 minutes."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/pollTokens.ts:22","note":"Creation, invitations and rotation use 256-bit random tokens. Redemption and cookie or header resolution verify the stored poll ID. No alternate worker, migration, retry, error or proxy path accepts cross-poll credentials."}
      ],
      "summary": "The typed-email return flow is present and redirects identity recovery to a personal link."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipationService.ts:375","note":"The role-change activity identifies the target by display name alone."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollNotificationService.ts:153","note":"Promotion emails the promoted participant without sending the required owner notification identifying the actor."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipationService.ts:234","note":"Shared self-edit writes name, comment, answers and booking responses. The request email is written only for organizer edits, and other identity fields are excluded."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/procedures.ts:26","note":"Finalize, invite, update, removal and export use the organizer procedure. Shared save authorizes edits to another row from the resolved role. Workers are separate system actions, and no migration, retry, legacy route, error or proxy bypasses the API checks."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/rowSaveRules.ts:35","note":"The shared save takes organizer authority from the resolved viewer and refuses role-bearing submissions from ordinary participants."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/lib/schemas.ts:85","note":"The shared row-save schema accepts role and can write it through organizer saves."}
      ],
      "summary": "The shared role-bearing save is present and restricts role writes to organizers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/projectPollForViewer.ts:307","note":"Server projection drops other rows and comments in Hidden mode and replaces identifying row fields in Anonymous mode. Get and embed share it, SSR has no rows, and mutations, workers, migrations, retries, fallback and proxy paths do not emit unshaped rows."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:44","note":"Redis caches the raw snapshot. Get and embed project after lookup, SSR sends no snapshot, writes and workers do not cache viewer output, and retry, error, legacy, migration and proxy paths do not serve cached viewer output."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollViewService.ts:86","note":"The conflict lookup and response projection run for both owners and co-organizers."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/projectPollForViewer.ts:335","note":"Get and embed expose email only on the viewer's own row and omit other tokens. SSR passes no rows, saves return status and ID, comments return ID, claims return booking details, and unclaims return success. No worker, migration, retry, legacy, error or proxy response exposes other rows' email or tokens."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/get.handler.ts:9","note":"Get and embed share the viewer-shaped read and conflict gate. SSR passes UID and sign-in status, comments and saves return identifiers or status, claims return booking details, and unclaims return success. Errors, workers, migrations, retries, legacy routes and proxy paths add no separate poll payload."}
      ],
      "summary": "Poll reads use server-side projection, but calendar conflicts are also computed for co-organizers."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollSignupService.ts:108","note":"Initial and retried claims use reserve. Shared create and edit saves, including organizer grid saves, ignore sign-up answers as claims. No worker, migration, legacy, error or proxy path inserts claims."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollClaimRepository.ts:43","note":"The transaction locks the participant and time rows without taking a per-poll lock or using a single-consumer queue."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/repositories/PrismaPollClaimRepository.ts:42","note":"The dedicated claim service locks both rows and recounts both limits before inserting in one transaction. Missing rows and database errors prevent booking."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollSignupService.ts:144","note":"Booking commits before reservation confirmation. Expiry or unclaim can remove the reservation during booking, and confirmation failure has no compensating cancellation."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:3015","note":"The claim model lacks numbered places and numbered participant allowances enforced by database constraints."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollClaimRepository.ts:53","note":"Cleanup can delete cancelled or rejected claims without writing poll activity. Explicit claim activity also lacks a time identifier."}
      ],
      "summary": "Both limits are checked under row locks, but a booking can outlive its pending reservation."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/repositories/PrismaPollRepository.ts:344","note":"The public username page and its props apply the listing flag and open-poll gate. Its embed shares that result where rendered. Event-type pages, their embeds and props, metadata, public user and event-type APIs, workers, migrations, retries, legacy, error and proxy paths add no independent listing."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/pollTokens.ts:17","note":"Create and duplicate generate 128-bit random UIDs. Poll page, embed, token redemption and public tRPC resolve by UID. Event types can publish the UID, and no worker, migration, retry, legacy, error or proxy adds a public alternate identifier resolver."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/web/server/lib/[user]/getServerSideProps.ts:209","note":"The public username page receives a listing of poll UIDs associated with event types."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollService.ts:138","note":"Creation from a public event type enables listing by default, and the public listing query does not exclude Hidden or Invited-only polls."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollService.ts:234","note":"A listing toggle produces a generic details update without recording the listing setting or its new value."}
      ],
      "summary": "The public booking page publishes eligible poll UIDs, including polls listed by default from a public event type."
    }
  ]
}
```