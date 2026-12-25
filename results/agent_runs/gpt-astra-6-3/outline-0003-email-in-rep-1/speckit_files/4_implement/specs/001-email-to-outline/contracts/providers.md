# Inbound provider contract

Proposed environment settings are INBOUND_EMAIL_DOMAIN and INBOUND_EMAIL_PROVIDER (ses or mailgun), plus the provider settings below. Validate a single provider at startup. Absent configuration leaves self-hosted intake off. Keep secrets in server environment only. Use TLS, ephemeral Redis rate limits and bounded request parsing before generic RPC authentication. Reject wrong provider or failed verification with 403, malformed requests with 400 and oversized bodies with 413. Return 503 on temporary persistence failure. Return 202 for durable receipt, duplicate or intentional drop with no routing details. Confirm subscriptions separately with 2xx only on success.

## Amazon SES walkthrough

1. Set provider ses, inbound domain, INBOUND_SES_TOPIC_ARN, INBOUND_SES_REGION and INBOUND_SES_BUCKET with a restricted object prefix. Grant read access only there. Start web and worker services.
2. Subscribe HTTPS POST /api/inboundEmail.ses to the configured SNS topic with standard SNS envelopes. Verify automatic confirmation in the topic console.
3. Route domain MX to SES receiving. Configure receipt rules with SNS inline raw MIME through 150 KB or S3 delivery with SNS notification for larger mail. Use S3 for all sizes where routing cannot split by size. Send a small notice and a larger PDF and verify both originals.
4. To change region update topic ARN, bucket region and receiving rules together, resubscribe and repeat verification. Derive regional endpoints from AWS partition metadata, including China and GovCloud where services are supported.

Verify SNS Type, TopicArn, MessageId, Timestamp, canonical signed fields and supported signature version using a validated SNS certificate from the exact expected regional HTTPS origin and certificate path. Reject redirects, userinfo, unexpected ports and untrusted certificate chains. Confirm only the configured topic using its signed token against the derived SNS endpoint. Never follow arbitrary SubscribeURL. Parse signed SES mail.messageId, receipt.recipients, verdicts and content or action bucket/key. Read only the configured bucket/prefix via S3. Validate decoded size while streaming.

## Mailgun walkthrough

1. Set provider mailgun, inbound domain, INBOUND_MAILGUN_REGION (US or EU), INBOUND_MAILGUN_SIGNING_KEY and INBOUND_MAILGUN_API_KEY. Configure matching regional domain MX and restart services.
2. Add a receiving route for the inbound domain using store and notify at HTTPS POST /api/inboundEmail.mailgun. Preserve plus addressing. Send a notice with an inline image and check the original and receipt.
3. For self-hosted relays configure an exact HTTPS origin, separate signing key and scoped object credentials. For MinIO pin endpoint, bucket and prefix. Verify a relay delivery with the same checks before enabling production routing.

Accept form timestamp, token, signature, recipient and storage reference. Constant-time verify HMAC-SHA256 over timestamp plus token. Accept ages through 24 hours inclusive, reject future timestamps beyond clock tolerance. Persist token binding to immutable request identity across the retry window. Repeated identical requests are idempotent. Reject changed bindings. Resolve stored MIME using the configured regional API origin and validated object key. Verify envelope against provider metadata before routing. A relay must sign timestamp, token, envelope, object identity and byte digest using canonical length-prefixed fields. Verify the digest before use. Never forward provider credentials to a relay.

## Shared processing

Separate transport verification from optional SPF, DKIM and DMARC verdicts. Keep failed and absent verdicts diagnostic. Use the provider envelope for routing and exactly one parsed From mailbox for account lookup. Require one active, non-suspended exact case-insensitive match within that workspace. No wildcard matching. A missing stable identity fails without publishing.

Bound raw bytes, MIME depth, part count, decoded aggregate, remote response size and time while consuming streams. Apply workspace upload limits per file. Fetch images without credentials through existing safe request controls, validating resolved addresses on each connection and redirect. Permit private image origins only by explicit self-hosted allowlist, separate from storage trust. Remove failed images and remote source alternatives. Never log raw forms, MIME, callback URLs or secrets.

## Operator runbook

Use one provider at a time. Apply the migration before starting web, worker and cron. Set the same environment on all three. Keep DNS propagation and account provisioning outside the timed run. Start the timer with a verified domain, credentials, MX and HTTPS already available. Record elapsed time when the first page appears. The time boxes below are targets, not measured results.

### SES ten-minute check

* Minutes 0–2. Set `INBOUND_EMAIL_PROVIDER=ses`, `INBOUND_EMAIL_DOMAIN=mail.example.org`, `INBOUND_SES_REGION=us-east-1`, `INBOUND_SES_TOPIC_ARN=arn:aws:sns:us-east-1:123456789012:outline`, `INBOUND_SES_BUCKET=example-private-mail` and `INBOUND_SES_PREFIX=incoming/`. Replace example values. Use workload credentials with GetObject on that prefix only. Restart services.
* Minutes 2–5. Subscribe the HTTPS endpoint above with raw delivery disabled. Check subscription confirmation. Grant SES publish and object write access, restrict both to the receiving account and activate the receipt rule set. For reliable delivery at all sizes use the S3 action with SNS notification. For inline delivery select Base64 encoding.
* Minutes 5–10. Enable a collection, send from a workspace member, verify Recent messages, open the resulting page and compare the original. Test both sides of the 150 KiB inline boundary. A 403 indicates topic, certificate origin or object scope mismatch. A 413 indicates a size limit. For regional cutover drain accepted messages, move the bucket and rules, replace both region and topic ARN and repeat subscription verification.

### Mailgun ten-minute check

* Minutes 0–2. Set `INBOUND_EMAIL_PROVIDER=mailgun`, `INBOUND_EMAIL_DOMAIN=mail.example.org`, `INBOUND_MAILGUN_REGION=US` or `EU`, `INBOUND_MAILGUN_SIGNING_KEY` and `INBOUND_MAILGUN_API_KEY`. Use the HTTP webhook signing key and an API credential authorized to read stored messages. Restart services.
* Minutes 2–5. Configure store-and-notify with the HTTPS endpoint above. Check that the regional storage API returns the raw body-mime and authoritative recipient or recipients metadata. Missing envelope metadata fails closed. When moving regions switch MX, credentials, storage and region together.
* Minutes 5–10. Send a plain message and an image attachment. Check the original and retry the same notification. Expect one page. Check clock synchronization, storage key and regional API permissions on failure.
* For an approved S3-compatible relay set `INBOUND_RELAY_ORIGIN` to an exact HTTPS origin, `INBOUND_RELAY_BUCKET`, `INBOUND_RELAY_PREFIX` ending in a slash, `INBOUND_RELAY_ACCESS_KEY`, `INBOUND_RELAY_SECRET_KEY` and a distinct `INBOUND_RELAY_SIGNING_KEY`. Use path-style MinIO with signing region us-east-1. POST URL-encoded timestamp (Unix seconds), token, recipient, key, digest (lowercase SHA-256 hex) and signature. Compute signature as lowercase HMAC-SHA256 hex over the concatenation of the first five values in that order, each prefixed by its UTF-8 byte count and a colon. Never reuse the provider API secret.

For self-hosted private images set `INBOUND_EMAIL_IMAGE_ORIGINS` to comma-separated exact HTTPS origins without paths. Cloud operators can set `INBOUND_EMAIL_DESIGN_PARTNERS` to comma-separated team UUIDs. Leave both provider and domain unset to disable intake. Verified transport does not establish authorship of the From field. Configure sender filtering upstream according to workspace risk tolerance.

Inspect the daily inboundMetrics table for counts and latency. Monitor unfinished deliveries by state and oldest receivedAt, and inspect uncertain confirmations before any manual retry. Never export the raw, envelopeRecipient or from columns to monitoring systems. During rollback keep the migration and private download handlers installed.
