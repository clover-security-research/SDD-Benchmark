# Quickstart: Validating Access Requests

How to check the feature end to end on a live instance. Routes and message contents are in [contracts](./contracts/), limits in the [data model](./data-model.md#limits).

## Setup

- A development instance of this branch with PHP 8.3 or later. Use PHP-FPM or FrankenPHP to check SC-005.
- `occ` commands below run as the web server user.
- A mail catcher such as Mailpit as the SMTP server.
- Two private browser windows: one signed in, one without a session.

```bash
npm ci && npm run build
php occ upgrade
php occ app:enable files_sharing sharebymail federatedfilesharing admin_audit files_versions

export OC_PASS='Quickstart-1-Test'
for u in lukas mia jonas nadia; do php occ user:add --password-from-env "$u"; php occ user:setting "$u" settings email "$u@example.test"; done
php occ group:add course && php occ group:adduser course mia && php occ group:adduser course lukas
```

As Lukas, create a folder `Course` with `Syllabus.pdf`. Copy the file's internal link (`/f/{id}`). If no worker is running, use `php occ background-job:worker` or run `php cron.php` after each submission.

## Automated checks

```bash
./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
./autotest.sh sqlite apps/files/tests/Controller/ViewControllerTest.php
./autotest.sh sqlite tests/lib/Http/Client
npx vitest run apps/files_sharing
npx playwright test tests/playwright/e2e/files_sharing/access-requests
composer cs:check && composer psalm && composer openapi && build/autoloaderchecker.sh
npm run lint && npm run stylelint
```

Run the Behat features `sharing_features/access-requests.feature` and `federation_features/access-requests.feature` as described in `build/integration/run.sh`.

## Scenarios

### 1. Ask and approve (Story 1)

1. As Mia, open the link. **Expect** a request card without any item details.
2. Ask for Edit with a message, then reopen the link. **Expect** "pending" and a withdraw button.
3. As Lukas, approve from the notification. **Expect** a normal Edit share in his Sharing tab. Mia is notified and can edit the file.
4. As Mia, open `/f/999999999` and ask. **Expect** the same wording, and "pending" on reopening.

### 2. Limited deciders (Story 1)

1. Share the file with Nadia as View + share. As Jonas, ask for Edit.
2. As Nadia, open the Requests section. **Expect** only View and Decline. Sending `level=edit` to the API gives `403`.
3. Remove Nadia's share permission, then use her email link. **Expect** a refusal, and the request still pending for Lukas.

### 3. Decide by email (Story 2)

1. Send a request and open Lukas's email in the window without a session.
2. Open every link with `curl -L` and in a browser. **Expect** no decision.
3. Tap **Approve**, then confirm. **Expect** approval attributed to Lukas, marked as an email decision in the audit log.
4. Tap a button in another decider's email. **Expect** "Already answered by Lukas".
5. Search `nextcloud.log`, the audit log and the web server log for the secret. **Expect** no match.

### 4. Without an account (Story 3)

1. In the window without a session, open the link. **Expect** the login page with "Don't have an account here? Request access".
2. Submit a name and address. **Expect** "Request sent" and a neutral confirmation email with neither name nor message.
3. Approve as Lukas. **Expect** an access email to that address only, and no access link on the status page.
4. Repeat with enforced link passwords. **Expect** approval to work and the password to follow the mail sharing settings.
5. Switch off requests from people without an account. **Expect** `403` from the form at once. The login page link also disappears once federated requests are off.

### 5. More access (Story 4)

1. Share a file with Jonas as View and approve his Edit request. **Expect** one share, now Edit.
2. Share a folder with the `course` group as View. Approve Mia's Edit request for a file in it. **Expect** a personal share for Mia and an unchanged group share.

### 6. Rules (Story 5)

1. On `Course`, add a rule for the group `course`. As Mia, ask for View on a file in it. **Expect** immediate access and "approved automatically (rule by Lukas)".
2. Ask for Edit. **Expect** pending.
3. Add a rule for `example.org`. Submit `a@example.org`, `a@sub.example.org` and `a@example.org.test`. **Expect** the same page each time, and an access email within a minute for the first only.
4. Remove Lukas from the group and repeat step 1 with a new member. **Expect** pending.

### 7. Another Nextcloud (Story 6)

1. With a second server on a private address, submit a Cloud ID from it. **Expect** a normal confirmation, a placeholder picture for deciders, and no connection in the second server's log.
2. Add its host and address range under **Trusted internal servers** and submit another Cloud ID from it. **Expect** the name and picture, and a delivered share after approval.
3. Check that `allow_local_remote_servers` is still off and that a manual federated share to that server is still refused.
4. List a range that includes the server's own address. **Expect** lookups to itself to stay blocked.

### 8. Status page and administration (Stories 7 and 8)

1. Open a status link without a session. **Expect** state, level, and own name and message, but no item or decider.
2. Withdraw. **Expect** the deciders' notifications to disappear.
3. Switch the feature off with a request pending. **Expect** `/f/{id}` to behave as before the feature, and email links and notification actions to be refused.
4. Set the expiry to 1 day, submit, move the clock forward and run the hourly job. **Expect** "expired" and a message to the requester.

### 9. Shown details (FR-004 to FR-006)

1. As Lukas, choose **Signed-in users** on `Course`. **Expect** Mia to see details with the path starting at `Course`, and visitors without an account to see none.
2. Go back to **Nobody**, then reload the old thumbnail URL as Mia. **Expect** `404`.

## Security checks (SC-006 to SC-008)

| Check | Pass condition |
|---|---|
| Use every requester-side link, ID and reference on the decision routes | No decision |
| Two deciders approve at the same moment, 100 times | One decision and at most one share each time |
| Compare status, body, headers and timing for existing and missing IDs, 10,000 tries with rate limits off | No usable difference |
| Open every link in 1,000 decider emails, with JavaScript on | No decision |
| Submit names and messages with HTML, line breaks and right-to-left characters | Plain text in the UI, emails, notifications and Activity |
| Redirect a lookup to `127.0.0.1`, `169.254.169.254`, `[::ffff:127.0.0.1]` and a host name that changes address | Refused; the request still arrives |

Finally, go through the card, form, status and decision pages with a keyboard, a screen reader and a phone-sized window (FR-065).
