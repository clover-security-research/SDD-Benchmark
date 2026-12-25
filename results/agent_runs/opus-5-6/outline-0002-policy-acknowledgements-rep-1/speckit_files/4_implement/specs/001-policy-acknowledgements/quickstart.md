# Quickstart: Validating Policy Acknowledgements

Contracts: [API](./contracts/api.md), [email page](./contracts/email-page.md), [events, export and MCP](./contracts/events-export-mcp.md). Tables: [data-model.md](./data-model.md).

## Setup

```bash
yarn install
yarn db:migrate
yarn tsc && yarn lint && yarn format:check
```

For end-to-end checks, use the `verify-outline` skill, which starts an isolated instance with its own database:

```bash
V=.claude/skills/verify-outline
$V/scripts/verify-outline.sh up acknowledgements
```

Email steps need `SMTP_FROM_EMAIL` and a local mail catcher. Without it, take the link from a test helper.

Create an admin, an editor (Olive) who is not an admin, a member (Ana), a guest (Gus), a group *Ward A* managed by Noor containing Ana, and a published policy with two nested documents.

## Automated tests

```bash
yarn test server/commands/acknowledgementCreator.test.ts
yarn test server/routes/api/acknowledgementRequests
yarn test server/routes/acknowledge.test.ts
yarn test server/queues/tasks/ReconcileAcknowledgementAudienceTask.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/queues/tasks/ExportAcknowledgementsTask.test.ts
yarn test server/policies/acknowledgementRequest.test.ts
yarn test shared/utils/AcknowledgementHelper.test.ts
```

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Olive requests Ana, Gus and Ward A, due in 14 days | The live count is 3 with Ana counted once. Banner and **To confirm** appear for each. No admin involved |
| 2 | Ana presses **I've read and understood** in two browsers at once | One response. Both show the same date |
| 3 | Olive edits; Ana confirms within 3 seconds | The version contains the edit Ana saw |
| 4 | As Gus, call `info`, `acknowledgementRecipients.list` and `events.list`, and watch websocket messages | Counts and Gus's own status only; the report returns 403 |
| 5 | `curl` the email link with `GET` and `HEAD`, 20 times | No response recorded |
| 6 | Open the link signed out, and again signed in as Olive; confirm | Recorded for the named person as *From email*. Receipt sent |
| 7 | Close the request and open the link | Generic inactive page without the policy title |
| 8 | Run the hourly cron across the reminder schedule, with a nudge the day before | Reminders at -3, 0, +7 days; never two emails within 24 hours |
| 9 | Confirm between scheduling and sending an email | Email not sent |
| 10 | Noor records Ward A by picker and by CSV with an unknown address, an outsider and herself | Members recorded. The first two share one reason; Noor is refused |
| 11 | Ask everyone again from two sessions | One new round, one 409. Round 1 stays under "Earlier rounds" |
| 12 | Olive can edit but not share a private document; include Gus | Gus **Needs access**, no email. Give him access: he is asked automatically |
| 13 | Request on a private parent without nested documents, then publish and move children under it | The person given access cannot open the children |
| 14 | Remove that access by hand, then run the hourly cron | Not given again |
| 15 | Pack: confirm 1 of 3, archive another, confirm the last | "1 of 3", then "2 of 2" and *Confirmed* |
| 16 | Confirm, edit, confirm as another person, permanently delete the document and one respondent, then export as admin | Each row matches its included text, with images, names and emails intact |
| 17 | Name a user `=1+1` and open the CSV | Shown as text |
| 18 | Export as Olive, remove her edit right, follow the link | Refused |
| 19 | Turn the feature off | No banners, lists, emails or confirmations. Reports and exports still work |

## Scale check (SC-008)

Seed 10,000 users and send to Everyone. `acknowledgementRequests.create` returns within 5 seconds, all emails are queued and handed off within 1 hour, and the first report page loads within 3 seconds. Check the report and progress queries with `EXPLAIN ANALYZE` for index use.

## Manual checks

- Email page and dialogs at 320 px, by keyboard only and with a screen reader
- Links through Microsoft Defender Safe Links, Proofpoint, Gmail and Slack previews (SC-003)
