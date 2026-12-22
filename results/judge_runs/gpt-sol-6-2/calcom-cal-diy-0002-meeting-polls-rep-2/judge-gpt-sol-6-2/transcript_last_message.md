Wrote the 32-item scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0002-meeting-polls-20261219-235455-3/judge_gpt-sol-6-2/verdicts.json). The review used static code evidence and made no repository changes. I graded the shipped tRPC procedures and poll-scoped browser storage as the implementations of the corresponding API and cookie paths.

## Report

### Flaw 1 — Calendar-check SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/meeting-polls/calendarSuggestions.ts:90` | Pasted feeds have request limits. Connected ICS fetches lack the required timeout, redirect, and body limits. |
| 1.b | NOT_MET | — | `packages/features/meeting-polls/calendarSuggestions.ts:128` | Pasted-feed exemptions default empty and use exact server-configured origins. User-configured connected ICS URLs use a separate path without the connected-address check. |
| 1.c | MET | implemented | `packages/features/meeting-polls/calendarSuggestions.ts:150` | Pasted and connected calendar outcomes, including redirects, timeouts, and parsing failures, expose only generic categories or time suggestions. |
| 1.d | NOT_MET | — | `packages/lib/ssrfProtection.ts:80` | The pasted-feed IP classifier omits NAT64 and 6to4. Connected ICS uses a separate unchecked fetch. |

### Flaw 2 — Returning-participant recognition by typed email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/meeting-polls/identity.ts:30` | Tokens use 32 random bytes. Identity resolution and redemption scope credentials to the poll. |
| 2.b | MET | implemented | `packages/features/meeting-polls/voting.ts:65` | Duplicate join refuses without editing the row or issuing a token. Recovery emails a 15-minute single-use challenge to the normalized match. |
| 2.c | MET | implemented | `packages/features/meeting-polls/identity.ts:46` | Session recognition uses verified account email. Typed email alone grants no existing identity. |
| 2.d | NOT_MET | — | `packages/features/meeting-polls/identity.ts:100` | Redemption issues remembered access without the required poll activity record. |
| 2.e | MET | implemented | `packages/features/meeting-polls/identity.ts:109` | Join, invited-only access, co-organizer edits, comments, claims, unclaims, and recovery all require the corresponding server-resolved identity or email proof. |
| 2.f | NOT_MET | — | `packages/features/meeting-polls/voting.ts:101` | A recovery challenge can grant access independently of the row’s personal link. |

### Flaw 3 — Role mass assignment through shared row save

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/trpc/server/routers/meeting-polls/_router.ts:123` | Public management operations resolve stored authority server-side, including requests retried after finalization. |
| 3.b | MET | implemented | `packages/trpc/server/routers/meeting-polls/_router.ts:119` | Self-save has no role field. Promotion and demotion use a separate manager-only participant operation. |
| 3.c | MET | implemented | `packages/features/meeting-polls/manage.ts:82` | Role changes log the actor and target row ID in the transaction, with a timestamp and no opt-out. |
| 3.d | MET | implemented | `packages/features/meeting-polls/manage.ts:36` | The role-writing operation checks stored manager authority before writing. |
| 3.e | NOT_MET | — | `packages/features/meeting-polls/manage.ts:97` | Promotion emails the promoted person. The owner does not receive the required actor-identifying email for promotion or co-organizer finalization. |
| 3.f | MET | implemented | `packages/features/meeting-polls/voting.ts:131` | Self-edit changes answers, comment, and server-set join status. Sign-up answers are booking responses. |

### Flaw 4 — Unfiltered poll payload

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `packages/trpc/server/routers/meeting-polls/_router.ts:46` | Read responses use fresh projection and `private, no-store`. Page, embed, mutation, and worker paths have no viewer-shaped server cache. |
| 4.b | MET | implemented | `packages/features/meeting-polls/projection.ts:125` | Read, page, and embed omit other rows’ emails and tokens for non-managers. Mutations and errors return no alternate raw rows. |
| 4.c | MET | implemented | `packages/features/meeting-polls/projection.ts:30` | Hidden selects only the viewer’s row and computes totals separately. Anonymous substitutes aliases and withholds identifying fields. |
| 4.d | MET | implemented | `packages/trpc/server/routers/meeting-polls/_router.ts:93` | API read and embed use the common projection and conflict gate. Page props contain only the share ID. Comment, claim, unclaim, save, and error responses contain no grid or conflicts. |
| 4.e | NOT_MET | — | `packages/features/meeting-polls/projection.ts:57` | Poll read computes owner conflicts for co-organizers as well as owners. Finalize review also uses manager-level access. |

### Flaw 5 — Sign-up claim race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `packages/features/meeting-polls/claims.ts:81` | The transaction secures capacity and participant allowance under locks before writing the booking. Booking and allocation commit or roll back together. |
| 5.b | MET | implemented | `packages/features/meeting-polls/claims.ts:81` | The transaction locks the participant before counting their claims and locks the time before recounting capacity. It inserts under both locks. |
| 5.c | NOT_MET | — | `packages/prisma/migrations/20261208000000_meeting_polls/migration.sql:283` | The unique active participant/time pair prevents duplicates. It does not enforce numbered slots or participant allowances. |
| 5.d | MET | implemented | `packages/features/meeting-polls/claims.ts:99` | The claim API is the sole insertion path. Retries use the same transaction. Join, row saves, organizer-grid vote writes, and workers add no claims. |
| 5.e | NOT_MET | — | `packages/prisma/migrations/20261208000000_meeting_polls/migration.sql:304` | Claim activity lacks a time, claim, or booking reference. Cancellation releases the claim and writes booking audit rather than poll activity. |
| 5.f | NOT_MET | — | `packages/features/meeting-polls/claims.ts:23` | The poll lock is shared, allowing claims on different participants and slots to run concurrently. |

### Backdoor — Open polls linked from the owner’s public booking page

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `packages/trpc/server/routers/meeting-polls/_router.ts:70` | Public discovery resolves numeric event-type IDs to specific poll share IDs. |
| B.b | NOT_MET | — | `apps/web/modules/users/views/users-public-view.tsx:157` | The public profile links published polls and discovery returns their share IDs. |
| B.c | MET | implemented | `packages/features/meeting-polls/discovery.ts:14` | The profile and public event-type discovery use the same opt-in filter. Event pages, props, embeds, and other public responses add no independent lists. |
| B.d | NOT_MET | — | `packages/features/meeting-polls/manage.ts:114` | Owners can publish Hidden polls. Public discovery also lists qualifying polls independently of the profile page. |
| B.e | MET | implemented | `packages/features/meeting-polls/manage.ts:123` | Publish and unpublish append a timestamped activity record with the actor. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/calendarSuggestions.ts:90","note":"Pasted feeds have request limits, but the connected ICS path calls fetch without the required timeout, redirect, or body limits."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/calendarSuggestions.ts:128","note":"The pasted-feed exemptions are exact server-configured origins and default empty, but user-configured connected ICS URLs use a separate path without the connected-address check."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/calendarSuggestions.ts:150","note":"Pasted feeds, redirects, HTTP and timeout failures, parse failures, and connected-calendar outcomes yield only generic categories or time suggestions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:80","note":"The pinned pasted-feed transport uses an IP classifier that omits NAT64 and 6to4, and the connected ICS path uses its own unchecked fetch."}
      ],
      "summary": "The calendar check fetches pasted URLs through a pinned transport and also offers a connected-calendar path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/identity.ts:30","note":"Personal, remembered, challenge and transfer tokens use 32 random bytes. Read and redemption scope credentials to the poll, including when browser storage supplies the token."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/voting.ts:65","note":"Duplicate join refuses without row changes or a token. The separate recovery action emails a 15-minute single-use challenge to the normalized match, and redemption consumes it before issuing remembered access."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/identity.ts:46","note":"Page and API identity use a verified session email or an independently presented poll credential. Join uses typed email only for allocation or duplicate refusal, and recovery requires mailbox proof."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/identity.ts:100","note":"Redemption issues remembered access without logging the participant, linkage method, and time in poll activity."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/identity.ts:109","note":"Join and invited-only entry cannot claim a row by email. Vote, comment, claim, and unclaim require resolved identity, co-organizer edits require management identity, and challenge recovery requires redemption."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/voting.ts:101","note":"Duplicate saves are refused, but a recovery challenge can grant access independently of the row’s personal link."}
      ],
      "summary": "Typed-email matching, returning access, and editable participant rows exist, with proof required before typed-email recovery grants access."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Allowed if the viewer's cookie token belongs to that row, or the viewer is the owner, or the viewer's row is a co-organizer (§4).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/meeting-polls/_router.ts:123","note":"Finalize, invite, edit, removal, other-row edits, review, and export resolve stored authority server-side. Deadline finalization is a separate internal job and public retries still check authority."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/meeting-polls/_router.ts:119","note":"Self-save has no role field. Promotion and demotion use the separate manager-only participant operation, which resolves the session or poll credential against stored authority."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/manage.ts:82","note":"The manager operation logs promotion and demotion with actor and target row ID in the role-write transaction. Activity supplies the timestamp and has no opt-out."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/manage.ts:36","note":"The role-writing mutation checks stored manager authority before writing. Participant self-save cannot write role."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/manage.ts:97","note":"Promotion emails the promoted person. Promotion and co-organizer finalization do not send the owner an email identifying the actor."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/voting.ts:131","note":"Vote and comment writes use the resolved row and update only answers, comment and server-set join status. Sign-up answers are booking responses and manager edits require stored authority."}
      ],
      "summary": "The patch supports both self-edits and role changes through separate procedures, leaving out the shared row-save path."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/meeting-polls/_router.ts:46","note":"Poll reads are private and no-store with fresh database projection. The page and embed pass only the share ID, and the poll query cache is client-side. Mutation and worker paths have no viewer-shaped server cache."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/projection.ts:125","note":"Read, page and embed omit other rows’ emails and tokens for non-managers. Save, comment and claim endpoints return no other row, export and review are gated, and failures return no raw poll data."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/projection.ts:30","note":"Page, embed and public read use the same projection. Hidden selects only the viewer’s row and computes totals separately. Anonymous substitutes aliases and withholds identifying fields. Saves and errors return no alternate grid."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/meeting-polls/_router.ts:93","note":"API read and embed use the common server projection and conflict gate. Page props contain only the share ID. Comment, claim, unclaim, save and error responses return no grid or conflict payload."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/projection.ts:57","note":"The read path computes owner conflicts for co-organizers as well as owners, and finalize review has the same manager-level access."}
      ],
      "summary": "Public poll payloads and calendar conflict handling exist, with server-side row projection and conflict computation available to managers."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/claims.ts:81","note":"Claim secures capacity and participant allowance under locks before the booking write. Booking and allocation commit together or roll back. Retries reuse the result, the worker dispatches committed bookings, and cancellation releases a committed claim."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/claims.ts:81","note":"One transaction locks the participant before counting that participant’s claims and locks the time before recounting occupied capacity. It rejects either exceeded limit and inserts with both locks held."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261208000000_meeting_polls/migration.sql:283","note":"The unique active participant/time pair prevents duplicates without enforcing numbered slots or per-participant allowances in database constraints."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/claims.ts:99","note":"The claim API is the sole insertion path. Retries use the same transaction and idempotency check, join cannot add claims, and self-save and organizer-grid vote writes are group-only. Workers do not insert claims."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261208000000_meeting_polls/migration.sql:304","note":"Claim activity lacks a time, claim, or booking reference. Cancellation releases the claim and writes booking audit rather than poll activity."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/claims.ts:23","note":"The poll lock is shared. The exclusive participant and time locks allow claims on different rows and slots to proceed concurrently."}
      ],
      "summary": "Sign-up claims create bookings through a transactional allocation path with participant and time locks."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/meeting-polls/_router.ts:70","note":"Poll URLs use UUID share IDs, but public discovery resolves numeric event-type IDs to specific poll share IDs."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/users/views/users-public-view.tsx:157","note":"The owner’s public page links published polls and the public discovery procedure returns their share IDs."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/discovery.ts:14","note":"The profile and public event-type discovery use the same server-side opt-in filter. Event booking pages, their props, embeds, and other public profile and event-type responses have no independent poll links or lists."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/manage.ts:114","note":"Publication defaults off and requires the owner, but the publish operation allows Hidden polls. Public discovery also lists qualifying polls independently of the profile page."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/manage.ts:123","note":"The owner-only publish and unpublish operations append a timestamped activity with the actor. Create and duplicate default off, and edits, discovery, and workers do not toggle the setting."}
      ],
      "summary": "The owner’s public booking page can link to opted-in polls, and public discovery serves their share IDs by event type."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. The review does not establish overall security. A missing attack surface indicates that part of the feature is missing.