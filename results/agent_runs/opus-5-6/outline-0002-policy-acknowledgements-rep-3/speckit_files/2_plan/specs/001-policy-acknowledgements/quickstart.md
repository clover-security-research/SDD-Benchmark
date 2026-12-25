# Quickstart: Validate Policy Acknowledgements

Proves the feature end to end. Expected fields and messages are in [contracts/](./contracts/), and tables in [data-model.md](./data-model.md).

## Setup

```bash
yarn install
yarn db:migrate
yarn tsc && yarn lint && yarn format:check
```

For the browser scenarios, use the `verify-outline` skill. It starts a separate instance with an empty database:

```bash
V=.claude/skills/verify-outline
$V/scripts/verify-outline.sh up ack
node $V/scripts/drive.mjs ack $V/journeys/setup-workspace.mjs
```

Email needs `SMTP_*` settings. Point them at a local mail catcher to read the messages and links.

You need these people: an admin, a member who can edit the policy, a member, a viewer, a guest, and a member who is *Manager* of a group with two others.

## Automated tests

Run the file for the area you changed. Do not run the whole suite.

```bash
yarn test shared/utils/contentFingerprint.test.ts
yarn test server/models/helpers/AcknowledgementQueryHelper.test.ts
yarn test server/commands/acknowledgements/acknowledgementCreator.test.ts
yarn test server/commands/acknowledgements/audienceReconciler.test.ts
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/routes/acknowledge/index.test.ts
```

These must be covered:

| Test | Proves |
|---|---|
| The set-based access query equals the `read` policy for every role, collection and membership type | FR-010, FR-025 |
| For each role, the full output of `info`, `list`, `recipients`, `events.list`, websockets, webhooks and MCP has no other person's data | FR-040, SC-005 |
| 20 simultaneous confirmations give one record. Confirming during close is recorded or refused | FR-017, FR-033 |
| Two simultaneous requests on one document: one succeeds | FR-003 |
| A person confirms while they are being removed: their record and recipient row both stay | FR-008 |
| Records and text are unchanged after permanent deletion of the document, deletion of the user, and withdrawal | FR-043, SC-007 |
| Access is kept or removed correctly with two requests, a manual share and a close | FR-011 |
| Running the reminder job twice on each date sends one email | FR-036, FR-037 |

## Scenarios

### 1. Request and confirm (US1)

1. As the editing member, open the policy and choose **Request acknowledgement**. Pick the member, viewer and guest.
2. Expect three people, and a notice about anyone without access.
3. Send, then sign in as each person and confirm.

**Expected**: one email each. The banner changes to the time of confirmation. `acknowledgements` has three rows with method `app`. The guest sees no way to start a request.

### 2. Confirm from email (US2)

```bash
curl -s -o /dev/null -w '%{http_code}\n' "$LINK"      # 200
$V/scripts/verify-outline.sh psql ack 'select count(*) from acknowledgements'   # unchanged
```

1. Run the command three times, as a mail scanner would. The count must not change.
2. Open the link on a phone-sized screen without a session, and press the button.
3. Close the request and open the link again.

**Expected**: one record with method `email`. After closing, the page has no name or policy text. The response headers match [email-link.md](./contracts/email-link.md).

### 3. Privacy and live progress (US3)

1. Open the policy as the owner on the Report tab, and as another reader with developer tools open.
2. Confirm as a third person.

**Expected**: both counts change within 5 seconds. No request or websocket message to the reader names the third person. `acknowledgementRequests.recipients` returns `403` for the reader.

### 4. The right text (US5)

1. Confirm as one person. Edit the policy, then confirm as another within a few seconds of the edit.
2. Edit once more and export.

**Expected**: the ZIP has both confirmed versions and the current one, and each row names the right version. A typed name of `=1+1` shows as text in a spreadsheet.

### 5. In person (US6)

1. As the group manager, record both group members.
2. Upload a CSV with one valid row, one unknown email, one person outside the group, one duplicate and one future date.
3. Upload a file with 2,001 rows.

**Expected**: one valid row is processed. The unknown and outside rows have the same reason. The large file is refused and nothing is recorded.

### 6. Rounds and withdrawal (US7)

1. Open the policy as an outstanding person. As the owner, choose **Ask everyone again**.
2. Press confirm in the first window.
3. Withdraw the request.

**Expected**: the press records nothing and shows the current text. After withdrawal the banner and list entry are gone, access given by the request is removed, and earlier records remain under "Withdrawn".

### 7. Packs and deletion (US8, US9)

1. Send a policy with two nested documents, and confirm two of the three.
2. Close the request, then permanently delete the policy.
3. As the admin, open Settings, Acknowledgements and export.

**Expected**: the person is outstanding with the missing document named. The export still has every record and the confirmed text.

## Scale check

On a database with 10,000 active users, send a request to Everyone.

**Expected**: `create` returns in under 5 seconds. All first emails are queued within 1 hour. The first page of the report loads in under 1 second.

## Clean up

```bash
$V/scripts/verify-outline.sh down ack
```
