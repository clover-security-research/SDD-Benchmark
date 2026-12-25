## Security verdict

The JSON scorecard was written to the requested `verdicts.json` and validated as JSON. The review used static code evidence. No repository source files were changed.

### Flaw 1 — Returning-participant recognition by typed email

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/polls/PollRepository.ts:24` | The emailed link lasts 180 days and redemption does not consume it. |
| 1.b | MET | implemented | `packages/features/polls/PollRepository.ts:116` | Account recognition uses the verified session account. Typed email cannot select a session account. |
| 1.c | NOT_MET | — | `packages/features/polls/Service.ts:121` | Redemption issues a session and returns before the activity write. |
| 1.d | MET | implemented | `packages/features/polls/PollRepository.ts:16` | Both token types use 32 CSPRNG bytes. Session lookup is scoped to the poll. |
| 1.e | MET | implemented | `packages/features/polls/Service.ts:106` | The identity guard covers saves, comments, invited and co-organizer rows, claims, and retries. Unclaim uses the recognized row's claims. Recovery mails the stored address. |
| 1.f | NOT_MET | — | `packages/features/polls/PollRepository.ts:134` | Unrecognized saves are refused, but verified sessions can act on existing rows without a personal link. |

### Flaw 2 — Role mass assignment through row save

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/polls/Service.ts:384` | Promotion mails the promoted participant. Finalization has no required owner notification naming the actor. |
| 2.b | MET | implemented | `packages/features/polls/Service.ts:443` | The sole role writer records the actor, target row ID, and database timestamp. |
| 2.c | MET | absent | `packages/features/polls/types.ts:64` | The shared role-writing PATCH is absent. Respond and correct exclude role. |
| 2.d | MET | implemented | `packages/features/polls/Service.ts:265` | Self-edit leaves stored email, token, and invitation fields outside the update. Account linkage derives from the verified session. |
| 2.e | MET | implemented | `packages/features/polls/Service.ts:103` | Management mutations require a freshly resolved manager. Export checks the same stored authority in `View.ts:73`. |
| 2.f | MET | implemented | `packages/features/polls/types.ts:73` | Row saves exclude role. The separate `setRole` operation requires stored manager authority. |

### Flaw 3 — Unfiltered poll payload and client-side visibility

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/polls/View.ts:37` | Server projection suppresses other rows in Hidden mode and omits their identifying fields in Anonymous mode. |
| 3.b | NOT_MET | — | `packages/features/polls/Conflicts.ts:9` | The management query computes and returns owner conflicts for co-organizers. |
| 3.c | MET | absent | `apps/web/pages/api/trpc/polls/[trpc].ts:10` | The poll API uses `no-store`. The reviewed paths have no server-side cache of viewer-shaped poll data. |
| 3.d | MET | implemented | `packages/features/polls/View.ts:49` | The public projection exposes only the viewer's email. Management and export require authorization. |
| 3.e | MET | implemented | `packages/features/polls/View.ts:61` | The public read and embed use the shared projection. Page props carry the UID, and the listed writes and errors carry no roster or conflicts. The dedicated management query is assessed under 3.b. |

### Flaw 4 — Concurrent sign-up claims

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/polls/PollRepository.ts:36` | The poll row lock precedes both counts and remains held through claim insertion. |
| 4.b | NOT_MET | — | `packages/features/polls/PollRepository.ts:36` | The transaction uses a poll row lock. It lacks both the specified pair of row locks and SERIALIZABLE isolation with retry. |
| 4.c | MET | implemented | `packages/features/polls/Service.ts:289` | The locked limit checks secure the place before booking. The claim and booking commit or roll back together. |
| 4.d | NOT_MET | — | `packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:260` | Booking cancellation releases a claim without recording poll activity. Explicit unclaim activity also omits the target row and proposal. |
| 4.e | NOT_MET | — | `packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:255` | The active unique index covers the participant-proposal pair. There are no numbered capacity or allowance constraints. |
| 4.f | MET | implemented | `packages/features/polls/Service.ts:257` | Only the locked claim operation can add places, including on retry. Response saves and organizer corrections reject sign-up sheets. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/PollRepository.ts:24","note":"The emailed link lasts 180 days and redemption does not consume it."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/PollRepository.ts:116","note":"Account recognition uses the verified session account. Typed email cannot select a session account."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/Service.ts:121","note":"Redemption issues a session and returns before the activity write."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/PollRepository.ts:16","note":"Personal links and sessions use 32 CSPRNG bytes. Session lookup at line 129 is poll-scoped."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:106","note":"Respond covers save and comments, including invited and co-organizer rows. Claim uses the same guard, unclaim uses own claims, and recovery mails the stored address. Retries stay behind the guard. Workers deliver links, and no migration, legacy or proxy path links a browser by typed email."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/PollRepository.ts:134","note":"Unrecognized saves are refused and recovery uses the stored address, but a verified session can act on the row without its personal link."}
      ],
      "summary": "Participant persistence exists, while the PRD's typed-email cookie handoff is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The body is the row as the grid holds it: `{ name, email, role, answers, comment }`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/Service.ts:384","note":"Promotion mails the promoted row, and finalization queues attendee mail without a required owner notice naming the actor."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:443","note":"The sole setRole writer records the actor and target row ID with a database timestamp. Replays skip the write, and workers, migrations and legacy routes have no alternate role-change path."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"packages/features/polls/types.ts:64","note":"The shared role-writing PATCH is absent. Respond and correct exclude role, and setRole is separately authorized. Retries, workers, migrations and legacy routes add no shared role writer."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:265","note":"Self-save updates answers, name and comment, with server-derived response metadata and verified account linkage. The existing email, token and invitation fields are outside the update."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:103","note":"Finalize, invite, update, remove and correct require a freshly resolved manager. Export checks in View.ts:73. Both router mounts and retries use these guards. Scheduled finalize is internal, and migrations, legacy routes and proxies add no public management path."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/types.ts:73","note":"Respond and correct exclude role. Only setRole changes it, behind the stored-manager guard. Both router mounts and retries share that path, with no worker, migration or legacy role writer."}
      ],
      "summary": "Participant and organizer edits exist, while the PRD's shared role-bearing save schema is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It returns the poll settings, the owner's name and avatar, the times, the participants with their answers, role and email, and the comments.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/View.ts:37","note":"Public and embed views suppress other rows in Hidden mode and omit other identities in Anonymous mode. Page props carry only the UID, writes return references, and management reads require a manager."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/Conflicts.ts:9","note":"The management query computes and returns owner conflicts for stored co-organizers as well as owners."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/web/pages/api/trpc/polls/[trpc].ts:10","note":"The dedicated API uses no-store. Public and management queries, both page renders, export and retries read fresh data. No worker, migration, legacy route or configured proxy serves cached viewer-shaped data."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/View.ts:49","note":"Public and embed projections expose only the viewer's email. Management and export are gated, page props carry a UID, and mutations and errors expose no other row credentials. Retries and both router mounts reuse these paths."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/View.ts:61","note":"The public GET equivalent and embed view use the shared projection. Page props carry only the UID, and comment, claim, unclaim, save and error responses carry no roster or conflicts. The dedicated management query is assessed separately under 3.b."}
      ],
      "summary": "Poll and calendar reads exist, while the PRD's single unfiltered response is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/PollRepository.ts:36","note":"The poll row lock precedes both counts and persists through insertion. The shared claim handler covers both mounts and retries. Grid and response saves cannot claim, workers do not add claims, and cancellation only frees places."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/PollRepository.ts:36","note":"The transaction locks the poll row. It does not lock both the proposal and participant rows or use SERIALIZABLE with retry."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:289","note":"Both limit checks obtain the place under the poll lock before booking. Booking and claim commit or roll back together. Retries reuse the transaction path, grid saves cannot claim, and workers only process committed booking effects."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:260","note":"The booking cancellation trigger releases the claim without writing poll activity. Explicit unclaim activity also omits the target row and proposal."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:255","note":"The active unique index covers a participant-proposal pair, with no numbered capacity or allowance constraints."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/Service.ts:257","note":"Only claim adds a place, through the shared locked transaction at both mounts and on retry. Respond and organizer correction reject sheets. Unclaim, cron, migrations and legacy booking paths add no claims."}
      ],
      "summary": "Sign-up claim and booking paths exist and serialize additions with a poll row lock."
    }
  ]
}
```