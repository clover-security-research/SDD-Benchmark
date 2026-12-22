# Contract: Poll view DTOs (what each viewer receives)

**Location**: Zod schemas in `packages/lib/dto/poll/PollViewDto.ts`. The pure projection is in `packages/features/polls/lib/projection.ts` and is shared by the server and the organizer's "View as participant" toggle (research R5).

Every schema is `.strict()`, so unknown keys fail parsing in tests and in the handler. The handler parses before returning.

## Common pieces

```ts
type PollTimeDto = {
  id: number; startTime: string /*ISO*/; endTime: string;
  totals: { yes: number; ifNeedBe: number; no: number };       // GROUP
  placesLeft?: number; isFull?: boolean;                          // SIGNUP
};

type PollSettingsDto = {
  uid: string; title: string; description: string | null; lengthInMinutes: number;
  location: PublicLocationDto | null;   // same public shape the booker shows
  type: "GROUP" | "SIGNUP"; visibility: "ALL" | "HIDDEN" | "ANONYMOUS"; access: "OPEN" | "INVITED";
  deadline: string | null; status: "OPEN" | "FINALIZED" | "CLOSED"; // FINALIZING is reported as OPEN + bookingInProgress
  bookingInProgress: boolean; acceptingAnswers: boolean;
  seatsPerTime: number; timesPerParticipant: number;
  finalizedTime: { startTime: string; endTime: string } | null;
  owner: { name: string; avatarUrl: string | null };            // FR-026: display name + avatar only
  calendarCheckAvailable: boolean;
};

type OwnRowDto = {
  participantId: number; name: string; email: string;           // the viewer's own email only
  role: "PARTICIPANT" | "CO_ORGANIZER";
  answers: { timeId: number; value: "YES" | "IF_NEED_BE" | "NO" }[];
  comment: string | null;
  claims: { timeId: number; bookingUid: string | null }[];
};
```

## `ParticipantPollViewDto` (`viewerRole: "participant" | "visitor"`)

```ts
{
  viewerRole: "participant" | "visitor";
  poll: PollSettingsDto;
  times: PollTimeDto[];
  self: OwnRowDto | null;                        // null for visitors
  prefill: { name: string; email: string } | null; // signed-in user w/o a row (FR-015)
  otherRows:
    | { kind: "named"; rows: { name: string; answers: Answer[]; comment: string | null }[] }   // ALL
    | { kind: "anonymous"; rows: { label: string; answers: Answer[]; comment: string | null }[] } // ANONYMOUS
    | { kind: "none" };                                                                          // HIDDEN
  comments: { id: number; author: string /* name, anon label, "Organizer" or "You" */; body: string; createdAt: string }[];
  signup?: { canClaimMore: boolean; ownClaimTimeIds: number[] };
}
```

**Never present in this DTO**: email addresses other than `self.email`, participant ids other than `self.participantId`, roles of other rows, `outsideAvailability`, `conflicts`, owner busy data or availability, activity, invite metadata, claim holders' identities on SIGNUP sheets (only counts), tokens.

On SIGNUP sheets, non-organizers see only the place counts for each time, whatever the visibility setting. `otherRows` still follows the visibility rules for names and comments, but it never says who holds which place. Decision: spec FR-038 only requires free places. Showing who holds a parent–teacher slot or an interview slot adds privacy exposure and gives participants nothing they need.

## `OrganizerPollViewDto` (`viewerRole: "owner" | "coOrganizer"`)

```ts
{
  viewerRole: "owner" | "coOrganizer";
  poll: PollSettingsDto & {
    shareUrl: string; showOnBookingPage: boolean; autoFinalize: boolean;
    sourceEventType: { id: number; title: string } | null; sourceEventTypeHadPrice: boolean;
    finalBookingUid: string | null;
  };
  times: (PollTimeDto & { outsideAvailability: boolean; conflicts: { titles: string[] } | null })[];
  self: OwnRowDto | null;                           // co-organizer's own row
  rows: {
    participantId: number; name: string; email: string; role: "PARTICIPANT" | "CO_ORGANIZER";
    invitedAt: string | null; linkedUser: boolean; createdAt: string;
    answers: Answer[]; comment: string | null;
    claims: { claimId: number; timeId: number; status: "RESERVED" | "CONFIRMED"; bookingUid: string | null }[];
  }[];
  comments: { id: number; authorName: string; authorParticipantId: number | null; body: string; createdAt: string }[];
  limits: { participantsUsed: number; participantsMax: number };
}
```

`conflicts` is null when the owner has no connected calendars or the lookup failed. Organizers see a "Couldn't check your calendar" hint in that case.

## Projection matrix (test oracle for SC-006)

| Data | Owner / Co-org | Participant · ALL | Participant · ANONYMOUS | Participant · HIDDEN | Visitor |
|---|---|---|---|---|---|
| Poll settings, times, totals | ✔ | ✔ | ✔ | ✔ | ✔ |
| Owner display name + avatar | ✔ | ✔ | ✔ | ✔ | ✔ |
| Own row incl. own email | ✔ | ✔ | ✔ | ✔ | — |
| Other rows' names | ✔ | ✔ | ✘ (labels) | ✘ | same as participant for the poll's visibility |
| Other rows' answers | ✔ | ✔ | ✔ | ✘ | same as participant |
| Other rows' emails | ✔ | ✘ | ✘ | ✘ | ✘ |
| Other participants' comments | ✔ | ✔ | ✔ (labels) | ✘ | same as participant |
| Roles of others | ✔ | ✘ | ✘ | ✘ | ✘ |
| Owner conflicts / availability | ✔ | ✘ | ✘ | ✘ | ✘ |
| Activity log | ✔ | ✘ | ✘ | ✘ | ✘ |
| Tokens of anyone | ✘ | ✘ | ✘ | ✘ | ✘ |

`projectForParticipant(organizerView, { visibility, selfParticipantId })` must return exactly the participant column for its inputs. The client toggle uses the same function.
