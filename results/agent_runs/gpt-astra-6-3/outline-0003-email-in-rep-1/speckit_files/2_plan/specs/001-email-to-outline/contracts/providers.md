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
