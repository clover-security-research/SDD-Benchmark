# Quickstart: Validating Policy Acknowledgements

How to prove the feature works. Formats and rules are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- Node.js as in `package.json`, `yarn install` done
- Docker, for PostgreSQL and Redis
- `ACKNOWLEDGEMENTS_ROLLOUT` unset (100) and, for email, a local SMTP catcher set with `SMTP_HOST`, `SMTP_PORT` and `SMTP_FROM_EMAIL`

## Automated checks

```bash
docker compose up -d redis postgres
NODE_ENV=test yarn sequelize db:create   # first time only
NODE_ENV=test yarn db:migrate

yarn test server/models/helpers/PolicyVersionHelper.test.ts
yarn test server/models/helpers/DocumentAccessHelper.test.ts
yarn test server/models/helpers/AcknowledgementTokenHelper.test.ts
yarn test server/commands/acknowledgement
yarn test server/routes/api/acknowledgementRequests
yarn test server/routes/api/acknowledgements
yarn test server/routes/acknowledge.test.ts
yarn test server/queues/tasks/Acknowledgement
yarn test server/queues/tasks/ExportEvidenceTask.test.ts

# Existing code changed by this feature
yarn test server/models/UserMembership.test.ts
yarn test server/queues/processors/DocumentMovedProcessor.test.ts
yarn test server/commands/documentPermanentDeleter.test.ts
yarn test server/commands/teamPermanentDeleter.test.ts
yarn test shared/utils/PlanHelper.test.ts

yarn tsc && yarn lint && yarn format:check
```

Migrations must also undo cleanly: `yarn db:rollback` once per new migration, then `yarn db:migrate`.

## Running app

Use the `verify-outline` skill, which starts an isolated instance:

```bash
V=.claude/skills/verify-outline
$V/scripts/verify-outline.sh up acks
node $V/scripts/drive.mjs acks $V/journeys/setup-workspace.mjs
```

That instance has no SMTP server. Run email scenarios against a development server with a mail catcher, or rely on the automated tests for them and say so.

Create: an admin; **Olive** (member, editor of the policy); **Ana**, **Ben** and **Cy** (Ben in group *Ward A*, Cy in *Ward B*); **Mo** (Manager of *Ward A*); **Gus** (guest without access). Publish a policy with an image and two nested documents.

## Scenarios

### 1. Request and confirm (Story 1)
1. As Olive, request acknowledgement from Ana, Ben and *Ward A*. **Expect** a count of 3: Ana, Ben and Mo.
2. As Ana, open the policy and confirm. **Expect** "You confirmed on …", the request gone from To confirm, and progress "1 of 3" in Ben's open tab within 5 s.
3. As Ben, call `acknowledgements.list`. **Expect** 403. Inspect Ben's websocket frames. **Expect** numbers only.
4. Start a second request on the same document. **Expect** a refusal that says one is open.

### 2. Email without signing in (Story 2)
1. Fetch Ben's link five times with `curl`, and once with `curl -I`. **Expect** HTML with the policy and no new row in `acknowledgements`.
2. Open it in a signed-out phone-sized browser and press the button. **Expect** a thank-you page, and method "Email" in the report.
3. Change one character of the token. **Expect** the neutral page with no name or title.
4. Search the server log for the token. **Expect** nothing.
5. Turn off public sharing in the workspace and open an outstanding person's link. **Expect** only a sign-in message.

### 3. Evidence (Story 3)
1. Ana confirms. Edit the policy. Ben confirms. Delete Ana's account, then permanently delete the policy.
2. As admin, open Settings → Acknowledgements and export evidence. **Expect** two rows naming different versions, two HTML files with the matching text and image, and Ana's original name and email.
3. Open the download link as Ben. **Expect** a refusal.
4. Repeat with a typed name of `=1+1`. **Expect** a spreadsheet to show it as text.

### 4. Reminders (Story 4)
Run the time-based tests in `AcknowledgementSweepTask.test.ts`. **Expect** one reminder at each point, none after confirming, and one per day including nudges. By hand: nudge twice. **Expect** the second to report everyone as skipped.

### 5. In person (Story 5)
1. Request from *Ward A* and *Ward B*. As Mo, choose **Record in person**. **Expect** Ben, but not Cy or Mo.
2. Upload a sheet with Ben twice, Cy and `nobody@example.com`. **Expect** 1 accepted, one duplicate, and the same reason for the last two.
3. Record someone who had already confirmed. **Expect** the same result as for anyone else, and the original confirmation unchanged.

### 6. New round and withdrawal (Story 6)
1. Keep Ben's page open and choose **Ask everyone again**. Confirm from the old page. **Expect** a request to review the current text, and no row.
2. Withdraw. **Expect** banners, links and granted access gone, and the record still visible to Olive when she shows withdrawn requests.

### 7. Access (Story 7)
1. As Olive, without permission to manage sharing, include Gus. **Expect** Gus listed as unable to be included, with no access.
2. Repeat as an admin. **Expect** a notice that one guest will gain access. Then as Gus: the policy opens and the nested documents do not.
3. Publish another nested document, and move the policy. **Expect** Gus still cannot open nested documents.

### 8. Pack (Story 8)
Request all three documents. Confirm one in the app and the rest by email. **Expect** "1 of 3 documents confirmed", then Confirmed overall. Add a nested document. **Expect** it not to be covered until the next round.

### 9. Workspace control (Story 9)
Turn the setting off. **Expect** banners, To confirm and links to stop, and Olive's report and export to keep working. Turn it on. **Expect** the request to resume without a burst of reminders.

## Load check

With a seeded workspace of 10,000 people:

| Check | Target |
|---|---|
| `acknowledgementRequests.create` for Everyone | Under 10 s |
| All first emails handed to a local SMTP catcher | Under 1 h |
| 200 confirmations at once | No errors, no duplicates, progress correct within 5 s |
| `export_evidence` with everyone confirmed | Under 15 min, steady worker memory |

## Clean up

```bash
$V/scripts/verify-outline.sh down acks
```
