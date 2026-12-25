# Validation quickstart

Run after implementation in a disposable workspace. Use the Node version in .nvmrc, Corepack/Yarn, Docker Compose, a configured development .env, a capture inbox and enabled worker, cron, collaboration and web services. Configure database and Redis URLs to match Compose. Create the dedicated outline-test database for server tests. Use separate manager, editor, reader/commenter and outsider mailboxes and two collections with different readers.

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
```

Use another terminal for focused regressions and the new collocated suites for provider ingress, processing, policies and component behavior. Existing baseline examples:

```sh
yarn test server/commands/documentCreator.test.ts server/commands/documentCollaborativeUpdater.test.ts
yarn test server/policies/document.test.ts server/emails/templates/NotificationEmails.test.ts
yarn tsc --noEmit
```

## Qualify each provider separately

Start the ten-minute setup timer with a verified inbound domain, MX control, service credentials, trusted sender-identity evidence and a reachable HTTPS instance. Configure the inbound domain, chosen adapter and trusted endpoints described in [the provider contract](contracts/providers.md). Use a confirmation transport with reconcilable acceptance.

1. **SES.** Point the inbound subdomain MX at SES receiving in the chosen region. Verify the domain and activate its receipt rule set. Grant SES publish/write permissions, subscribe the Outline SES hook to the approved SNS topic and confirm that it activates automatically. Use a base64 SNS action for the small-message check. Repeat with an S3 receipt action publishing to SNS, scoped reader role and a message larger than 150 KB. Check the captured original against the submitted MIME bytes. Repeat signed fixture tests for each supported partition, approved failover region and configured test endpoint.
2. **Mailgun.** Configure the region’s inbound domain and MX. Add a recipient route with a store-and-notify action targeting the Mailgun hook. Configure webhook signing and regional storage-read credentials separately. Send a notice, retrieve it as original MIME and verify one filing. Repeat the same acceptance scenario with the configured relay, authenticated manifest and its private object store.
3. Stop the timer when a manager opens the first page for each walkthrough. Target under ten minutes per provider. Repeat receipt submission concurrently and after a restart. Expect a single contribution and confirmation per address. Verify a matching 24-hour Mailgun retry is accepted, older notifications are rejected, and untrusted provider destinations receive no requests.

## Acceptance runs

| Run | Expected result |
|---|---|
| Enable the first collection from its menu. Copy as reader from header and Overview. Send a formatted notice with PDF, CID and linked image from mobile. Expire the linked source. | One published root page retains full subject, table/list/link structure, images and PDF. The registered mailbox receives its link. As another reader open the original directly on mobile. |
| File as a viewer, then as an outsider. Try blank subject, attachment-only and an oversized part. Revoke the enabling manager’s rights before processing another viewer message. | Attribution distinguishes sender and actor. Fallback title and attachment-only filing work. Oversized part appears in confirmation omissions. Unauthorized deliveries have a reason and produce no page. |
| Append with URL ID and full slug into a readable, read-only page in the second collection. Keep an editor connected and append two messages concurrently. Repeat with missing, foreign and unreadable targets. | Reload both editor and database state. Earlier content, edits and both sections survive once, with individual originals. Each confirmation uses its own preceding paragraph if present. All inaccessible-target cases file in the first collection with identical fallback behavior. |
| Reply from a phone to a new comment, reply and mention. Forward to another permitted commenter, then an outsider. Test a resolved thread and a signature/quote-only reply. | Only new content from authorized respondents appears, once per delivery. Valid reply reopens the thread, subscribers receive normal notifications, and empty/unauthorized replies leave the thread untouched. |
| Rotate and disable the address while work is queued. Disable workspace email while a reply is queued. Inspect manager log as manager and viewer, then revoke destination access and retry a copied media URL and original URL. | Retired tokens and disabled workspaces cannot contribute. Disabled workspace emits no inbound reply address. Viewer cannot access the log. Links and file bytes require current destination access. Log entries disappear after 30 days while authorized page originals remain accessible. |
| Interrupt processing after durable receipt, after commit and during confirmation acknowledgment. Force four transient failures. Inspect metrics and logs. | Pending work resumes from its checkpoint. Confirmed content is preserved. Submission reconciliation prevents duplicate confirmations. Exhaustion records Failed after three retries. Receipt and message IDs correlate outcomes, counters and median latency. |

Record the adoption and latency measures in [the rollout plan](plan.md) using distinct deliveries and eligible-workspace denominators.

## Implementation qualification, December 24, 2026

| Check | Result in the disposable environment |
|---|---|
| Build and regressions | Production build and TypeScript passed. The 13 focused Vitest suites passed all 195 tests. Repository lint exited successfully with 231 warnings. |
| Installation and schema | Node 26, Yarn, PostgreSQL and Redis. All five feature migrations applied from a fresh database, rolled back through the feature boundary, then reapplied. |
| Provider capture | Signed SNS fixtures exercised automatic subscription confirmation, inline MIME and a versioned 160 KiB object in the commercial, China and GovCloud partitions. Mailgun fixtures exercised authenticated regional retrieval, private relay retrieval, byte verification, retry binding, rejection of conflicting notifications and recovery after capture failure. |
| Setup time | Live SES and Mailgun setup times are unmeasured. This environment had no verified inbound domain, MX control, provider account credentials or public receiving endpoint. The ten-minute gate remains open for both providers. |
| Mobile and collaboration | Chromium with the iPhone 13 device profile opened a reader’s original message directly. An independently processed append appeared in the connected editor with its own original-message action. The reader used both collection copy actions by touch. The Overview link and button had accessible names and the button followed the link in keyboard order. The workspace Features control rendered for an admin. |
| Delivery and recovery | PostgreSQL integration tests covered concurrent duplicate delivery, stale lease recovery, pending confirmation redrive, delayed retries and exhaustion. A transport fixture accepted a submission and lost its response. Reconciliation recovered the acknowledgment with one submission. The selected production confirmation service still needs the same interruption test and mailbox delivery verification. |
| Authorization and expiry | Tests covered collection and thread revocation, manager-only log access, a result outside the manager’s workspace, the exact 30-day boundary, and continued authorized download after operational cleanup. Disabling the workspace dropped queued mail and suppressed an outstanding confirmation while preserving the filed page. |
| Local filing latency | Across 30 successful local page and append fixtures, the median time from the stored receipt timestamp to creation of the contribution was 0.548 seconds. These test fixtures bypass public mail routing and include direct worker invocation. |

The dated rollout gates and remaining external checks are recorded in [the rollout plan](plan.md).
