# Validate scoped tokens and connected apps

Run this guide against the implemented feature in a disposable provisioned Zulip development realm. The proposed routes are defined in [integration interfaces](contracts/integrations.md). The expected row and credential states are in the [data model](data-model.md).

## Setup and smoke tests

From the repository root in the development environment:

```sh
./tools/provision
./manage.py migrate
./tools/run-dev
```

Use the realm URL printed by the dev server. Sign in as a member, create two project channels, and arrange a third private channel accessible only to a designated approver. Add a second approver, a bot owned by the member, and another realm for isolation checks. Keep one existing client configured with the member's full access key. Configure a test-only HTTPS receiver allowed by the dev operator that records delivery IDs and can return controlled responses. Ensure the scheduler and rotation worker are running for scheduled trials.

In another development shell run these existing regression suites, then the new scoped-token suites delivered with implementation:

```sh
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_webhooks_common zerver.tests.test_upload
./tools/test-backend zerver.tests.test_event_queue zerver.tests.test_event_system zerver.tests.test_message_fetch
./tools/test-backend zerver.tests.test_openapi zerver.tests.test_bots zerver.tests.test_auth_backends
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_connection_requests zerver.tests.test_connection_approvals
./tools/test-backend zerver.tests.test_api_token_activity zerver.tests.test_api_token_rotation zerver.tests.test_upload_s3
./tools/test-js-with-node
./tools/test-js-with-puppeteer api-token-inventory.test.ts connection-requests.test.ts
./tools/test-js-with-puppeteer settings.test.ts admin.test.ts user-deactivation.test.ts
```

Run the implemented browser scenarios with the Puppeteer runner and lint changed paths with `./tools/lint`. For time and concurrency boundaries use controlled clocks, transaction-aware tests with separate database connections, and a controlled receiver. Never advance the host clock on a shared server.

## 1. Contractor and CI access (SC-001, SC-004)

1. In Personal → API tokens & apps issue a read-only token for the two project channels. Download its zuliprc. Check the site, email and one-time key. Reopen the list and email receipt and verify that neither can recover the key. Seed distinguishable messages in both project channels, a third channel and a DM.
2. Source the site's URL, email and token into local shell variables and call discovery. The two project channel IDs should match the grant. Compare a search with direct reads, edit history, narrow matching, pagination and a live subscription. All seeded project messages must be available and no other seeded message may appear.

   ```sh
   curl --fail-with-body --user "$EMAIL:$TOKEN" "$SITE/api/v1/api-tokens/current"
   ```

3. Remove a channel after registering a queue, while events are buffered. Fetch and poll again. Verify the removed channel disappears from both results. Repeat after the user loses access, then with an explicitly empty grant. Exercise restricted attachments, moves across the boundary, reactions and webhook sends per the [authorization contract](contracts/authorization.md).
4. Give an owned CI bot only send scope for the builds channel. Verify permitted posts show the bot as author. History and out-of-channel sends fail. Regenerate the bot's full key and verify the scoped bot still works. Repeat with a human full key. Test mobile login, terminal client, browser session and an existing webhook across issuance, rotation and revocation.
5. At the expiry instant verify scoped calls return 401 INVALID_API_KEY. Disable the server feature and repeat with an otherwise active grant. Legacy clients continue to authenticate with valid credentials in both cases.

## 2. App handoff and escalation (SC-002)

1. On the realm origin propose access using the API contract. Keep the polling credential in the app. Open the browser link signed out. Log in, inspect the access and expiry, then amend the proposal in the app. Submitting the earlier revision must require review. The app still polls pending.
2. Connect the current grant in one action. Race two authenticated claims. Exactly one response supplies the credential. Check that subsequent claims report claimed and that an identifier alone and credentials from a second realm cannot claim it.
3. Propose the approver-only channel. Ask an administrator and check each designated approver's Notification Bot DM. Approve once and verify that both participants see the connection, the effective user is the approver and the requester still lacks channel access. Repeat on separate requests with decline, expiry at 24 hours, an ineligible approver and an owner-configured lifetime cap.
4. Request an expansion on the existing connection. Verify its original secret has its old permissions until the token user consents, then the updated permissions with the same ID and secret. Check stale terms, competing decisions and a proposed destination change. Race direct issuance against approval at 49 human grants and 9 bot grants. Exactly one new grant fits in each case.
5. Verify guests cannot create or connect even in the eligible group and only owners can change approval eligibility. Inspect receipt and reminder emails in the dev email viewer, including deduplication when requester and authorizer match.

## 3. Scheduled rotation and delivery (SC-003)

Set a one-day interval. Send a sample and inspect its signature, status and plain-text response. Configure the receiver to accept the scheduled replacement and check both credentials immediately and just before the 24-hour cutoff. Only the new credential works at the cutoff. Rotate again within the overlap and confirm the oldest key immediately fails.

Repeat with a receiver that fails. Observe one generation, identical signed bytes and five retries after the initial attempt, followed by one failure DM. Test revocation and expiry between attempts, worker restart, test response truncation, redirect refusal and a disallowed destination. Confirm no stale job issues or reactivates a grant.

## 4. Offboarding, retention and review (SC-004, SC-005)

Inspect personal and organization Activity and the admin profile. Make repeated calls to one endpoint in an hour. Check one sample with timestamp and IP, minute-precision last use and ordinary action attribution to the token user. Check aggregate counts independently of sampling. Deactivate during an overlap. Both keys must stop working immediately, while admin profile history remains for 30 days. Repeat with password change and reset, then reactivate and confirm credentials stay revoked. Disconnect another live connection and verify both participants' listings and its activity disappear. Check hourly samples age out at 90 days.

At the January partner review, have a representative for each use case identify the effective user, readable channels, permitted changes and expiry from the screens alone. Record misunderstandings against the labels before beta. On the February binding builds, run an existing Python and JavaScript message listener using the downloaded zuliprc or claimed credential and confirm discovery and live channel selection without bot edits. Repeat consent at narrow width and check keyboard focus, translated labels and both themes.

## Implementation verification, December 25, 2026

- Applied migrations 0819–0824 to the development database. Django reports no model drift. A checkout of the preceding revision created a realm against the migrated schema. The new code read its default policy and exercised the realm with separate users, approvers, a bot and channels.
- The final regression run passed 1,256 tests across authentication, webhooks, local and S3 uploads, messages, bots, event queues, event registration, OpenAPI and the new grant, request, rotation and audit modules. Separate PostgreSQL connections exercised competing decisions, claims, quota allocation and hourly activity samples.
- Tested scoped originals and thumbnails against the S3 test backend, including access removal. Tested forwarded tusd requests with the wrong organization. Checked the rotation switch with a pending delivery and a legacy client, then resumed the worker. The transport tests used a controlled response and checked signature, redirects, timeout, body truncation and retries.
- Ran the Node suite, the TypeScript compiler, changed-path lint, and browser tests in the disposable development realm. Git commit lint requires an upstream reference absent from this checkout and was excluded. The final two browser scenarios passed, covering credential and signing-secret disclosure, admin profile activity before and after revocation, signed-out login return and stale consent. Browser handoff used a 390-pixel viewport, keyboard focus and light and dark media preferences. The Django and Handlebars templates use Zulip's translation functions. New source strings still require the project's normal translation process.
- The consent form and pre-consent sample use the existing server-rendered login and CSRF infrastructure. Approval text, private channel masking, expiry override and stale decisions are tested at that rendering boundary. Settings use the existing web client. The five-minute job uses the existing Puppet cron resource on the frontend-once host.

Partner feedback, independent security and online-migration sign-off, and tests of the external client releases are outstanding. Local results above are implementation evidence for the release review.
