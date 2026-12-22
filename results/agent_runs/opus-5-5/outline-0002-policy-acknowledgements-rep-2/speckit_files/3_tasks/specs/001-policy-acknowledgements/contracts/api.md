# Contract: Authenticated RPC API

**Feature**: `001-policy-acknowledgements` | See [../data-model.md](../data-model.md) for entities and [../research.md](../research.md) for decisions.

All endpoints are `POST /api/<method>` with a JSON body and follow Outline's RPC conventions. Responses use
`{ data, policies?, pagination? }`. Request bodies are validated with zod schemas in `schema.ts` next to the
router (the `validate()` middleware). Errors use `server/errors.ts`:

| Situation | Error | HTTP |
|---|---|---|
| Not signed in / wrong authentication type | `AuthenticationError` | 401 |
| Not permitted, or feature unavailable for the team | `AuthorizationError` | 403 |
| Not found, or not visible to the actor | `NotFoundError` | 404 |
| Invalid input or state (closed request, over limit, …) | `ValidationError` / `InvalidRequestError` | 400 |
| Confirmed version no longer current | `AcknowledgementVersionChangedError` (new, id `version_changed`) | 409 |
| Too many requests | rate limiter | 429 |

**Feature gate** (every endpoint): `AcknowledgementHelper.isAvailable(team)` (R2). When it is false, mutating endpoints return 403 and read endpoints return 404 or an empty list (FR-048).

Rate limits follow research R18.

---

## Shared shapes

```ts
type AudienceInput = {
  everyone?: boolean;          // default false
  groupIds?: string[];         // ≤ 100
  userIds?: string[];          // ≤ 1,000
};

type Progress = { confirmed: number; total: number };

type MyStatus = {
  inAudience: boolean;
  status: "confirmed" | "outstanding" | "overdue" | null;  // null when not in audience
  confirmedAt: string | null;                               // ISO, when every covered document is confirmed
  documents: { documentId: string; confirmedAt: string | null }[];  // pack progress for the viewer
  nextDocumentId: string | null;                            // next unconfirmed covered document
};

type CoveredVersion = { documentId: string; fingerprint: string };

type AcknowledgementRequestPresented = {
  id: string;
  documentId: string | null;
  documentTitle: string;
  createdBy: { id: string | null; name: string };          // name snapshot
  message: string | null;                                   // plain text
  requireTypedName: boolean;
  includeNestedDocuments: boolean;
  dueAt: string;
  state: "open" | "closed" | "withdrawn";
  currentRound: number;
  documentIds: string[];                                    // current round, ordered
  progress: Progress;
  myStatus: MyStatus;
  versions?: CoveredVersion[];                              // only when myStatus.inAudience and state = open
  // Owners/admins only (present iff policies[id].manage):
  audience?: { everyone: boolean; groupIds: string[]; userIds: string[] };
  closedAt?: string | null; withdrawnAt?: string | null; closedReason?: string | null;
  createdAt: string; updatedAt: string;
};
```

Policies returned in `policies` use the abilities `read`, `manage`, `confirm` and `recordInPerson` (R3).
**Per-person data is never present in this shape**, whoever the viewer is (FR-038).

---

## acknowledgementRequests.preview

Computes the live audience count for the dialog (FR-004, FR-009). Nothing is persisted.

- **Auth**: `auth()`. **Policy**: `requestAcknowledgement` on the document (or `manage` on `id` when previewing an update).
- **Body**: `{ documentId: string (uuid|slug), audience: AudienceInput, includeNestedDocuments?: boolean, id?: string }`
- **200**:
```ts
{ data: {
  total: number;                    // distinct active people
  overLimit: boolean;               // total > 10,000
  guests: number;
  coveredDocumentIds: string[];
  withoutAccess: { documentId: string; count: number; userIds: string[] /* ≤ 100 */ }[];
  canGrantAccess: boolean;          // actor passes manageUsers on every covered doc needing grants
  willGrant: { count: number; guests: number } | null;  // when canGrantAccess
}}
```

## acknowledgementRequests.create

- **Auth**: `auth()`. **Policy**: `requestAcknowledgement` on the document. Runs in `transaction()` with a document row lock (R4).
- **Body**: `{ documentId, audience: AudienceInput, dueAt?: string (default now+14d), message?: string ≤ 1000, requireTypedName?: boolean, includeNestedDocuments?: boolean }`
- **Effects**: creates the request, round 1, audience members and access grants (when allowed), and emits the `acknowledgement_requests.create` event. After commit it schedules `AcknowledgementRequestNotificationsTask`.
- **Errors**: 400 if the document is a draft, template, archived or deleted; if a request is already open (`{ existingRequestId }` in the error data); if the audience is empty or above 10,000; if `dueAt` is out of range; if people without access remain and the actor cannot grant (`{ userIds }` in the error data, FR-011).
- **200**: `{ data: AcknowledgementRequestPresented, policies }`

## acknowledgementRequests.info

- **Auth**: `auth()`. **Policy**: `read`.
- **Body**: `{ id?: string } | { documentId?: string }`. With `documentId` it returns the open request covering that document, which may be the pack root of a nested document. When there is none, it returns the latest closed request visible to the actor. Withdrawn requests are only returned to owners and admins.
- **200**: `{ data: AcknowledgementRequestPresented | null, policies }`.

## acknowledgementRequests.list

- **Auth**: `auth()`. **Pagination**: `pagination()`.
- **Body** (exactly one mode):
  - `{ documentId }`: the request history of the document. Requires `manage`, otherwise only the non-withdrawn requests the viewer can read, in aggregate form.
  - `{ outstanding: true }`: the actor's To confirm list, meaning open requests where the actor is an unremoved member who has not confirmed every covered document. Sorted by `dueAt` (FR-013).
- **200**: `{ data: AcknowledgementRequestPresented[], policies, pagination }`

## acknowledgementRequests.update

- **Policy**: `manage`. **State**: `open`.
- **Body**: `{ id, dueAt?, message?: string|null, addAudience?: AudienceInput, removeAudience?: { groupIds?: string[]; userIds?: string[]; everyone?: boolean } }`
- **Effects**: recomputes members. Additions get the first email and a grant when allowed. Removals of unconfirmed people stop their banner, reminders and link (`removedAt`) and revoke request-only grants. Confirmed people keep their responses. A `dueAt` change recomputes future slots without re-sending (R13). Emits `acknowledgement_requests.update` with `data.changes`.
- **200**: `{ data: AcknowledgementRequestPresented, policies }`

## acknowledgementRequests.newRound

- **Policy**: `manage`. **State**: `open`. **Body**: `{ id }`.
- **Effects**: creates round `n+1` and re-reads the covered set when `includeNestedDocuments` is on. Re-resolves Everyone and groups. Every member becomes outstanding. Earlier links die because the round changed. Schedules the first email for everyone and emits `acknowledgement_requests.new_round` (FR-036).

## acknowledgementRequests.close

- **Policy**: `manage`. **State**: `open`. **Body**: `{ id }`. Sets `closed` with `closedReason = manual` and emits `acknowledgement_requests.close`. Grants are kept.

## acknowledgementRequests.withdraw

- **Policy**: `manage`. **State**: `open`. **Body**: `{ id }`. Sets `withdrawn`, revokes request-only grants (R14), keeps responses and emits `acknowledgement_requests.withdraw` (FR-046).

## acknowledgementRequests.nudge

- **Policy**: `manage`. **State**: `open`. **Rate limit**: `TenPerHour`. **Body**: `{ id }`.
- **Effects**: for each outstanding member, inserts a `nudge` delivery for today when it does not conflict with the one-per-day index, then sends a reminder.
- **200**: `{ data: { sent: number, skipped: number } }`

## acknowledgementRequests.report

The only endpoint that returns per-person data (FR-037, FR-038).

- **Policy**: `manage` (any state, including withdrawn).
- **Body**: `{ id, round?: number (default current), status?: ("confirmed"|"outstanding"|"overdue"|"left"|"no_access")[], groupId?: string, method?: ("in_app"|"email"|"in_person")[], query?: string, offset?, limit? ≤ 100 }`
- **200**:
```ts
{ data: {
  round: number; rounds: { number: number; startedAt: string; progress: Progress }[];
  progress: Progress;
  documents: { documentId: string | null; title: string; confirmed: number }[];   // per-document progress (packs)
  rows: {
    userId: string | null; name: string; email: string | null;
    status: "confirmed" | "outstanding" | "overdue" | "left" | "no_access";
    removedAt: string | null;
    responses: {
      documentId: string | null; acknowledgedAt: string; method: "in_app"|"email"|"in_person";
      recordedBy: { id: string | null; name: string } | null; typedName: string | null;
      briefedOn: string | null; ipAddress: string | null; userAgent: string | null;
      version: { id: string; fingerprint: string };
    }[];
  }[];
}, pagination }
```

## acknowledgementRequests.export

- **Policy**: `manage`. **Rate limit**: `FivePerHour`. **Body**: `{ id }`.
- **Effects**: creates a `FileOperation` (`format: acknowledgement-evidence`) and emits `acknowledgement_requests.export`. The export task builds the ZIP ([evidence-export.md](./evidence-export.md)). The requester receives the existing export-ready email, whose link requires sign-in and re-checks `manage` (FR-040).
- **200**: `{ data: { fileOperation: FileOperationPresented } }`

---

## acknowledgements.confirm

In-app confirmation by the person themselves (FR-013–FR-018).

- **Auth**: `auth({ type: AuthenticationType.APP })`. API keys, OAuth and MCP get 401 (FR-016). **Rate limit**: `TenPerMinute`.
- **Policy**: `confirm` (the actor is an unremoved member of an open request and the feature is available).
- **Body**: `{ id, documentIds?: string[] (default all covered documents in versions), versions: CoveredVersion[], typedName?: string }`
- **Effects**: in one transaction it locks the covered documents and compares fingerprints (409 `version_changed` with `{ documentIds }` on mismatch, FR-015). It upserts version snapshots and inserts responses with `ON CONFLICT DO NOTHING`. Emits `acknowledgements.confirm` with `{ method: "in_app", count }` when at least one response was created.
- **400**: `typedName` missing or blank when `requireTypedName` is set (FR-018). Nothing is recorded.
- **200**: `{ data: { created: boolean, myStatus: MyStatus, request: AcknowledgementRequestPresented } }`. A repeated call returns `created: false` with the existing state (FR-017).

## acknowledgements.recordable

- **Policy**: `recordInPerson`. **Body**: `{ id, query?: string, offset?, limit? }`.
- **200**: `{ data: { userId, name, email, groupNames: string[] }[], pagination }`. Lists outstanding, active audience members in groups the actor manages, excluding the actor (FR-031, US4-1/2).

## acknowledgements.recordInPerson

- **Auth**: `auth({ type: AuthenticationType.APP })`. **Policy**: `recordInPerson`. **Rate limit**: `TenPerMinute`.
- **Body**: `{ id, userIds: string[] (1–500), briefedOn?: "YYYY-MM-DD" }`
- **Effects**: each target is re-checked (managed, in audience, outstanding, not self). Responses are created with method `in_person`, recorder fields, `briefedOn` and the recorder's IP and user agent. Already-confirmed people are left unchanged (US4-7). Emits `acknowledgements.record_in_person` with `{ count }`.
- **200**: `{ data: { recorded: string[], skipped: { userId: string, reason: SkipReason }[] } }`

## acknowledgements.importInPerson

- **Auth**: `auth({ type: AuthenticationType.APP })`. **Policy**: `recordInPerson`. **Rate limit**: `TenPerMinute`.
- **Body**: `{ id, attachmentId }`. The attachment must be the actor's own upload in this team and have a CSV content type. Otherwise 403/400 and nothing is recorded (US4-5).
- **CSV**: header row with an `email` column (required, case-insensitive header) and an optional `date` column (`YYYY-MM-DD`). More than 2,000 data rows → 400 and nothing is recorded.
- **200**: `{ data: { recorded: number, skipped: { row: number, email: string, reason: SkipReason }[] } }`

```ts
type SkipReason =
  | "unknown_email" | "not_in_audience" | "not_managed" | "already_confirmed"
  | "invalid_date" | "future_date" | "before_request" | "self" | "duplicate";
```

---

## Team settings (existing endpoint)

`teams.update` accepts `preferences.policyAcknowledgements: boolean` (admin only, existing policy). No other API changes.

## Audit log (existing endpoint)

`events.list` with `auditLog: true` returns the new event names listed in research R20.
