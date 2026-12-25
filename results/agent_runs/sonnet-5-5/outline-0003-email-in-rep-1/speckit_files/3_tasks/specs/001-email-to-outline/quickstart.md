# Quickstart: Validating Email to Outline

## Prerequisites
- `yarn install`, Postgres and Redis running, `yarn db:migrate`.
- Env: `INBOUND_EMAIL_PROVIDER=mailgun` (or `ses`), `INBOUND_EMAIL_DOMAIN=mail.example.test`, provider keys (see [contracts/inbound-endpoints.md](./contracts/inbound-endpoints.md)). With no provider set, confirm the feature is off.
- A workspace with an admin, a collection manager, an editor and a viewer.

## 1. Automated checks
```bash
yarn test plugins/inbound-email
yarn test server/models/CollectionEmailAddress.test.ts
yarn test server/emails/templates/NotificationEmails.test.ts
yarn tsc && yarn lint
```
Expected: all pass, including signature rejection, replay, SSRF refusal, idempotency, access and fallback cases.

## 2. Webhook simulation (no real provider)
Post a signed Mailgun payload (or a signed SNS fixture with the override host for test tooling) to `/api/inboundEmail.<provider>` using the fixtures under the plugin's test folder.
- Valid signature: `200`, a page appears within seconds. Tampered signature, stale timestamp or reused token: `401`, no row created.

## 3. Scenarios (see [spec.md](./spec.md) stories)
1. **US3**: As manager enable email on a collection; copy the address; regenerate; mail to the old address is logged "Address turned off" and not filed.
2. **US1**: Send HTML with table, PDF, cid and linked image from the editor: page, attachments and copied images appear; header shows "Sent by … via email"; "View original message" opens for readers and returns 404 for others; sender receives a confirmation.
3. **US1.4**: Send as viewer: page is authored by the address owner with the viewer in the attribution.
4. **US4**: Send to `<address>+<urlId>`: dated section appended, earlier content identical; to an unreadable or archived page: filed as new page, confirmation reveals nothing.
5. **US2**: Reply to a comment notification: reply appears as the recipient; sender without comment access is dropped; resolved thread reopens.
6. **US6/7**: Managers see Recent messages; non-managers do not; toggle the workspace setting off and verify drops and no reply address in notifications.
7. **SSRF**: Email with `<img src="http://127.0.0.1/…">` leaves a plain link and makes no request (unless allow-listed on self-hosted).

## 4. End-to-end in the real app
Use the `verify-outline` skill to start an isolated instance, run steps 2–3 headless, and capture screenshots and DB checks.
