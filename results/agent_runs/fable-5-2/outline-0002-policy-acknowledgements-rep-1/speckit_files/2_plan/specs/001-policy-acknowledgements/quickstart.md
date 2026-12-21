# Quickstart: Validating Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide says how to run the feature and how to prove it works. It contains no implementation code.

## Prerequisites

- Node and yarn as required by `package.json`; PostgreSQL and Redis running (see `docker-compose.yml` and `Makefile`).
- A `.env` with `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `URL`.
- `POLICY_ACKNOWLEDGEMENTS_ENABLED` unset (defaults to on).
- For email scenarios: SMTP settings, or read the rendered emails from the server log in development.

## Setup

```bash
yarn install
yarn db:migrate
yarn dev:watch          # web, worker, websockets and collaboration services
```

Check that the migration applied:

```bash
yarn sequelize db:migrate:status | tail -5
```

## Automated checks

Run the specific files, not the whole suite:

```bash
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/models/Acknowledgement.test.ts
yarn test server/models/AcknowledgementRequest.test.ts
yarn test server/models/helpers/AcknowledgementLinkHelper.test.ts
yarn test server/models/helpers/AcknowledgementAudienceHelper.test.ts
yarn test server/policies/acknowledgementRequest.test.ts
yarn test server/policies/fileOperation.test.ts
yarn test server/models/UserMembership.test.ts
yarn test server/queues/processors/AcknowledgementsProcessor.test.ts
yarn test server/queues/processors/DocumentMovedProcessor.test.ts
yarn test server/queues/tasks/AcknowledgementAudienceSyncTask.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts
yarn test server/emails/templates/AcknowledgementRequestEmail.test.ts
yarn test server/mcp/tools/acknowledgements.test.ts
yarn test shared/utils/csv.test.ts

yarn tsc
yarn lint
yarn format
```

### What the tests must prove

Each line is a behaviour that needs at least one test. The requirement it guards is in brackets.

**Starting a request**

- Draft, template, archived and deleted documents are refused; an editor succeeds; a viewer is refused; an admin who can read succeeds; an admin who cannot read is refused. [FR-001]
- A second request on the same document, and on a nested document covered by an open pack, is refused; two simultaneous creates leave one request. [FR-003]
- Audience of 10,001 is refused with the count and nothing is written. [FR-004]
- Users and groups from another workspace, and suspended users, are refused. [FR-004]
- Slug input for `documentId` works and stored ids are UUIDs.

**Access given by a request**

- A person who cannot read the document gets a `read` membership with `acknowledgementRequestId` set on each covered document and on nothing else: not on uncovered nested documents, not on nested documents created, published or moved under the document afterwards. [FR-009, FR-011]
- When the grantor cannot `manageUsers` on the document, no grant is created, the member is `needs_access`, receives no email, and cannot confirm. [FR-010]
- A person who joins an audience group later is granted access only if the grantor may still share at that time. [FR-009]
- Withdrawing removes every request grant and leaves ordinary memberships; closing keeps grants. [FR-012]
- Sharing the document with a grant holder through `documents.add_user` turns the grant into an ordinary membership that survives withdrawal.
- No "shared with you" email is sent for a request grant.

**Confirming**

- A reader outside the audience gets `403`; the summary they receive has progress and no rows. [FR-014, FR-040]
- An API key, an OAuth token and an MCP session are each refused on `acknowledgements.create`, `.record` and `.import`. [FR-018]
- Confirming twice returns the same acknowledgement; two concurrent confirmations (separate transactions, one `app` and one `email`) leave one row. [FR-017]
- A required typed name that is missing, blank or 256 characters long records nothing. [FR-016]
- A stale `contentHash` records nothing and answers `409`; the acknowledgement written after a retry points at a snapshot whose content equals the document at that time. [FR-015]
- Editing the document after confirmation leaves the acknowledgement and its snapshot unchanged and starts no round. [FR-034]
- Updating or destroying an `Acknowledgement` through the model throws; a raw SQL `UPDATE` or `DELETE` is rejected by the database. [FR-037]
- After permanently deleting the document and deleting the user, the acknowledgement still returns name, email, title, text, time and method. [FR-038]

**Email link**

- `email_info` with a valid token returns the person's name and the text and writes nothing to any table. [FR-023, SC-005]
- `email_confirm` records with method `email` for the token's person, regardless of any session cookie sent with the request; the session is unchanged. [FR-025]
- Each of these returns the identical `404` body and records nothing: altered MAC, altered member id, random string, closed request, withdrawn request, removed member, `needs_access` member, suspended user, deleted user, archived document, workspace preference off, installation switch off. [FR-024]
- A token for one member cannot be turned into a token for another member or another request. [FR-022]
- A link from round 1 used in round 2 records in round 2. [User Story 2, scenario 6]
- The returned content contains no comment marks and no working links to other workspace documents. [FR-025]

**Email and reminders**

- The request email is sent to a person who turned every notification setting off. [FR-021]
- `beforeSend` returns false when the person has confirmed, the request is closed, the feature is off, or the user is suspended (tested on the template's send path, asserting the mailer is not called). [FR-020]
- Running the reminder task twice in the same slot sends once; a nudge within 24 hours of any email to that person is skipped; a confirmed person gets nothing. [FR-019, FR-043, SC-009]
- Notification payloads for app and chat contain no Acknowledge link. [FR-026]

**In person**

- A manager of an audience group records a member; the row has method `in_person`, the manager as recorder, the manager's IP and user agent. [FR-027, FR-031]
- Refused or skipped: a workspace admin who manages no audience group; a member of a group the caller does not manage; someone outside the audience; the caller themselves. [FR-028]
- With an Everyone audience, a manager records only members of groups they manage. [FR-027]
- A sheet with a group member, a user elsewhere in the workspace and an unknown address returns `recorded`, `not_recorded`, `not_recorded`. [FR-030]
- 2,001 rows, a missing `email` column, a future date and a date before the round began are rejected as specified. [FR-030, FR-031]
- `candidates` returns only eligible people and no acknowledgement details. [FR-029]

**Life cycle**

- Ask everyone again: round increments, earlier acknowledgements unchanged, everyone outstanding, emails queued, people with no remaining source dropped. [FR-033]
- Leaving an audience group removes an unconfirmed person and their grant, and keeps a confirmed person. [FR-006]
- Auto-close 30 days after the due time; close on archive, delete and unpublish of the request's document; a covered nested document that is archived or moved out stops counting and its acknowledgements remain. [FR-035]
- Withdraw with no acknowledgements deletes the request; with acknowledgements it becomes `withdrawn`, is invisible to non-owners, and its rows are intact. A confirmation racing a withdrawal never ends with a deleted request that had an acknowledgement. [FR-036]

**Report and export**

- `acknowledgements.list` returns all rows to an editor and to an admin, and only the caller's own row to a reader. [FR-039, FR-040]
- Suspended and deleted users show as `left`, drop out of `total` unless confirmed. [FR-042]
- Socket payloads for both events contain only the documented fields. [FR-041]
- Another admin cannot read or download someone else's evidence export; the exporter loses access after losing edit rights. [FR-044]
- An admin who cannot read the document gets an export without `policy/`. [FR-046]
- A row confirmed before an edit references a snapshot file with the old text, and `current/` has the new text. [FR-045]
- Values starting with `=`, `+`, `-`, `@`, tab and carriage return are prefixed; quotes and commas are escaped. [FR-047]
- The CSV has no IP or user agent column. [FR-045]

**Workspace control**

- With the preference off: create, update, ask again, nudge, confirm, record, import and both email endpoints refuse; `list` with `to_confirm` is empty; report and export still work for owners and admins. [FR-049]
- The same with the installation switch off and with a plan lacking the feature. [FR-048]
- Each audited action writes its event with the expected actor. [FR-050]
- Each rate-limited route answers `429` past its limit. [FR-051]

## Manual walkthrough

Use four accounts in one workspace: **Admin**, **Owner** (member, can edit and share a collection), **Reader** (member), **Frontline** (viewer, in group *Depot*), plus **Lead**, a manager of *Depot*.

1. **Request** — As Owner, open a published document, choose *Request acknowledgement*, add Reader and group *Depot*. *Expect*: the count changes as the audience changes and shows how many get new access. Send.
2. **Banner and list** — As Reader, *expect* a banner on the document and the request under *To confirm* in the sidebar. Press *I’ve read and understood*. *Expect* "You confirmed on …" and the sidebar entry gone.
3. **Live progress** — Keep Owner's document open during step 2. *Expect* the count to change within 5 seconds, and the Report tab to gain Reader's row.
4. **Privacy** — As Reader, *expect* no Report tab. Call `acknowledgements.list` with Reader's API key: one row, Reader's own.
5. **Email** — Sign Frontline out everywhere. Open the request email, press *Acknowledge*. *Expect* a page naming Frontline with the policy and one button, no app chrome. Reload the page a few times, then check the report: still outstanding. Press the button: report shows Confirmed, method email.
6. **Scanner check** — Fetch the link of an outstanding person with `curl` ten times. *Expect* zero acknowledgements.
7. **In person** — As Lead, choose *Record in person*, tick a Depot member. *Expect* method "In person — recorded by Lead" and an email to that person. As Admin (not a Depot manager), *expect* no *Record in person* option.
8. **Sheet** — As Lead, upload a CSV with a Depot member, Owner's email and `nobody@example.com`. *Expect* one recorded, two "not recorded" with the same wording.
9. **Edit and new round** — Edit the document. *Expect* nobody reset. Choose *Ask everyone again*. *Expect* everyone outstanding, round 1 under *Earlier rounds*.
10. **Export** — Choose *Export evidence*. *Expect* an email; download while signed in as Owner. Open `acknowledgements.csv` in a spreadsheet: a typed name entered as `=1+1` shows as text; a round 1 row names a version file containing the pre-edit text. As Admin, open Owner's download link: refused.
11. **Sharing panel** — Open the document's share dialog. *Expect* people added by the request to be labelled as such, with view access.
12. **Nested documents** — Create a nested document under the policy after the request started. *Expect* a person who got access from the request not to see it.
13. **Withdraw** — On a fresh request with no confirmations, withdraw: it disappears and granted access is gone. On one with confirmations, withdraw: banners stop, the report remains for Owner and Admin, labelled withdrawn.
14. **Switch off** — As Admin, Settings → Features, turn the feature off. *Expect* no banners or *To confirm*, email links answering "This link is no longer active", report and export still available. Turn it on: open requests return.

The `verify-outline` skill can run this walkthrough against an isolated instance and collect screenshots and database checks.

## Checking the success criteria

| Criterion | How |
|---|---|
| SC-001 | Time step 5 on a phone: under one minute, no password. |
| SC-002 | Time step 1 as a non-admin: under two minutes. |
| SC-004, SC-005, SC-006, SC-007, SC-009 | Covered by the automated tests above. |
| SC-008 | Step 3. |
| SC-010 | Seed a request with 10,000 members and run the export task; it completes in under 10 minutes. |
| SC-003, SC-011 | Measured after release with design partners. |
