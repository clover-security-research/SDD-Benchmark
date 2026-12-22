# Email to Outline validation quickstart

## Local setup

Use a repository-supported Node.js release, Yarn, PostgreSQL, Redis, private file storage and an SMTP capture inbox. Configure the normal development and test environment as described in `docs/ARCHITECTURE.md` and `docs/SERVICES.md`. Prepare two collections in one workspace, one private page, a resolved comment thread, and manager, reader, commenter and unauthorized accounts. Keep a second workspace for isolation tests.

After implementation, run:

```sh
yarn install --immutable
yarn db:migrate
yarn dev:backend
```

Run focused tests against the migrated test database and Redis:

```sh
yarn test emailInbound
yarn test emailDelivery
yarn test emailProvenance
yarn tsc --noEmit
```

Use those Vitest file filters for the planned collocated suites. Run the application with its normal development configuration for the UI scenarios.

## Provider smoke tests

Use a test domain with inbound MX configured for the selected provider, a reachable HTTPS endpoint and a trusted submission path with verified send-as permissions. Run each provider on a separate instance or restart with that provider's configuration. Follow the [interface contract](contracts/interfaces.md) for endpoint and payload expectations.

1. For SES, configure the receipt rule, restricted topic and signed HTTPS subscription. Deliver one SNS inline MIME message and one message using the configured S3 receipt action. Check configured-partition handling with adapter fixtures and verify scoped S3 retrieval.
2. For Mailgun, configure the inbound domain, regional signing and retrieval settings, and raw MIME route. Send one direct message and one stored-message notification. Verify that retrieval uses the configured region and account.
3. With provider prerequisites in place, time setup through first successful message for each provider. Target ten minutes per walkthrough. Repeat with an approved private origin and verify that only explicitly authorized destinations are fetched.

## End-to-end checks

| Scenario | Expected result |
|---|---|
| Reader forwards an authenticated fixture with a table, CID image, linked image, PDF and prefixed subject | One published top-level page with original subject, supported content and files. The manager acts only when delegation is needed and the actual sender appears in header, revision and activity. The matched account receives one confirmation. |
| Reader opens, previews and downloads originals and files on desktop and mobile, then loses access | Current readers can access content. Same-workspace unauthorized users, anonymous users and revoked readers cannot reuse an attachment URL or range request. |
| Manager rotates then disables an address. Viewer uses collection menu and Overview | Viewer can copy during availability. Retired routes create no content. Only managers/admins see controls, diagnostics and authorized result links. Workspace-off blocks writes and new inbound Reply-To addresses. |
| Two concurrent appends target the same readable read-only page across collections using full slug and bare ID | Both sections persist alongside the existing collaborative content. Confirmations include the preceding paragraph when applicable. Missing, unreadable and cross-workspace targets produce ordinary filing without target disclosure. |
| Eligible colleague replies to a forwarded mention on a resolved thread with signature and quoted history | One child comment attributed to the colleague, thread reopened and normal subscriber notifications delivered. Empty, unauthorized and mailbox-unverified replies create no comment and leave resolution intact. |
| Replay provider callback and resend the same Message-ID, including without a Message-ID and with distinct suffixes | Each logical destination gets at most one effect and confirmation. Different append targets are independent. Durable accepted work survives interrupted queue dispatch. |
| Revoke read/create/comment permissions or disable settings while queued. Inject storage or worker failure | Commit uses current permissions. Lost delegation is visible in logs. Recoverable failures receive three delayed retries. Oversized raw MIME produces no partial document, while file/image omissions preserve readable content. |
| Deliver from an unknown mailbox, send an invalid provider signature, try an untrusted storage reference or redirect | Unauthenticated work has no content effects. Known-collection drops record permitted diagnostics. Credentials stay within configured service scope. A verified sender through an approved forwarding path can succeed despite failed diagnostic verdicts. |
| Advance retention beyond 30 days and replay an old accepted message | History expires, provenance and authorized originals remain, and replay produces no new effect. Check provider outcome counts, median successful filing time and terminal failure rate separate from drops. |

Use delivery state and retention rules in the [data model](data-model.md) to verify persisted effects after reload. Measure median filing under 30 seconds and terminal failures below 1% for valid addresses. Track adoption and reply-share targets with rollout telemetry after GA.
