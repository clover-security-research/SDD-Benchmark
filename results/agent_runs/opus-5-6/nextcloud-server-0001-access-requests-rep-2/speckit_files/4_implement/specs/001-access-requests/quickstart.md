# Quickstart: Validating Access Requests

Proves the feature end to end. Endpoints: [contracts/ocs-api.md](./contracts/ocs-api.md). Texts and records: [contracts/pages-and-messages.md](./contracts/pages-and-messages.md).

## Prerequisites

- A development instance of this checkout running on **PHP-FPM**, plus one on mod_php for scenario 11.
- A mail catcher such as Mailpit, configured as the SMTP server.
- `notifications` and `activity` apps installed; `admin_audit` and `sharebymail` enabled.
- A second Nextcloud for scenario 6.
- Accounts: `lukas` (owner), `anna` and `jonas` (group `project`), `mia` (no group). All except `mia` have an email address.
- `lukas` owns `Project/` with `plan.pdf` and `costs.xlsx`. `Project/` is shared with `anna` as Edit & share, `costs.xlsx` with `jonas` as View.

```bash
npm ci && npm run build
php occ upgrade
php occ app:enable admin_audit sharebymail
php occ background-job:worker   # separate terminal
```

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
npm run test && npm run lint && npm run stylelint
npm run playwright:install
npx playwright test tests/playwright/e2e/files_sharing
composer run cs:check && composer run psalm && composer run psalm:security && composer run openapi
build/autoloaderchecker.sh
```

## Scenarios

### 1. Core loop (story 1)

1. As `mia`, open `/f/<id of plan.pdf>`. **Expect** the request card with no item details.
2. Request Edit with a message. **Expect** "Request sent. We'll let you know."
3. As `anna`, approve as View from the notification. **Expect** `mia` can open the file, `lukas` sees an ordinary View share, and his notification is gone.
4. Repeat step 1 with a missing ID, a trashed file and a file on external storage. **Expect** the same card and response, and no notification to anyone.
5. As `lukas`, open a link to his own trashed file. **Expect** the trash view, as before.

### 2. Decide by email (story 2)

1. Create a request. Fetch every link in every email with `curl -L`. **Expect** the request is still pending.
2. Open a decider link in a private window and confirm. **Expect** one tap applies it, attributed to that decider.
3. Open the other decider's link. **Expect** "Already answered by" and no change.
4. Send a new request, remove `anna`'s Share permission, then confirm with her link. **Expect** refusal.
5. Post the status token to the decision endpoint. **Expect** `404`.

### 3. Limits on granting

1. Give `anna` View + Share only. Request Edit as `mia`. **Expect** `anna` is offered View only, and posting `level=edit` returns `403`.
2. Add a download ban to `anna`'s share and approve View. **Expect** the new share also bans downloads.
3. With the ban, approve a federated request. **Expect** refusal with an explanation.

### 4. Without an account (story 3)

1. Signed out, open `/f/<id>`. **Expect** the link on the login page. Open `/login` directly. **Expect** no link.
2. Submit with an email address. **Expect** a confirmation without name, message or item.
3. Approve. **Expect** the share link only in the mailbox.
4. Enforce link passwords and repeat. **Expect** success, with a password sent.

### 5. More access (story 4)

1. As `jonas`, request Edit on `costs.xlsx` and approve. **Expect** his one share is raised.
2. Share `Project/` with group `project` as View, request Edit on one file as a member, approve. **Expect** a new individual share, and the group share unchanged.

### 6. Another Nextcloud (story 5)

1. Request with a Cloud ID from the second server and approve. **Expect** name and picture shown as unverified, and a federated share offered there.
2. Turn `allow_local_remote_servers` off and use Cloud IDs that lead to `127.0.0.1`, `169.254.169.254`, a name resolving to `10.40.0.5`, and a public host redirecting there. **Expect** the normal response and no connection in the target's log.
3. List `.kestrel-site.internal` and `10.40.0.0/16`. **Expect** the lookup now works. **Expect** approval to fail with a reason and the request to stay pending (known limit, research F1).

### 7. Rules (story 6)

1. Add a rule for group `project` and one for `valmont-legal.com`.
2. **Expect** View requests from members and from that domain are approved at once.
3. **Expect** no match for Edit, for `sub.valmont-legal.com`, for `valmont-legal.com.evil.org`, after the rule's creator leaves the group, or after they lose Share permission.

### 8. Status and withdrawal (story 7)

1. Open the status link signed out and withdraw. **Expect** deciders' notifications disappear.
2. Set expiry to 1 day, move `expires_at` into the past, run the job. **Expect** expired, and the requester is told.
3. Submit the same federated request twice. **Expect** two working status links; withdrawing the second leaves the first pending.

### 9. Administration (story 8)

1. Turn each setting off. **Expect** the page, the endpoint and pending decisions all stop at once.
2. With the main switch off, open `/f/<id>` as `mia`. **Expect** the old behaviour.
3. `grep` the audit log for every token used so far. **Expect** no match, and one entry per event with the right person.

### 10. Races

Run two approvals, and an approval with a withdrawal, in parallel 100 times. **Expect** one outcome and at most one share each time.

### 11. Nothing leaks

Submit 200 requests each for existing, missing, trashed and external-storage IDs, on FPM and on mod_php. Raise the rate limit for this test only. **Expect** identical responses and no separable timing.

## Administrator notes

Input for the administration manual, which lives in another repository.

- **Links in web server logs**: decision and status links carry a token in their address. Nextcloud keeps it out of its own logs, but the access log of the web server records it, as it does for public share links. Restrict who can read these logs, and shorten how long they are kept if needed. A token in a decision link works until the request is closed (R11).
- **Fast processing**: with PHP-FPM, requests are processed right after the response. With other setups, such as Apache with mod_php, they wait for background jobs. Run cron every five minutes, and keep `occ background-job:worker` running if automatic approval has to take effect within seconds. The settings page says which case applies (F3).
- **Internal servers**: names and pictures of people on other servers are only looked up at public addresses over `https`. Servers in the internal network must be listed under **Internal servers to look up names and pictures on**: a name, a `.suffix`, an address or a range. Loopback, link-local and other special addresses need a listed range, a listed name is not enough. The list does not affect sharing: a federated share to an internal server still needs `allow_local_remote_servers`, otherwise approving fails with a reason and the request stays pending (F1).
- **Sharing sidebar**: with the unified sharing sidebar switched on, requests, rules and the button for more access are shown, but the shares that approving creates are not in its list, like all ordinary shares (F2).
- **Email**: people without an account can only be reached if the server can send email, and deciders without an email address are notified in Nextcloud only.
- **Switches**: every setting takes effect at once, also for links that were already sent.

## Before submitting

The contributor repeats scenarios 1, 2 and 4 personally on a live instance, including one real phone for scenario 2, as the repository rules require.
