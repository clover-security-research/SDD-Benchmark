# Validate policy acknowledgements

Run this guide against the implemented feature on a disposable workspace. The [interface contracts](contracts/interfaces.md) define the actor and response for each operation. The [data model](data-model.md) defines which records to compare after retries and lifecycle changes.

## Start Outline

Use a Node version allowed by `package.json` (`.nvmrc` selects 26), Yarn 4.18.0, Docker Compose, a local SMTP capture service and an Outline development login. Configure development secrets, local file storage and SMTP in your local environment. Use the local development instructions linked in the repository README for HTTPS and sign-in setup. Run from the checkout root with the default Compose ports:

```sh
yarn install --immutable
docker compose up -d postgres redis
docker compose exec postgres pg_isready -U user -d outline
DATABASE_URL=postgres://user:pass@127.0.0.1:5432/outline yarn db:migrate
NODE_ENV=test yarn db:create --env test
NODE_ENV=test yarn db:migrate --env test
yarn dev:watch
```

Run the database creation command once for a fresh test database. Wait for PostgreSQL readiness before migrating. Open the configured development URL. Keep the worker, cron and WebSocket services running during the walkthrough.

## Exercise a policy cycle

1. Create a published, private **Safety handbook** with one published child **Evacuation** and one draft child. Give a non-admin editor direct edit and sufficient sharing rights. Add a guest to two selected groups and select the guest directly. Include a viewer who lacks read access, a group manager and an ordinary reader outside the audience. Use separate browser profiles and disposable inboxes.
2. As the editor, preview the pack. Check the distinct count, missing shares, covered titles, two-week default deadline and typed-name option. Remove permission to grant one necessary descendant share and send. Verify the response identifies the obstacle, sharing is unchanged and the mail sink stays empty. Restore permission and send again. Verify one roster entry per person, ordinary view shares attributed to the editor, two covered chapters and no overlapping open request on either chapter.
3. As the guest, open **To confirm**, submit a typed name on the first chapter, reload and submit again. Compare the original receipt time and method. Check the next-chapter link, persistent 1/2 progress and outstanding listing. As the reader, watch aggregate progress live. Inspect list, detail and socket responses for other people’s identities and device data. Only the editor/admin report should expose those details. Check the same audience boundaries with an authenticated MCP client, including a confirmation acting only as its authenticated user.
4. Turn off routine notifications for the guest and nudge the outstanding audience. Inspect the captured email for title, deadline, owner message, first 600 characters in the original language, **Open policy** and **Acknowledge**. Verify inbox/chat respect their preferences. On a signed-out phone, open the acknowledgement link twice and confirm the roster is unchanged. Check intended person and chapter, read the text, then time deliberate confirmation including the typed name. Target under one minute after reading. The dated receipt and text should reappear on a valid repeat, the completed pack should disappear from **To confirm**, and the reader should see the increment without refreshing.
5. For another recipient, display the policy and edit it before submitting. Require display of the updated text before acceptance. Race app and email submissions of that version in separate transactions. Reload the report and verify exactly one receipt, with the winning method, version, timestamp and device details. Edit again and verify both earlier recipients can still be matched to their respective texts.
6. Remove a group selection, then remove the guest from the second selected group. Direct selection keeps the guest eligible. Remove the last source and verify their old link gives no policy text and their evidence remains. Add a new group member and check access and initial mail. Suspend another member and verify **Left the workspace** and a reduced eligible denominator. Start a fresh round, confirm zero current completions, a newly resolved pack and fresh invitations. Earlier rounds remain collapsed in the report. The previous email cannot disclose text or confirm the current round.
7. Use a group manager who lacks document edit rights. Import a CSV containing one current attendee, a repeated email, an invalid date, an unknown address and a person in another shift. Select only the chapter that was briefed. Compare the picker and import scope, row-level outcomes and report after import and re-import. The accepted receipt identifies the manager, their device, the briefing date and the selected chapter. The manager sees no other shift’s records or general report. Repeat against Everyone with a different managed group.
8. As the editor, export the mixed-version round. Open the emailed download while signed in as the requester and save it as `evidence.zip`. Check another user cannot download it. Inspect offline:

   ```sh
   unzip -t evidence.zip
   unzip -l evidence.zip
   unzip -p evidence.zip acknowledgements.csv | head
   ```

   Open `policy.pdf` offline. Check its title, text and last-updated date against export-time content. Match every sampled chapter receipt to an included version, retained identity, method and recording time. Re-export as admin after a recipient leaves and a document is deleted. Verify retained names and policy texts. Withdraw a separate active request. Its work and normal history entry disappear immediately while its labelled restricted evidence remains accessible to authorized actors.

## Run focused regressions

After implementation, run the feature’s collocated tests by their paths. The command below discovers those named for acknowledgements and fails if none match. Include directly affected sharing, group and document tests when assessing a change.

```bash
mapfile -t feature_tests < <(rg --files app server shared plugins | rg -i 'acknowledg.*\.test\.tsx?$')
test "${#feature_tests[@]}" -gt 0 || exit 1
yarn test "${feature_tests[@]}"
yarn tsc --incremental false
yarn lint
```

Use the server test clock for calendar cases and independent transactions for races. The server harness stubs task scheduling. Exercise the delivery task explicitly before inspecting captured mail, and repeat one send with a real worker during the walkthrough.

| Fixture or operation | Passing observation |
| --- | --- |
| Send to 10,000 distinct people, then to 10,001 in a separate request | First send assigns everyone once. Second creates no request, shares or invitations. Membership growth over capacity flags the blocked addition. Free a slot and reconcile to admit it. |
| Import exactly 2,000 CSV data rows, then 2,001 | First import accounts for each row. Oversize input records zero rows, including its valid prefix. |
| Advance a workspace clock across due −3 days, due date, due +7 and +14 days, including a DST boundary | One reminder per outstanding person per request per local day even when cron, retries and nudge coincide. Overdue starts the next day. UTC fallback behaves identically on UTC boundaries. |
| Pause delivery, confirm or close, then drain the job | No newly obsolete mail is sent. Close racing with confirmation preserves only receipts accepted before closure. Auto-close after 30 days, archive and deletion stop outstanding work. |
| Disable while work is queued, advance time, then enable | Only admins can toggle the preference. Banners and outstanding lists hide, sends and confirmations fail, and evidence remains accessible to authorized actors. Resume honors original closure and sends only currently due reminders. |
| Self-hosted edition and cloud plan/cohort fixtures on either side of release dates | All self-hosted editions qualify. Internal, design-partner (18 February 2027) and GA (6 April 2027) cloud stages require Business or Enterprise entitlement. Default workspace preference is on. |
| Advance retention clock to just before seven years from the newest receipt | Retained roster and evidence survive departure, deletion, withdrawal and cleanup. Receipt mutation/deletion attempts fail and a new export still resolves every retained text. |

## Release evidence

Reconcile admin audit events for the walkthrough with actual sends, edits, distinct receipts and methods, witnessed attendance, re-asks, closure, withdrawal and export. Verify telemetry against known fixture counts for starts per active workspace, time to 90% confirmed, method share, reminder emails per confirmation and exports per closed request. Check that retries leave those counts stable.

Record the mobile timing and offline sample results. During rollout measure email share in frontline workspaces (target ≥40%), record annual cycles completed by at least three of four design partners and obtain Tallis’s auditor’s acceptance without rework. At the 1.15 GA decision, verify zero open P1 bugs. These field outcomes require pilot and release evidence.

### Local worker and mobile verification

On 23 December 2026 the built server processed a policy request through Bull, Redis, PostgreSQL 16 and a local Mailpit SMTP server. In mobile Chromium with Pixel 7 touch and viewport emulation, the recipient opened the emailed invitation twice without cookies, entered a typed name and tapped the acknowledgement button. The dated receipt appeared 720 ms after automated form entry began, and a repeat on the final worker build took 307 ms. Reopening the link showed the retained receipt and the browser still had no cookies. Human reading time and physical-device pilot timing require observation during rollout.

### Editor-led export verification, 23 December 2026

The local integration test used a non-admin member with a direct document edit grant and collection read access. The editor created a request, confirmed the policy and submitted its round for export. The test ran the export worker against local private storage and rendered its scheduled completion email with a captured mail transport. The editor followed the application download URL from that email and received a ZIP containing the roster, a PDF and a receipt pointing to the included version HTML. The same URL returned 401 without a session and 403 for another administrator of the same workspace. Removing the editor’s direct grant also returned 403 on the original link. Run `yarn test server/routes/api/acknowledgements/acknowledgementEditorExport.test.ts` to repeat this check.

The companion React DOM test displayed the report for a caller with export authority, focused and activated its named export button, and verified the request and round sent to the RPC client. It also checked that the status, method and group filters have accessible labels, earlier rounds start collapsed, and revoking export authority removes the action. Run `yarn test app/scenes/Document/components/AcknowledgementReport.test.tsx` to repeat the component check.

The workspace calendar regression set `Pacific/Auckland` as an administrator, issued a round, changed the preference to `America/New_York` and renewed the request. The first round kept its original zone and the new round used the changed preference. The same test rejected an invalid zone and a non-admin preference update. Run `yarn test server/routes/api/acknowledgements/acknowledgements.test.ts` for this RPC scenario and `yarn test shared/utils/acknowledgementDates.test.ts` for local-day, DST and deadline boundaries.

This records a local workflow result. Pilot use, Tallis’s auditor acceptance and GA defect counts require separate field observations.

### Release evidence status on 23 December 2026

| Criterion | Observed result | Outstanding field evidence |
|---|---|---|
| SC-001 | A real worker delivered mail through SMTP. The signed-out mobile Chromium walkthrough completed a typed-name confirmation in 307 ms on its final automated run. | Physical-device recipient timing and the email share among the predesignated frontline workspaces during rollout. |
| SC-002 | A local mixed-version archive passed the offline checks below. | Annual-cycle completion by three of four design partners and acceptance by Tallis’s auditor. |
| SC-003 | The offline ZIP matched both recipients’ receipts to their respective HTML revisions. It contained the referenced private asset after deletion from live storage. Regeneration one day before the seventh anniversary preserved the receipts and asset after recipient departure, permanent document removal and expiry of the original artifact. | Auditor sampling during the pilot. |
| SC-004 | A direct-grant non-admin editor completed the cycle through authenticated download. PostgreSQL fixtures covered 10,000 recipients, a 2,000-row sheet and atomic rejection above both limits. | Design-partner use during the annual cycle. |
| SC-005 | The production build and TypeScript check passed. The combined focused run passed 168 tests across 22 test files. Repository lint completed with warnings. | Release 1.15 GA defect count and release decision. |

A separate PDF check extracted selectable Latin, Greek and Cyrillic text from a four-page policy containing a dated title, list, table, code and image caption. Concurrency tests covered overlapping sends, simultaneous confirmations, source removal and re-addition, group-manager revocation, close versus delivery and disposal. Metrics tests reconciled the initial 90% completion crossing, method shares, reminder handoffs and exports against known committed facts.
