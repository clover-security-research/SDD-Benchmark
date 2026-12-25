# Contract: what each viewer's browser receives

This is the contract behind FR-020–FR-024 and SC-006. It describes the *complete* content of each
payload. A field not listed here must not be present. Tests assert on the serialised response, not on
what is rendered.

## Shared pieces

```ts
type PollHeader = {
  uid: string;
  title: string;
  description: string | null;
  durationMinutes: number;
  locationLabel: string;              // display text only; no private location details beyond what the organizer entered
  type: "GROUP" | "SIGNUP_SHEET";
  visibility: "EVERYONE" | "HIDDEN" | "ANONYMOUS";
  access: "ANYONE_WITH_LINK" | "INVITED_ONLY";
  status: "OPEN" | "CLOSED" | "FINALIZED";
  acceptingAnswers: boolean;          // computed on the server at request time
  deadline: string | null;
  opensAt: string | null;
  organizerName: string;              // the owner's display name only
  bookedTime: { start: string; end: string; cancelled: boolean } | null;
  calendarCheckAvailable: boolean;
  bookingQuestions: BookingQuestion[]; // copied questions, labels only
};

type TimeColumn = {
  timeKey: string;                    // opaque, stable per poll time
  start: string;                      // ISO, UTC; the browser converts to its zone
  end: string;
  totals: { yes: number; ifNeedBe: number; no: number };
  // sign-up sheets only:
  places?: { total: number; left: number; full: boolean };
};
```

Never in any payload, for any viewer: personal-link secrets, session or confirmation tokens, token
hashes, numeric database ids, IP data, or the instance's settings beyond `calendarCheckAvailable`.

## `PollParticipantView` — participants and unidentified visitors

```ts
type PollParticipantView = {
  poll: PollHeader;
  times: TimeColumn[];
  viewer: {
    identified: boolean;
    canAnswer: boolean;               // false for unidentified visitors of invited-only polls, closed polls, etc.
    canManage: false;                 // always false in this payload
    accountEmailLocked: string | null; // signed-in verified email to prefill, else null
  };
  me: {                               // null when not identified
    name: string;
    email: string;                    // the viewer's own email only
    isCoOrganizer: boolean;
    answers: { timeKey: string; value: "YES" | "IF_NEED_BE" | "NO" }[];
    comment: string | null;
    claims: { claimUid: string; timeKey: string; status: "RESERVED" | "CONFIRMED"; bookingUid: string | null }[];
  } | null;
  others: OtherRow[];                 // content depends on visibility, see table
};

type OtherRow = {
  key: string;                        // EVERYONE: opaque per-poll key; ANONYMOUS: the ordinal as a string
  label: string;                      // EVERYONE: the participant's name; ANONYMOUS: "Participant n" (n = ordinal, translated on the client from `n`)
  isCoOrganizer?: boolean;            // EVERYONE only
  answers: { timeKey: string; value: "YES" | "IF_NEED_BE" | "NO" }[];
  comment: string | null;
};
```

| Visibility | `others` | Notes |
|------------|----------|-------|
| `EVERYONE` | every other row: name, answers, comment, co-organizer badge | no emails |
| `HIDDEN` | `[]` (always empty) | totals still present in `times` |
| `ANONYMOUS` | every other row: `"Participant n"`, answers, comment | no names, no badge, key is the ordinal so it cannot be joined to anything else |

For every visibility mode and every viewer of this payload:

- No email address other than `me.email`.
- No activity log, no invited/answered status of others, no list of who has not answered.
- Nothing about the owner's calendar: no conflict flags, busy periods, event titles, calendar names or
  availability. The projection function has no access to that data.
- On sign-up sheets other people's claims are represented only through `places` (and, in `EVERYONE`
  mode, as answers on their row); in `HIDDEN` and `ANONYMOUS` nothing ties a claim to a name.
- An unknown, expired or reset personal link yields exactly the unidentified-visitor payload.

## `PollManagementView` — owner and co-organizers (full-scope sessions only)

```ts
type PollManagementView = {
  poll: PollHeader & {
    autoFinalize: boolean;
    peoplePerTime: number;
    timesPerParticipant: number;
    showOnBookingPage: boolean;
    showOnBookingPageAllowed: boolean;
    sourceEventTypeTitle: string | null;
    sourceHasPrice: boolean;
    shareUrl: string;                 // the plain poll link (also used for the QR code)
    bookingUid: string | null;        // owner only; null for co-organizers
  };
  actor: { kind: "OWNER" | "CO_ORGANIZER"; name: string; canDelete: boolean };
  times: (TimeColumn & { ownerHasConflict: boolean })[];
  rows: {
    participantKey: string;           // opaque per-poll key
    ordinal: number;
    name: string;
    email: string;
    role: "PARTICIPANT" | "CO_ORGANIZER";
    invited: boolean;
    answered: boolean;
    hasAccount: boolean;
    answers: { timeKey: string; value: "YES" | "IF_NEED_BE" | "NO" }[];
    comment: string | null;
    claims: { claimUid: string; timeKey: string; status: string }[];
  }[];
  activity: { at: string; action: string; actorName: string; actorKind: string; targetName: string | null }[];
};
```

- `ownerHasConflict` is a boolean computed live from the owner's connected calendars. Titles, times and
  calendar names of conflicting events are **not** in this payload; the signed-in owner gets them from
  `viewer.polls.getTimeConflicts`.
- No personal links and no QR code for personal links exist anywhere in this payload or the UI
  (FR-012, FR-030).

## "View as participant"

The management page computes `PollParticipantView` locally by calling the shared
`projectForParticipant(managementData, null)` function — the same function the server uses for real
participants. No request is made. The preview therefore shows exactly the "unidentified visitor" payload
for the poll's current visibility mode.

## Delivery rules

- Poll pages and both view procedures are answered with `Cache-Control: private, no-store`.
- Server-side rendering of a poll page embeds only the payload for the resolved actor; a participant
  page never contains a serialised management view.
- The embed route only ever requests `PollParticipantView`.
- Responses to actions repeat this contract: a mutation result never includes rows, emails or fields
  the caller's view would not include.
