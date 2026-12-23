# Quickstart: Email to Outline

This guide describes implementation validation and the minimum self-hosted configuration path. Provider credentials and receiving-domain DNS records are managed outside the Outline application.

## Prerequisites

- Node.js version supported by the repository and Yarn 4.
- A running PostgreSQL and Redis instance.
- A configured Outline file storage provider.
- For live ingress, an SES receiving domain and S3/SNS receipt rule, or a Mailgun receiving domain and inbound route.
- A public receiving domain with inbound email configured. Use a separate domain from normal user sign-in mail when possible.

## Local development

1. Install dependencies with yarn install.
2. Configure the normal local Outline database, Redis, and storage settings.
3. Add inbound settings for local development. Set `EMAIL_INBOUND_ENABLED=true`, `EMAIL_INBOUND_DOMAIN`, and `EMAIL_INBOUND_PROVIDER` to `ses` or `mailgun`. SES also requires `EMAIL_INBOUND_SES_TOPIC_ARN`, `EMAIL_INBOUND_SES_REGION`, and `EMAIL_INBOUND_SES_S3_BUCKET`; Mailgun requires `EMAIL_INBOUND_MAILGUN_SIGNING_KEY`.
4. Set ALLOWED_PRIVATE_IP_ADDRESSES only to the private IP/CIDR ranges that are intended to serve email-linked images.
5. Apply schema changes with yarn db:migrate.
6. Run the application with yarn dev:watch.
7. Enable email intake in the test workspace, create a collection address, and use provider-signed fixtures or a provider sandbox message.

## Focused validation

Run the focused suites as implementation adds them:

~~~sh
yarn test server/models/CollectionEmailAddress.test.ts
yarn test server/models/EmailDelivery.test.ts
yarn test server/commands/inboundEmailProcessor.test.ts
yarn test server/routes/api/email/inbound.test.ts
yarn test server/routes/api/collections/collections.test.ts
~~~

Expected coverage:

- A valid provider request persists one delivery and queues work; a duplicate request cannot create duplicate content.
- Invalid provider signatures are rejected. Oversized multipart fields, files, or SES objects stop processing within configured read limits.
- Unknown, suspended, unauthorized, disabled, and replaced-address messages produce their expected history outcome without content mutation.
- HTML and plain-text messages create a published page. Tables, lists, links, inline CID images, bounded attachments, original .eml, sender attribution, and confirmation link are retained. Append confirmations include the immediately preceding paragraph when available.
- An append by page short ID and full slug preserves prior content and Yjs state. Missing targets create a new page. Concurrent appends remain serialized.
- Comment replies preserve mail threading, remove quoted text/signatures, attribute the matched sender, obey comment policy, and reopen resolved threads.
- Delivery history excludes records older than 30 days and denies users without collection management permission.
- Private image sources are copied only when allowed by the existing private-IP filter; redirects and oversized responses remain bounded.

## Self-hosted setup validation

1. Choose SES or Mailgun and configure its receiving domain, DNS, and provider route using the contract in contracts/inbound-provider-webhooks.md. Point the provider to `POST /api/email/inbound/ses` for SES or `POST /api/email/inbound/mailgun` for Mailgun.
2. Set `EMAIL_INBOUND_DOMAIN`, `EMAIL_INBOUND_PROVIDER`, and the credentials for that provider in the self-hosted environment. Keep `EMAIL_INBOUND_ENABLED=false` until the route and signature verification settings are ready. Tune `EMAIL_INBOUND_MAX_SIZE`, `EMAIL_INBOUND_MAX_ATTACHMENTS`, `EMAIL_INBOUND_TIMEOUT`, and `EMAIL_INBOUND_TIMESTAMP_TOLERANCE` only when the defaults do not fit the deployment.
3. Apply migrations and restart web and worker processes.
4. Enable workspace intake from the administrator settings. Enable a collection address and send a message from an active account that can read the collection.
5. Confirm that a page and delivery-history row appear, then send a reply to a comment notification and confirm it appears in the correct thread.
6. Rotate and disable the collection address. Verify messages to retired addresses are rejected and classified in history where delivery metadata is available.

The setup is complete when a correctly signed provider request is acknowledged after durable acceptance, content appears within the target latency, unauthorized users cannot discover or access the collection content, and the workspace switch suppresses both inbound acceptance and comment reply addresses.
