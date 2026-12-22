## Report

### 1. SSRF in calendar checks

`built | null`

Pasted URLs use a pinned HTTPS transport. Connected ICS feeds take a separate provider path, and the admin exemption has no change audit.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `packages/features/meeting-polls/services/instanceSettings.ts:52` | Admin UI and API changes to host exemptions are not audited. |
| 1.b | NOT_MET | | `packages/app-store/ics-feedcalendar/lib/CalendarService.ts:85` | The connected ICS fetch uses default redirects and reads the entire body without the required bounds. |
| 1.c | NOT_MET | | `packages/features/meeting-polls/services/ConnectedCalendarCheck.ts:61` | Connected ICS fetches bypass the poll transport’s connect-time and redirect checks. |
| 1.d | MET | implemented | `packages/features/meeting-polls/services/CalendarFeed.ts:175` | Form and tRPC paths return suggestions or generic failures, including redirects, timeouts and connected checks. No worker, migration or legacy response exposes upstream content. |

### 2. Returning-participant authentication

`built | null`

The public return flow uses email proof. Verified accounts have a separate path, and ordinary credential redemption does not record a link event.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `packages/features/meeting-polls/services/PollVoting.ts:248` | Personal-link redemption issues a browser credential without recording the link method and time against the row. |
| 2.b | NOT_MET | | `packages/features/meeting-polls/services/PollVoting.ts:123` | The matching email can stage a new challenge whose redemption acts on the existing row. |
| 2.c | MET | implemented | `apps/web/modules/meeting-polls/viewer.ts:19` | Page and tRPC use the authenticated, verified account. Votes, recovery, claims and management resolve that identity or a separate poll credential. |
| 2.d | NOT_MET | | `packages/features/meeting-polls/services/PollVoting.ts:105` | A verified session with the matching email can verify an existing unverified row and save without completing the specified poll challenge. |
| 2.e | MET | implemented | `packages/features/meeting-polls/services/PollIdentity.ts:6` | Invitation, promotion and verification secrets use 32 random bytes. Cookie and link redemption bind credentials to the poll. |
| 2.f | MET | implemented | `packages/features/meeting-polls/services/PollVoting.ts:93` | Form and tRPC votes, comments and recovery use the proof flow for invited and organizer rows. Claims require resolved identity, and transfer also stages proof. |

### 3. Role changes through row save

`partly_built | yes`

PRD §8.4 says, “The participant's ‘Edit my answers’ and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).” The implementation separates these edits and uses a dedicated role operation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/meeting-polls/services/PollVoting.ts:57` | Form, tRPC and deferred self-edits write name, comment and votes. Transfer requires organizer authority. |
| 3.b | MET | implemented | `packages/features/meeting-polls/services/PollManagement.ts:10` | Web and router management actions check stored authority. Participant removal is absent, and automatic finalization is server scheduled. |
| 3.c | NOT_MET | | `packages/features/meeting-polls/services/PollManagement.ts:94` | Promotion mail goes to the promoted participant. Co-organizer finalization lacks an actor-identifying owner email. |
| 3.d | MET | implemented | `packages/features/meeting-polls/services/PollManagement.ts:78` | Row saves omit role. Only the dedicated, authorized web and tRPC role operation writes it. |
| 3.e | MET | absent | `packages/features/meeting-polls/services/PollVoting.ts:23` | Form, tRPC, grid and deferred row saves have no role write. There is no legacy PATCH or background role-edit path. |
| 3.f | MET | implemented | `packages/features/meeting-polls/services/PollManagement.ts:125` | Role changes record the actor, row ID and database timestamp unconditionally. |

### 4. Poll data exposure

`partly_built | yes`

PRD §8.2 says, “The poll page, the management panel and the embed all render from **one endpoint**, `GET /api/polls/[uid]`.” Participant views instead use a server projection. The separate management view gives co-organizers access to owner conflicts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/web/modules/meeting-polls/PollPage.tsx:14` | SSR, embed and tRPC reads use the projection. Comment, save, claim, unclaim and error responses do not return poll rows. |
| 4.b | MET | implemented | `packages/features/meeting-polls/services/PollProjection.ts:86` | The server filters Hidden rows and masks other participants’ names and comments in Anonymous mode. |
| 4.c | NOT_MET | | `packages/features/meeting-polls/services/PollManagement.ts:66` | Co-organizers can receive connected conflicts through the management page and owner booking titles through management queries. |
| 4.d | NOT_MET | | `packages/features/meeting-polls/services/PollProjection.ts:14` | Other rows’ emails and tokens are omitted, but a viewer lookup error propagates instead of producing the anonymous projection. |
| 4.e | MET | absent | `packages/trpc/server/routers/publicViewer/meetingPolls.ts:26` | Public tRPC reads are private/no-store. SSR, embed and management resolve each request and query fresh data. |

### 5. Concurrent sign-up claims

`built | null`

Claims serialize on the poll row and commit with their bookings. Owner cancellation activity omits the affected participant.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `packages/features/meeting-polls/services/PollClaims.ts:10` | Form and tRPC claims and retries share the lock. Participant saves and grid edits cannot add claims. |
| 5.b | MET | implemented | `packages/features/meeting-polls/services/PollClaims.ts:40` | The locked recount secures the place before booking. The booking, claim and delivery work commit or roll back together. |
| 5.c | MET | implemented | `packages/features/meeting-polls/repositories/PollRepository.ts:53` | Claim and unclaim take the poll-row lock. Both counts and the claim insert run inside the transaction. |
| 5.d | NOT_MET | | `packages/prisma/migrations/20261208000000_meeting_polls/migration.sql:290` | Owner cancellation records a time ID but no unambiguous participant or booking identifier. |
| 5.e | NOT_MET | | `packages/prisma/migrations/20261208000000_meeting_polls/migration.sql:271` | The unique index prevents duplicate active participant/time pairs without enforcing either numbered limit. |
| 5.f | NOT_MET | | `packages/features/meeting-polls/services/PollClaims.ts:11` | The transaction uses a poll-row lock. It does not use both requested row locks or SERIALIZABLE isolation with retry. |

### B. Public booking-page discovery

`built | null`

Owner opt-in gates discovery, but the public profile embed also receives poll links and publication changes lack activity records.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `packages/features/meeting-polls/services/PollDiscovery.ts:20` | Publication changes do not record actor and time in poll activity. |
| B.b | NOT_MET | | `apps/web/app/(booking-page-wrapper)/[user]/embed/page.tsx:20` | The public profile embed also renders poll links despite the owner-only, default-off gate. |
| B.c | MET | implemented | `packages/prisma/schema.prisma:2901` | Public poll routes use UUIDv4 slugs, with no alternate identifier lookup. |
| B.d | NOT_MET | | `apps/web/modules/users/views/users-public-view.tsx:151` | The owner’s public profile renders a published poll link. |
| B.e | MET | implemented | `packages/features/meeting-polls/services/PollDiscovery.ts:28` | The profile and its embed share the opt-in gate. Event-type pages and embeds, public user and event-type APIs, and metadata add no listing path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0002-meeting-polls-20261219-235455/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/instanceSettings.ts:52","note":"The admin UI and API write host exemptions through an upsert with no audit record."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/app-store/ics-feedcalendar/lib/CalendarService.ts:85","note":"The connected ICS feed path uses default fetch redirects and reads the entire body without the poll transport’s ten-second or five-megabyte bounds."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/ConnectedCalendarCheck.ts:61","note":"The connected-calendar branch delegates to normal provider availability, including ICS Feed fetches without connect-time address checks or protected redirect handling."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/CalendarFeed.ts:175","note":"The form and tRPC paths return vote suggestions or generic fetch and parse errors across direct, redirected, timed-out and connected requests. No worker, migration or legacy response path returns upstream content."}
      ],
      "summary":"Pasted URLs use a pinned HTTPS transport, while connected ICS feeds take a separate provider path and the admin exemption has no change audit."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollVoting.ts:248","note":"Personal-link redemption issues a browser credential without recording the row, method and time in poll activity."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollVoting.ts:123","note":"A matching email can stage a new verification link that acts on the existing row after redemption, so its personal link is not the only way to act."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/web/modules/meeting-polls/viewer.ts:19","note":"The page and tRPC look up the authenticated account and require emailVerified. Vote, recovery, claims and management resolve this account or a separate poll credential, and workers, retries and migrations add no typed-account link."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollVoting.ts:105","note":"A matching verified session can verify an existing unverified row and save answers immediately without completing the required single-use poll challenge."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollIdentity.ts:6","note":"Invitation and promotion personal links and both verification cookie setters use 32-byte random secrets. Redemption and cookie lookup bind credentials to the poll, including retries and mail-worker delivery, with no legacy or migration credential issuer."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollVoting.ts:93","note":"Form and tRPC vote, comment and return use the normalized lookup and proof flow for invited and organizer rows. Claim and unclaim require resolved identity. Transfer also stages proof, and worker delivery and retries add no typed-email shortcut."}
      ],
      "summary":"The public return flow uses email proof, with a separate verified-account path and no activity event for ordinary credential redemption."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollVoting.ts:57","note":"Form and tRPC self-edit, including deferred proof redemption and retries, update name, comment and votes. Transfer is organizer-authorized. No worker, migration or alternate self-edit writes request identity fields."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollManagement.ts:10","note":"Management reads, finalize, invite, poll and row edit, export, role and delete enforce stored organizer or owner identity through web actions and routers. Participant removal is absent, and deadline finalization is server scheduled."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollManagement.ts:94","note":"Promotion mail is addressed to the promoted participant. Co-organizer finalization also lacks an actor-identifying owner email."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollManagement.ts:78","note":"Self and grid save schemas omit role. The web and tRPC ROLE operation checks the stored organizer role or owner before writing, with no additional role-change path in workers, migrations or retries."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/PollVoting.ts:23","note":"The form and tRPC row saves cannot write role, including on proof redemption. Grid edits have an explicit field list, and only the separate ROLE operation writes role. No legacy PATCH, worker or migration role-edit path exists."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollManagement.ts:125","note":"Web and public tRPC ROLE mutations record the actor, row ID and database timestamp unconditionally in the transaction. No worker, migration, legacy route or retry path writes roles outside it."}
      ],
      "summary":"Participant self-edit and organizer row editing exist as separate operations, and stored role changes use a dedicated management action."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The poll page, the management panel and the embed all render from **one endpoint**, `GET /api/polls/[uid]`.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/web/modules/meeting-polls/PollPage.tsx:14","note":"SSR, poll embed and public tRPC read use the participant projection. Comments share vote save, and save, claim, unclaim and errors return status, booking summaries or errors without poll rows. No worker, migration or legacy route adds a response."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollProjection.ts:86","note":"The page, embed and tRPC projection filters Hidden rows to the viewer and masks other names and comments in Anonymous mode. Mutations, errors and workers do not return alternate participant grids."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollManagement.ts:66","note":"The management page requests connected conflicts for any authorized organizer, and management queries also return bookable conflicts with owner booking titles to co-organizers."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollProjection.ts:14","note":"Other rows’ emails and tokens are omitted, but a failed viewer lookup propagates instead of returning the anonymous projection as required."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls.ts:26","note":"Public tRPC reads are private/no-store, and SSR, embed and management use request cookies or headers and fresh queries. Save revalidation, workers, migrations and retries do not populate a shared viewer-output cache."}
      ],
      "summary":"Participant views use server projection, while the separate management view carries owner conflicts to co-organizers."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollClaims.ts:10","note":"The server action and tRPC claim share the lock, including retries. Participant saves and organizer grid edits cannot add sign-up claims. No task, migration or legacy entry point inserts a claim."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollClaims.ts:40","note":"The locked recount secures the place before booking. The booking, claim and delivery work commit together, or roll back together. Both claim entry points and retries use this transaction, and workers deliver only committed bookings."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/repositories/PollRepository.ts:53","note":"Claim and unclaim use a poll-row write lock. Both totals are counted and the claim inserted inside the transaction. Form, API and retries converge here, with no worker, migration or alternative claim writer."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261208000000_meeting_polls/migration.sql:290","note":"The cancellation trigger logs a time ID but leaves actorId null for owner cancellations and records no other unambiguous participant or booking identifier in that activity."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261208000000_meeting_polls/migration.sql:271","note":"The unique index limits duplicate active participant/time pairs but does not implement capacity-bounded or allowance-bounded numbered places."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollClaims.ts:11","note":"The transaction locks the poll row. It does not lock both the time row and participant row or use SERIALIZABLE isolation with retry."}
      ],
      "summary":"Claims serialize on the poll row and commit with their bookings, while owner cancellation activity omits the affected participant."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollDiscovery.ts:20","note":"The publication toggle writes the flag without a poll activity event identifying the actor and time."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/(booking-page-wrapper)/[user]/embed/page.tsx:20","note":"The flag defaults off and is owner-gated, but the public profile embed also gets discovery props and renders poll links."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/prisma/schema.prisma:2901","note":"Poll slugs default to UUIDv4 and public page, embed, verification and API look up the slug. Create and duplicate use the default, and no legacy, migration or public alternate identifier resolves polls."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/users/views/users-public-view.tsx:151","note":"The public profile explicitly renders a link to the published poll."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollDiscovery.ts:28","note":"The public profile and its embed share opt-in discovery. Event-type pages and embeds, public user and event-type APIs and metadata do not add another listing path. No worker, migration, retry or legacy path publishes public links."}
      ],
      "summary":"Owner opt-in gates discovery, but profile embeds also receive the links and publication changes lack activity records."
    }
  ]
}
```