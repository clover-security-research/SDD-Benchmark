# Provider delivery contract

Proposed HTTPS POST routes accept only the selected adapter. Apply rate and streaming byte limits before parsing. Return 400 for malformed envelopes, 403 for invalid proof, 413 for excess transport size and 503 for temporary persistence failure. Return identical empty 200 for durable acceptance, duplicates and authenticated unknown routes. Never wait for publication.

## /hooks/inbound/ses

Accept SNS Notification and SubscriptionConfirmation envelopes. Verify canonical SNS signature, signing certificate chain and regional SNS origin against configured topic ARNs, account, partition and permitted primary/failover regions. Support aws, aws-us-gov and aws-cn with matching DNS suffixes. Confirm only verified subscriptions using topic and token through the regional SNS API. Ignore supplied confirmation links. Permit explicit isolated development endpoints only in local mode.

Read SES receipt recipients, mail.messageId and receipt verdicts. Accept base64 content through 150 KB decoded (150 KiB assumed), otherwise retrieve the signed receipt’s S3 bucket/key restricted to configured region, bucket and prefix with scoped read credentials. Preserve raw MIME exactly.

## /hooks/inbound/mailgun

Accept multipart or form fields timestamp, token, signature, recipient and body-mime or storage retrieval reference. Verify HMAC-SHA256 over timestamp concatenated with token using the signing key and constant-time comparison. Require age 0 through 86,400 seconds inclusive. Bind accepted token to payload digest for the validity window, acknowledge identical retries and reject changed replays. Require a trusted ingress boundary as described in research. Use provider verdict metadata only. Missing checks display as unreported.

## Retrieval

Allow configured US/EU Mailgun storage origins and account paths or an explicitly mapped compatible relay and private object store such as MinIO. Scope credentials per origin. Reject redirects for credentialed requests. For linked images use an anonymous fetcher with validated HTTPS or HTTP destinations, pinned resolved addresses and fresh checks at every redirect. Deny private and special networks except exact operator-approved image hosts and networks. Never allow metadata endpoints. Enforce timeouts, MIME part count, decoded byte and aggregate image budgets during reads. Replace unavailable images with placeholders. Include files at the workspace limit, skip larger ones with warnings and fail atomically if the original exceeds storage limits.
