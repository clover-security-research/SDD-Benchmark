# Quickstart: validating Service Desk

How to prove the feature works end to end once implemented. Interfaces are defined in [contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- A development build: `make build` (see `docs/development.md`).
- A local SMTP/IMAP catcher that supports sub-addressing for manual checks (the integration tests need none: they drive the mail handler directly and read the test mailer's captured messages).
- `custom/conf/app.ini` additions for manual checks:

```ini
[service_desk]
ENABLED = true
TRUSTED_AUTHSERV_ID = mx.test.local

[email.incoming]
ENABLED = true
REPLY_TO_ADDRESS = incoming+%{token}@test.local
; HOST, PORT, USERNAME, PASSWORD of the catcher's IMAP mailbox

[mailer]
ENABLED = true
; SMTP of the catcher
```

Fixtures used below: organization `acme` with public repository `support` (the desk) and private repository `app`; team `agents` with **write on Service Desk only** and `support` as its sole repository; user `agent` in that team; user `dev` with write on `app`; user `stranger` with no relation to `acme`; user `quay` with verified address `it@quay.test`.

## Automated checks

```bash
make fmt && make lint-go && make lint-templates && make lint-js && make lint-css
make generate-swagger && make swagger-validate
go test ./models/desk/... ./services/desk/... ./modules/egress/... ./modules/setting/...
go test -run '^TestPermissionForIssue$' ./models/perm/access/
make test-integration#TestDesk
GITEA_TEST_E2E_FLAGS='tests/e2e/desk.test.ts' make test-e2e
```

The migration test for the new migration runs with the existing migration tests (`docs/testing.md`).

Expected: all pass; `git diff` shows the regenerated swagger spec only for the new routes and fields.

## Scenario 1 — email in, reply out, reply back (US1, US9-1/2)

1. With `[service_desk] ENABLED = false`, open `acme/support` settings as an admin: no Service Desk page, no Desk tab, `/-/desk/portal` answers 404.
2. Enable the feature, restart, open **Settings → Service Desk** on `acme/support`, enable the desk. **Expect** the address `incoming+desk=acme=support@test.local`.
3. Send a mail from `ann@customer.test` to that address, Cc `bob@customer.test`, subject "Printer on fire", with one attachment.
   **Expect** a request in the Desk tab titled "Printer on fire" with reporter Ann and CC Bob; both received an acknowledgement naming the request number, with `Reply-To: incoming+req=…@test.local` and a link to the portal entry page; the request content contains no email address.
4. As `agent`, choose **Reply to customer** and post. **Expect** Ann and Bob each get the reply with the original message quoted and no agent email address.
5. Reply to that mail from Ann's client. **Expect** a new public comment on the same request, no new request.
6. Send a fresh mail from Ann to the *desk* address with `In-Reply-To` set to the acknowledgement's `Message-ID`. **Expect** it lands on the same request.
7. Send a mail with `Auto-Submitted: auto-replied`. **Expect** nothing is created.
8. Close the request as `agent`, then reply as Ann. **Expect** a "closed" mail, then the request reopens.

## Scenario 2 — nothing leaks (US2, SC-003, SC-004)

1. On the request from scenario 1, as `agent` choose **Add internal note**, post "candid note" with an attachment, then post a public reply.
   **Expect** the reply mail quotes Ann's last message, not the note.
2. As anonymous and as `stranger` (who watches `acme/support`), try: `/acme/support/issues/<n>`, the Issues list, `/acme/support/desk`, issue search and `#` suggestions, the repository Activity page and feeds, the dashboard, `GET /api/v1/repos/acme/support/issues`, `…/issues/<n>`, `…/issues/<n>/comments`, `/repos/issues/search`, and both attachment links.
   **Expect** 404 or absence everywhere; open-issue counters unchanged; `stranger` has no notification and no mail.
3. Subscribe a webhook to issue and comment events. **Expect** deliveries for the request and the public reply, none for the note.

The integration test `TestDeskVisibility` runs this matrix for anonymous, non-agent, watcher, reporter and agent.

## Scenario 3 — agent with only the Service Desk permission (US3, SC-005)

1. Sign in as `agent`. **Expect** the repository opens on the Desk tab; `acme/app` is 404.
2. Use each filter (unassigned, mine, waiting on customer, escalated). **Expect** matching lists.
3. Post a comment whose lines are `/assign @agent`, `/label bug`, text, `/close`. **Expect** assignment, label and closure applied; the customer mail contains only the text.
4. Send a mail *from Ann* containing `/close` on its own line. **Expect** a public comment with that text; the request stays open.

## Scenario 4 — forged sender (US7-3/4, SC-007)

1. Send a mail with `From: agent's address`, body `/close`, **without** an `Authentication-Results: mx.test.local; dmarc=pass …` header. **Expect** content shown as received through the desk from that address, authored by `gitea-service-desk`; nothing closed.
2. Repeat with a forged `Authentication-Results` header for a different authserv-id. **Expect** the same.
3. Send from `it@quay.test` with a trusted `dmarc=pass`. **Expect** the request authored by `quay` and listed under **My requests** for `quay`.

## Scenario 5 — joining a thread (US4)

1. From `carol@partner.test`, mail the request's reply address. **Expect** the comment is added and Carol is a CC participant with source "thread".
2. From `mallory@evil.test`, mail `incoming+desk=acme=support@test.local` with subject "Re: [acme/support#<n>]" and no valid reference. **Expect** a *new* request; Mallory is not a participant of the first.
3. As `agent`, remove Carol. **Expect** Carol gets no further mail, does not see the request in the portal, and a new mail from Carol to the reply address is dropped.

## Scenario 6 — escalation (US5)

1. As `agent`, click **Escalate** before an organization owner allowed it. **Expect** a refusal with the reason.
2. As an owner of `acme`, allow escalation in the desk settings. As `agent`, escalate to `acme/app` with a summary.
   **Expect** an issue in `acme/app` by `gitea-service-desk` with the title, summary, labels and a link back, a banner saying comments are shared with the desk, and no customer name, address or message text.
3. As `dev`, comment on and close that issue. **Expect** two internal notes on the request naming `dev`; the request shows reference, title and state "closed".
4. As `agent`, open `acme/app` and the escalated issue's URL. **Expect** 404.
5. `/escalate other-org/repo`. **Expect** a refusal with the reason.

## Scenario 7 — portal (US6)

1. At `/-/desk/portal` submit `ann@customer.test`, then `nobody@nowhere.test`. **Expect** the identical confirmation page; only Ann receives a mail.
2. Open Ann's link. **Expect** her requests across desks; the internal note and its attachment are absent; reply with an attachment works and appears as a public comment from her address.
3. Change the request ID in the URL to one Ann is not on, and request the note's attachment UUID through the portal route. **Expect** the same 404 as for a random ID.
4. Check every other mail sent in these scenarios. **Expect** none contains a `/-/desk/portal/link/` URL.

## Scenario 8 — web form (US8)

1. Enable the web form; open `/acme/support/desk/new` anonymously and submit. **Expect** a request with source "web form" and an acknowledgement.
2. Submit with `agent`'s address in the email field while signed out. **Expect** the request is authored by `gitea-service-desk`.
3. Submit six times within an hour from one IP. **Expect** the sixth is refused with status 429.
4. With `[service] ENABLE_CAPTCHA = true`. **Expect** the captcha is required.

## Scenario 9 — remote images (FR-008, FR-009, SC-008)

Send HTML-only mails whose `<img>` points at:

| Target | Expect |
|---|---|
| A public PNG | Stored as an attachment; content references the stored copy |
| `http://127.0.0.1:3000/…`, `http://169.254.169.254/…`, a private-range host | `[image unavailable: <url>]`; no request reaches the target |
| A public URL that redirects to `http://localhost/` | Same placeholder |
| A public URL returning HTML or SVG with `Content-Type: image/png` | Same placeholder; nothing stored |
| 21 images, or one above 5 MB | The excess / oversized ones show the placeholder |

With image downloading switched off for the desk, every remote image shows the placeholder.

## Scenario 10 — administration (US9)

1. Change agent teams, toggle the web form, disable and re-enable the desk, allow and revoke escalation. **Expect** one audit record each.
2. Disable the desk and mail its address and a reply address. **Expect** nothing is created.
3. Call the routes in [contracts/rest-api.md](contracts/rest-api.md) with tokens of `agent` and of `stranger`. **Expect** success and 404 respectively; settings routes succeed only for a repository admin.
4. Subscribe a webhook to `desk`. **Expect** `request_created`, `request_replied` and `request_escalated` deliveries without participant addresses.
5. Open the figures on the settings page. **Expect** counts by source, median first-response time, escalated and reopened-by-customer counts matching the scenarios above.
6. Run the existing `TestIncomingEmail` integration test. **Expect** it passes unchanged (SC-012).
