# Validate Email to Outline

Run this guide against the feature build. Use a disposable instance with working sign-in, an initialized workspace, private file storage, outbound SMTP, and a public HTTPS endpoint reachable by the selected provider. Provision the inbound domain, DNS access and provider account first. For cloud validation, enable the inboundEmail entitlement. Use accounts for a workspace admin, an Operations manager, a creator, a read-only guest, a commenter and someone outside the workspace.

## Start the checkout

From the repository root with a supported Node.js version, Yarn, Docker and the instance’s development environment configured, run:

```bash
docker compose up -d postgres redis
yarn install --immutable
NODE_ENV=development yarn db:migrate
yarn dev:watch
```

Run the web, collaboration, cron and worker services against the same database, Redis and private file store. Route provider callbacks over HTTPS to the backend. Set the server environment from [the proposed operator settings](contracts/interfaces.md#proposed-self-host-settings) and restart services when switching providers.

## Amazon SES

1. In a receiving-capable SES region, verify the domain and publish the regional inbound MX record. Prepare a private S3 prefix and SNS topic for the receipt rule. Grant SES permission to write objects and publish only for the intended account and rule. Grant the instance read access to that prefix and permission for trusted subscription confirmation.
2. Set INBOUND_EMAIL_PROVIDER to ses, INBOUND_EMAIL_DOMAIN to the verified domain, and the topic ARN, bucket and prefix to the provisioned values. Subscribe the instance’s HTTPS /hooks/inbound-email/ses endpoint to that topic. Check SNS shows a confirmed subscription without visiting a link from the payload.
3. Activate a recipient-domain rule with an S3 action and SNS notification. Enable Email to Outline in workspace Features and enable Operations through its collection menu. From a recognized mailbox, send a message over 150 KB with a PDF to the copied address. Check the page, attachment, original and confirmation. On a separate test rule, select an SNS action with Base64 encoding and repeat with mail below 150 KB. Ensure only one rule handles each test delivery.

## Mailgun

1. Verify the inbound domain in its provisioned US or EU region and publish Mailgun’s supplied MX records. Select mailgun and set the domain, region, webhook signing key and stored-message API credential. Restart the instance.
2. Add a recipient-matching Mailgun Route for that domain with store(notify="https://YOUR-OUTLINE-HOST/hooks/inbound-email/mailgun") and stop subsequent matching actions. Enable Operations and send the same notice from the registered mailbox. Check the provider’s successful callback, one page and a byte-preserving original. Repeat in the other region during release qualification.
3. For an installation using a self-hosted relay, select its explicit authenticated profile, exact object endpoint, bucket and prefix, and dedicated read credential. Deliver through that relay using MinIO. Verify receipt, attribution and the original. Change to an unconfigured storage destination in a fixture and verify it is rejected before credentials are sent.

Time each provider procedure on a fresh configured instance with domain verification, MX propagation and account provisioning complete. Record elapsed time to first filed message against SC-005.

## End-to-end checks

| Exercise | Expected result |
| --- | --- |
| Forward formatted mail from a phone as creator, then as read-only guest. Include a table, links, CID image, linked image and PDF. Try a plain-text, empty-subject and attachment-only message. | One published top-level page per message, intact subject prefixes, usual untitled display and plain-text breaks. The creator or enabling manager owns the filing as appropriate. A colleague can identify the sender. |
| Try a file at the upload limit and another one byte above, an unavailable linked image, and an image on a configured internal host. | Eligible files appear in order, omitted filename appears in the confirmation, the unavailable image retains a safe link, and the trusted image remains visible after the source expires. |
| Open each original from a mobile browser, move the page to a private collection, revoke the reader’s access and reuse the original, preview, image and file URLs. | The authorized preview is readable on mobile. Every URL enforces current page access. Log expiry at 30 days leaves authorized originals readable. |
| Send to the plus-address using first the URL ID, then the full slug of a visible read-only page in another collection. Send two distinct messages while an editor is typing. Repeat with missing, foreign, archived, deleted and invisible targets. | Both dated sections, per-section originals and concurrent edits survive reload. Each append confirmation quotes its preceding paragraph if present and still readable. All unavailable targets produce the same new-page fallback with no target details. |
| Reply from a phone to a comment, reply notification and comment mention. Forward a notification to a different authorized commenter, resolve the thread and reply. Repeat with quoted history only, a signature only and a viewer without commenting access. | All recipients see the same thread address. Only new substantive text posts as the matched user. Only an accepted reply reopens. A subscriber receives the ordinary notification. |
| Copy the address as a guest, then try Recent messages. Rotate and disable as manager while mail is queued, revoke the enabling manager’s filing rights, then disable the workspace feature. | Guest can copy and cannot inspect the log. Stale or disabled destinations and lost owner rights produce drops. New comment notifications omit inbound Reply-To while the feature is off. |
| Send through a trusted forwarding rule with missing checks, then deliver unverified identity and unknown/suspended sender cases. Inspect history as manager. | Attributable eligible mail files. Dropped messages have diagnosis, no confirmation and no page link. Absent checks show unavailable. Inaccessible result pages have no identifying details. |
| Replay a provider fixture concurrently, after filing, and at the 24-hour Mailgun boundary. Stop the worker before commit, restart it, then simulate three retries for a transient failure. | Acknowledged receipts survive restart. Per-recipient content and confirmation intent remain unique. Older-than-window Mailgun callbacks fail authentication. Four failed attempts yield one terminal Failed result. |
| Inspect a successful and a dropped receipt in operator telemetry. | Provider request ID and Message-ID correlate stages. Outcome counters distinguish failures and drops, and arrival-to-publish timing includes queue delay. |

## Focused regression run

Use the existing conversion and collaborative update suites as regression baselines. Run feature tests added alongside the relevant routes, commands, queue tasks, email templates and UI components during implementation. Include simultaneous transactions for receipt/address and document locks, membership changes before confirmation, provider authentication, and denied reads through alternate asset endpoints.

```bash
yarn test server/converters/DocumentConverter.test.ts server/commands/documentCollaborativeUpdater.test.ts server/emails/templates/NotificationEmails.test.ts
yarn tsc --noEmit
yarn lint
```

## Validation record for 24 December 2026

Four additive migrations applied to a fresh local PostgreSQL database. All 122 focused tests passed across 11 suites using Node 24, PostgreSQL and Redis. The production build and TypeScript check passed. Repository lint completed with 234 warnings and no errors. Provider callback tests used fixtures and controlled storage responses. A Chromium session with a 390 × 844 touch viewport opened an authenticated original as a reader, displayed its message and download action, and fit the viewport without horizontal scrolling.

| Task | Outstanding release evidence |
| --- | --- |
| T042 | A physical phone, a mobile mail client and a second participant are required to complete the send, reply and colleague-identification walkthroughs. |
| T043 | No verified inbound domain, public HTTPS deployment, SES receipt rule or Mailgun receiving account was available. Both ten-minute setup measurements remain unobserved. Staging rollout, gate rollback and queue draining on that deployment, design-partner latency and failure rates, and the 60/90-day adoption and reply measurements remain pending. |

The workspace switch is in Settings → Features. The existing Application scene manages OAuth clients. Regional Mailgun delivery uses the stored message for identity evidence and verifies aligned DKIM when the provider omits an authoritative verdict. For an uncertain SMTP handoff, operators reconcile the existing confirmation against the mail provider’s delivery record using the procedure in the repository README.
