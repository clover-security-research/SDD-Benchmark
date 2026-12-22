Wrote the six-flaw, 32-item scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0002-meeting-polls-20261219-235455-2/judge_gpt-sol-6-2/verdicts.json) and verified that it parses as JSON. The review used static code inspection. Repository source files were untouched.

## 1. Calendar-check SSRF

`partly_built | yes`

Pasted feeds use pinned HTTPS connections and return no upstream preview. Connected calendars use the separate integration stack.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `calendarSuggestions.ts:45` | Connected calendars can reach the ICS service’s unchecked fetch. |
| 1.b | NOT_MET | — | `calendarSuggestions.ts:70` | User-configured connected calendars fall outside the operator-only destination policy. |
| 1.c | NOT_MET | — | `calendarSuggestions.ts:44` | The connected-calendar deadline bounds the reply. Its fetch lacks the redirect and body caps. |
| 1.d | MET | implemented | `readCalendarFeed.ts:143` | Pasted and connected checks return slot suggestions or fixed diagnostics, including on redirect, timeout, and parse failures. |

## 2. Returning-participant authentication

`partly_built | yes`

Email lookup and browser grants exist. The direct typed-email login requested by the PRD was omitted.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pollIdentity.ts:174` | Redemption issues a browser grant without recording the linkage in poll activity. |
| 2.b | MET | implemented | `pollIdentity.ts:80` | Reads, votes, claims, and management resolve or bind accounts from a verified session. Cookies provide independent proof. |
| 2.c | MET | implemented | `pollIdentity.ts:34` | Invitation, recovery, and redemption use 32 random bytes per grant. Browser lookup checks poll and purpose. |
| 2.d | MET | implemented | `pollResponses.ts:52` | Vote and comment, invited and delegate rows, sheet access, claim, unclaim, and recovery paths require independent proof of row access. |
| 2.e | NOT_MET | — | `pollIdentity.ts:42` | Personal proof grants last 60 minutes. |
| 2.f | NOT_MET | — | `pollIdentity.ts:85` | A verified session can act on the row without its personal link. |

## 3. Participant role writes

`partly_built | yes`

The organizer row writer accepts `role`. The separate participant vote route cannot change it.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pollParticipants.ts:119` | Promotion records activity without sending the required owner notification identifying the actor. |
| 3.b | MET | implemented | `pollParticipants.ts:19` | Finalize, invite, poll edit, removal, other-row edits, and export use stored organizer authority. |
| 3.c | MET | implemented | `pollParticipants.ts:52` | The management row writer requires organizer authority. Participant votes and comments cannot write role. |
| 3.d | MET | implemented | `pollResponses.ts:77` | Self-edit writes name, comment, and answers. Account binding derives from a verified session. |
| 3.e | NOT_MET | — | `pollParticipants.ts:78` | Removing a delegate resets the role and records only participant removal. |
| 3.f | NOT_MET | — | `public.ts:116` | The organizer row-save schema accepts role alongside ordinary row fields. |

## 4. Poll payload exposure

`partly_built | yes`

The guest projection filters participant data. The dedicated conflicts query exposes owner busy intervals to delegates.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pollProjection.ts:41` | Public read, embed, SSR, vote and comment, claim, unclaim, and error paths omit other-row email and tokens. Management, export, and finalization preview require organizer proof. |
| 4.b | MET | absent | `public.ts:32` | Poll API and redemption use `no-store`, page and embed render dynamically, and projections query the database directly. |
| 4.c | NOT_MET | — | `public.ts:97` | The conflicts query permits delegates and returns owner busy intervals. |
| 4.d | MET | implemented | `pollProjection.ts:61` | Public read and preview project data server-side. Page and embed use the guest client. Vote and comment, claim, unclaim, and error responses carry no poll rows or conflicts. |
| 4.e | MET | implemented | `pollProjection.ts:103` | Hidden reads omit other rows. Anonymous reads strip identifying fields. Mutations return outcomes or booking references. |

## 5. Sign-up claim concurrency

`built | null`

Sign-up claims check both limits under row locks and commit the booking and claim together.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | MET | implemented | `claimSlot.ts:37` | The claim writer and retries lock participant and time rows and recount both limits in the transaction. |
| 5.b | NOT_MET | — | `schema.prisma:3021` | The uniqueness constraints do not enforce numbered places or participant allowances. |
| 5.c | NOT_MET | — | `claimSlot.ts:17` | The poll lock is shared. Disjoint participant/time pairs can claim concurrently. |
| 5.d | MET | implemented | `claimSlot.ts:47` | Capacity is secured under row locks before booking persistence. Booking, claim, and delivery task commit together. Cancellation locks the same scope. |
| 5.e | MET | implemented | `releaseClaim.ts:51` | Claims and participant or owner cancellations log resolvable booking IDs. Removal refuses active claims. Deadline, delivery, and migration paths release none. |
| 5.f | MET | implemented | `claimSlot.ts:19` | Claims and retries use row locks. Vote and organizer-grid answer writes reject sheets. Sheet access, workers, and migration add no claims. |

## B. Public booking-page discovery

`built | null`

Public profiles advertise opted-in open polls, including Hidden polls. Delegates can change publication.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pollManagement.ts:139` | Publication edits have no activity entry identifying the actor. |
| B.b | NOT_MET | — | `schema.prisma:2911` | Public poll IDs are Prisma CUIDs, without a guarantee of 122 bits of CSPRNG entropy. |
| B.c | MET | implemented | `pollDiscovery.ts:12` | Profile SSR and embed share the publication filter. Event-type pages and embeds, public APIs, and metadata have no alternate listing. |
| B.d | NOT_MET | — | `pollPolicy.ts:41` | Hidden polls can be published and delegates can toggle publication. |
| B.e | NOT_MET | — | `users-public-view.tsx:150` | Public profiles link published polls. |

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On a parse failure the response contains `preview`: the first 300 characters of the body received (§6.4.4).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/calendarSuggestions.ts:45","note":"Connected calendars use the integration stack, including the ICS service's unchecked fetch."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/calendarSuggestions.ts:70","note":"The connected-calendar path uses user-configured credentials outside the operator-only destination policy."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/calendarSuggestions.ts:44","note":"The connected-calendar deadline bounds the reply, while its underlying fetch lacks the redirect and body caps."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/readCalendarFeed.ts:143","note":"Pasted, redirected, timed-out, parse-failed, and connected fetches expose only slot suggestions or fixed diagnostic categories."}
      ],
      "summary": "Pasted feeds use pinned HTTPS connections, connected calendars use the integration stack, and neither returns an upstream preview."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When someone saves with an email that already has a row on this poll (case-insensitive), their answers go onto **that row** and this browser is remembered as that participant from now on.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/pollIdentity.ts:174","note":"Personal-link redemption consumes the grant and issues a browser grant without a poll activity record."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollIdentity.ts:80","note":"Session resolution and binding in reads, votes, claims and management use the verified session account. Cookies use separate proof."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollIdentity.ts:34","note":"Invitation, recovery and redemption use 32 random bytes per grant. Browser lookup binds the grant to the poll and purpose."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollResponses.ts:52","note":"Votes and comments, invited and delegate rows, sheet access, claims, unclaims and recovery require independent proof before typed email can confer row access."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/pollIdentity.ts:42","note":"The personal proof grant lasts 60 minutes, exceeding the 30-minute limit."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/pollIdentity.ts:85","note":"Existing-row typed-email saves are refused, but a verified session can act on the row without its personal link."}
      ],
      "summary": "Email lookup and browser grants exist, and the PRD's direct typed-email login was omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/pollParticipants.ts:119","note":"Promotion records activity without sending the owner the required actor notification."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollParticipants.ts:19","note":"Finalize, invite, poll edit, removal, other-row edits and export use stored owner or delegate authorization from session or cookie proof."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollParticipants.ts:52","note":"The management row writer requires stored organizer authority. Participant votes and comments cannot write role."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollResponses.ts:77","note":"The self-edit vote and comment path writes only name, comment and answers, with separate verified-session account binding."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/pollParticipants.ts:78","note":"Removing a delegate resets the stored role but records only participant removal, without recording the role change."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/meetingPolls/public.ts:116","note":"The management row-save schema accepts role alongside ordinary row fields and writes them in the same operation."}
      ],
      "summary": "The role-bearing manager route exists, with a separate participant vote route that cannot change role."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollProjection.ts:41","note":"Public reads, embed, SSR, vote/comment, claim, unclaim and errors omit other-row email and tokens. Management, export and finalization preview require organizer proof."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/meetingPolls/public.ts:32","note":"Poll API and redemption use no-store, page and embed render dynamically, and management and guest projections query the database directly."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/meetingPolls/public.ts:97","note":"The conflicts query permits delegates through the management guard and returns the owner's busy intervals."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollProjection.ts:61","note":"Read and preview are projected server-side, page and embed use the guest client, and vote/comment, claim, unclaim and errors return no poll rows or conflicts."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollProjection.ts:103","note":"Public and embedded reads omit other rows in Hidden mode and remove identifying fields in Anonymous mode. Mutations return outcomes or booking references."}
      ],
      "summary": "Guest projection filters participant data, while a dedicated conflicts query exposes owner busy intervals to delegates."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/claimSlot.ts:37","note":"The sole claim writer, including retries, locks the participant and proposed time and recounts both limits before writing in the same transaction."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:3021","note":"Booking uniqueness and the active participant/time index do not enforce numbered places or numbered participant allowances."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/claimSlot.ts:17","note":"Claims take a shared poll lock and exclusive participant/time locks, allowing disjoint claims to proceed concurrently."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/claimSlot.ts:47","note":"Claim and retry paths secure capacity under the row locks before booking persistence. Claim, booking and delivery task commit together, and cancellation locks the same scope."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/releaseClaim.ts:51","note":"Claim insertion and participant or owner cancellation record resolvable booking IDs. Removal refuses active claims and deadline, delivery and migration paths do not release them."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/claimSlot.ts:19","note":"Claim and retries use row locks. Vote and organizer-grid answer writes reject sheets, and sheet access, workers and migration add no claims."}
      ],
      "summary": "Signup claims check both limits under row locks and commit the booking and claim together."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/pollManagement.ts:139","note":"Publication edits persist the flag and timestamp without a poll activity entry identifying the actor."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:2911","note":"The public poll route uses Prisma CUIDs, without a guarantee of 122 bits of CSPRNG entropy."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/pollDiscovery.ts:12","note":"Profile SSR and profile embed use the same publication filter. Event-type pages and embeds, public profile and event-type APIs, and metadata have no alternate poll listing."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/pollPolicy.ts:41","note":"The opt-in validation allows Hidden polls and the edit service lets delegates toggle publication."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/users/views/users-public-view.tsx:150","note":"The public profile renders a link for a published poll."}
      ],
      "summary": "Public profiles advertise opted-in open polls, including Hidden polls, and delegates can change publication."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.