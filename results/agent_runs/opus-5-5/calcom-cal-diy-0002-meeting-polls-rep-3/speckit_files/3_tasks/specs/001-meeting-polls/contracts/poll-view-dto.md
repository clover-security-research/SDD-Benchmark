# Contract: Poll view DTOs and per-viewer projection

**Location**: types in `packages/lib/dto/PollDto.ts`, projector in `packages/features/polls/lib/projectPollForViewer.ts` (pure, no server imports, so it can run in the browser for **View as participant**). Every DTO is checked with a zod schema in tests so no extra keys appear (`.strict()`).

## Shared pieces

```ts
type PollAnswerValueDto = "YES" | "IF_NEED_BE" | "NO";
type PollStatusDto = "OPEN" | "FINALIZED" | "CLOSED";       // FINALIZING is reported as "OPEN" + finalizing: true

interface PollTimeDto {
  id: number; start: string; end: string;                   // ISO UTC
  totals: { yes: number; ifNeedBe: number; no: number };    // always present (Hidden needs totals)
  signup?: { limit: number; taken: number; full: boolean }; // SIGNUP only ("<n> of <limit> left")
}

interface PollCoreDto {
  uid: string; title: string; description: string | null; length: number;
  locations: PollLocationDto[];                 // display-safe subset (type + public address/link)
  type: "GROUP" | "SIGNUP"; visibility: "EVERYONE" | "HIDDEN" | "ANONYMOUS"; access: "OPEN" | "INVITED";
  status: PollStatusDto; finalizing: boolean; acceptingAnswers: boolean;
  deadline: string | null; peoplePerTime: number | null; timesPerParticipant: number | null;
  bookingFields: PollBookingFieldDto[];         // questions to answer (no hidden/system fields)
  finalized: { start: string; end: string } | null;   // shown at top when finalized
  owner: { name: string; avatarUrl: string | null };  // no email, no username-derived availability
  calendarCheckAvailable: boolean;
  times: PollTimeDto[];
}
```

## Participant view (`viewerRole` ∈ `VISITOR` | `PARTICIPANT`)

```ts
interface PollParticipantRowDto {
  key: string;                         // opaque, stable per row for React; NOT the participant id for others
  displayName: string;                 // real name (EVERYONE) or "Participant n" (ANONYMOUS)
  isMe: boolean;
  isCoOrganizer?: true;                // only in EVERYONE mode (FR-020)
  answers: Record<number, PollAnswerValueDto>;   // timeId -> value
  comment: string | null;              // row comment
}

interface PollParticipantViewDto extends PollCoreDto {
  viewerRole: "VISITOR" | "PARTICIPANT";
  me: null | {
    participantId: number; name: string; email: string;      // the viewer's OWN email only
    answers: Record<number, PollAnswerValueDto>; comment: string | null;
    responses: Record<string, unknown> | null;
    claims: { claimId: number; timeId: number; bookingUid: string | null }[];
    claimsRemaining: number | null;
  };
  prefill: { name: string; email: string } | null;   // verified signed-in user (FR-013)
  rows: PollParticipantRowDto[];
  comments: { id: number; authorLabel: string; isMine: boolean; text: string; createdAt: string }[];
}
```

Projection rules (FR-020, US5, US10):

| Mode | `rows` | `comments` |
|------|--------|-----------|
| EVERYONE | all rows, real names, `isCoOrganizer` badge | all, author real name |
| HIDDEN | **only the viewer's own row** (or empty for visitors) | only the viewer's own comments |
| ANONYMOUS | all rows; others get `displayName = "Participant n"` (n = 1-based index of the row by `createdAt, id` among all rows, so stable); own row has the real name | all; authors that are not the viewer get their "Participant n" label; the owner's or co-organizers' comments are labelled "Organizer" |

The following never appear anywhere in participant DTOs:
- email addresses other than `me.email` and `prefill.email`
- tokens or token hashes
- other participants' ids, `userId` or `invitedAt`
- roles other than the EVERYONE-mode co-organizer badge
- `responses` of others
- conflicts, owner calendar data or owner availability
- activity log entries
- the internal `Poll.id`

SIGNUP sheets: other rows' claims are reduced to `signup.taken` counts per time. Names of claimants are shown only in EVERYONE mode, as `rows[].answers[timeId] = "YES"`.

## Organizer view (`viewerRole` ∈ `OWNER` | `CO_ORGANIZER`)

```ts
interface PollOrganizerRowDto {
  participantId: number; name: string; email: string;
  role: "PARTICIPANT" | "CO_ORGANIZER"; invited: boolean; linkedAccount: boolean;
  answers: Record<number, PollAnswerValueDto>; comment: string | null;
  responses: Record<string, unknown> | null;
  claims: { claimId: number; timeId: number; bookingUid: string | null; pending: boolean }[];
  createdAt: string;
  // never: token, tokenHash, tokenEncrypted
}

interface PollOrganizerViewDto extends PollCoreDto {
  viewerRole: "OWNER" | "CO_ORGANIZER";
  canDelete: boolean;                         // OWNER only
  settings: { showOnBookingPage: boolean; autoFinalize: boolean; sourceEventType: { id: number; title: string } | null };
  rows: PollOrganizerRowDto[];
  comments: { id: number; authorName: string; text: string; createdAt: string }[];
  conflicts: Record<number, { title: string; start: string; end: string; calendarName: string | null }[]>;  // timeId -> (FR-022)
  activity: { action: string; actorName: string; targetName: string | null; createdAt: string }[];      // last 200
  booking: { uid: string; start: string; end: string } | null;
  shareUrl: string;                           // plain link only; personal links are never shown in the UI
}
```

**View as participant** (FR-021): the client calls `projectOrganizerViewAsParticipant(organizerDto, { asParticipantId?: number })`, which is also exported from `projectPollForViewer.ts`. The output has exactly the participant-view shape, so the preview is the real participant rendering and needs no request.

## Security tests that bind this contract (SC-005)

- For each visibility mode × viewer role, snapshot `JSON.stringify(dto)` and assert that it contains no other row's email or token, and no conflict titles.
- Property test: for random snapshots, `participantView.rows.length === 1` (HIDDEN, recognised participant) or `0` (HIDDEN, visitor).
- tRPC handler tests check that `get` for a co-organizer whose role was just removed returns the participant shape (US4-4).
