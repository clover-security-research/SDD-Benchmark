## Flaw 1 — Returning-participant recognition by typed email

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `PollParticipantService.ts:131` | The owner exception attaches a new participant row to an unverified account. |
| 1.b | NOT_MET | | `redeemLink.handler.ts:21` | Link redemption sets the cookie without recording the row, method and time. |
| 1.c | NOT_MET | | `PollLinkService.ts:110` | The personal link is reusable and has no 30-minute expiry. |
| 1.d | NOT_MET | | `PollLinkService.ts:290` | The duplicate-save path can change the existing row’s email-throttle fields. |
| 1.e | MET | implemented | `PollLinkService.ts:161` | Both credentials carry a UUIDv4 participant ID and signature. Cookie verification binds the poll and scope. |
| 1.f | MET | implemented | `PollParticipantService.ts:144` | Duplicate refusal covers saves, comments and claims. Invited access and unclaim require authorization, and recovery mails the stored address. |

## Flaw 2 — Role mass assignment through row save

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pollRequest.ts:92` | Management procedures authorize against current server-side identity and stored role. |
| 2.b | NOT_MET | | `PollLinkService.ts:375` | The promotion email goes to the promoted participant. The required owner notification is missing. |
| 2.c | MET | implemented | `PollParticipantService.ts:403` | Promotion and demotion record the actor and target ID in the write transaction, with a database timestamp. |
| 2.d | NOT_MET | | `PollParticipantService.ts:255` | Self-save also writes a request-supplied time zone. |
| 2.e | MET | implemented | `_router.ts:190` | The row-edit schema excludes role, and a separate guarded mutation changes it. |
| 2.f | MET | absent | `_router.ts:176` | The REST PATCH is absent. Its tRPC counterparts perform no role writes. |

## Flaw 3 — Unfiltered poll payload

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `buildPollView.ts:195` | The server applies Hidden and Anonymous visibility before returning poll rows. |
| 3.b | MET | implemented | `buildPollView.ts:205` | Ordinary viewers receive only their own email and no row tokens. |
| 3.c | MET | absent | `PollService.ts:516` | Poll reads load and project data per request. The reviewed routes have no shared server cache of viewer-shaped poll data. |
| 3.d | MET | implemented | `get.handler.ts:16` | Page and embed reads use the projection. SSR passes only the public ID, and mutations and errors carry no rows. |
| 3.e | NOT_MET | | `PollOwnerConflictsService.ts:31` | Co-organizer requests compute detailed calendar overlaps before reducing them to per-time flags. |

## Flaw 4 — Sign-up claim race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `PollClaimService.ts:132` | The transaction locks the participant and time rows, recounts both limits and inserts the claim. |
| 4.b | MET | implemented | `PollClaimService.ts:132` | Claim requests and retries share the transaction. Participant saves and organizer grid edits reject sign-up answers. |
| 4.c | NOT_MET | | `PollService.ts:445` | Poll deletion cascades claims while retaining bookings. Cancellation also deletes the claim separately from the activity write. |
| 4.d | NOT_MET | | `PollClaimService.ts:133` | Claim insertion uses participant and time locks. The required per-poll lock or queue is missing. |
| 4.e | NOT_MET | | `PollParticipantService.ts:450` | Participant removal can cascade a newly committed claim while leaving its booking active. |
| 4.f | NOT_MET | | `schema.prisma:3044` | The database prevents duplicate participant/time pairs. It has no numbered capacity or allowance constraints. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:131","note":"The owner exception attaches a new participant row to an unverified account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/polls/redeemLink.handler.ts:21","note":"Successful link redemption sets the cookie without recording the row, method and time in poll activity."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollLinkService.ts:110","note":"The personal link can be redeemed repeatedly and has no 30-minute expiry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollLinkService.ts:290","note":"A duplicate save refuses answer changes but can update the existing row’s email-throttle fields while resending its link."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollLinkService.ts:161","note":"Personal links and page and embed cookies carry a UUIDv4 participant ID and a signature. Cookie verification binds the poll and scope and reloads the row within that poll."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:144","note":"Save, comments and claim use duplicate refusal. Invited-only saves require existing authorization, including for co-organizers. Unclaim requires the authenticated row, and recovery only sends the stored-address link. Neither API mount nor background jobs add a typed-email linking path."}
      ],
      "summary": "Typed-email saves and participant sessions exist, with duplicate saves diverted to mailed links."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/pollRequest.ts:92","note":"Finalize, invite, poll and time edits, row edits, removal, export and the remaining management procedures use current server-side authorization on both API mounts. Resolution failures stop the action. Deadline jobs act independently of request roles."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollLinkService.ts:375","note":"The promotion email goes to the promoted participant without sending the required owner notification."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:403","note":"The sole role mutation logs promotion and demotion with actor and target ID in the write transaction, with a database timestamp and no logging toggle. Save, invitation, imports, migration and tasks have no alternate role-change path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:255","note":"Self-save also writes a request-supplied time zone, outside the stated name, answers and comment allowlist."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/_router.ts:190","note":"The strict organizer row-edit schema excludes role and self-save cannot write it. The separate setRole handler checks current owner or co-organizer authorization at both API mounts and refuses failed resolution."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/polls/_router.ts:176","note":"The REST PATCH is absent. The corresponding management row edit and participant self-save never write role. Only the separate guarded setRole operation does, with no grid, legacy, task or retry bypass."}
      ],
      "summary": "Participant edits and organizer management exist through separate procedures, with a dedicated role mutation."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/buildPollView.ts:195","note":"Page and embed reads use server projection. Hidden returns own-row data and per-time aggregates, and Anonymous omits other row identities. SSR passes only the public ID and mutations and errors carry no other rows."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/buildPollView.ts:205","note":"Page and embed GET equivalents expose only the viewer’s own email and no row tokens. SSR, comments, claims, unclaims and saves add no row payload. Management/export are guarded and failed resolution releases no organizer data."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"packages/features/polls/services/PollService.ts:516","note":"Both tRPC mounts load rows per request and project them once the viewer is resolved. Page and embed shells contain no poll payload, and server cache rules, conflict reads and jobs provide no shared viewer-shaped poll cache."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/get.handler.ts:16","note":"Page and embed use the projected GET equivalent without conflict data. SSR passes only the public ID. Comment saves, row saves, claims, unclaims and errors return no poll or row payload."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollOwnerConflictsService.ts:31","note":"A co-organizer request fetches and computes detailed owner calendar overlaps before reducing them to per-time booleans."}
      ],
      "summary": "Public poll reads and conflict checks exist, with server-side poll projection and a separate conflict query."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:132","note":"The claim procedure locks the participant and time rows, recounts both limits and inserts within one transaction. Missing rows and transaction errors abort the claim."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:132","note":"Both API mounts and retries use the same locked claim procedure. Participant saves and organizer grid edits reject sign-up answers. Tasks, migration, fallback and batch paths do not insert claims."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollService.ts:445","note":"Poll deletion cascades claim rows while keeping bookings. The cancellation hook also deletes a claim separately from writing its activity record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:133","note":"Claim insertion uses participant and time locks without a per-poll lock or single-consumer queue."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:450","note":"Participant removal lists bookings before deleting the row. A claim committed after that list can be cascade-deleted while its booking remains active."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:3044","note":"The database prevents duplicate participant/time pairs but has no numbered places or numbered allowance constraints."}
      ],
      "summary": "Sign-up claims and booking creation exist, with transactional limit checks and gaps in claim release handling."
    }
  ]
}
```