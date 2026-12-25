# Proposed interfaces

## Provider ingress

Mount POST /hooks/email/ses and /hooks/email/mailgun before generic body parsing. Only the configured adapter is active. Bound request sizes and validate schemas. Return 403 for invalid proof or destination, 400 for malformed input, 503 for temporary persistence failures and 200 for durable acceptance, duplicate or silent policy drop. Never return page or account information.

- SES accepts signed SNS SubscriptionConfirmation and Notification envelopes. Require configured regional topic ARN and matching official HTTPS certificate and confirmation origins and paths before network use. Verify signature before confirmation and bind token to topic. Accept SES receipt recipients, verdicts, mail.messageId and base64 content through 150 KB or approved regional bucket/key references.
- Mailgun accepts stored-route form fields timestamp, token, signature, recipient and message-url. Verify HMAC-SHA256 over timestamp plus token with constant-time comparison, reject future timestamps beyond clock tolerance and age over 24 hours. Bind retries to the original payload digest by token. Fetch raw MIME only from configured regional storage paths or explicitly approved relay mappings. Require authenticated envelope metadata from storage or a trusted relay because the signature alone does not cover form fields.
- Pin each service to its own credentials and allowed scheme, host, port, path and resolved network. Reject userinfo, redirects and unapproved addresses before retrieval. Apply equivalent checks to image downloads with separate explicit private-source grants and no provider credentials.
- Process each delivered recipient independently. Reserve reply+ exclusively for thread tokens. Match issued base address literally before optional +URLID or +slug ending in a ten-character URL ID. Reject malformed suffixes. Never route by display To or Cc.

## Authenticated Koa RPC

Use POST /api/ with validated JSON, standard data envelopes and Outline errors. Resolve collectionId to canonical UUID. Derive team and actor from session. Reauthorize every request.

| Method | Input | Result and policy |
|---|---|---|
| teams.update | email intake preference | Admin only, expose effective availability through team presenter |
| collectionEmails.info | collectionId | Reader gets active address or null |
| collectionEmails.enable / regenerate / disable | collectionId | Manager or workspace admin gets current address or null after disable |
| collectionEmails.list | collectionId, cursor, limit | Same managers get newest first, bounded cursor pagination |

List rows include received time, sender, subject, checks, omissions, reason and outcome. Map received to Processing, filed to Filed, appended to Added to page, dropped to Unknown sender, Address turned off or Access denied as applicable, and failed to Failed. Include other drops with safe reasons. Return page title and link only after current read authorization. Hide discovery while unavailable and invalidate cached data on policy or generation changes.

GET /api/emailFiles.download?id=UUID serves original, file or safe image bytes after authenticated document read checks. Return indistinguishable missing/denied responses, private no-store, nosniff and attachment disposition for originals and unsafe formats. Apply identical checks to ranges and thumbnails. No direct storage URL.

## Mail and responsive UI

Settings → Features exposes the admin switch. Collection ⋯ → Email to collection contains management and Recent messages. Readers see Copy email address and Overview footer “Send email to this collection” with eligibility help and copy feedback. Provide keyboard access, labeled controls and mobile layouts. Render “Sent by <sender> via email” and View original message per contribution. Mark email activity and show acting identity separately.

Comment creation, replies and mentions share reply+<thread-token>@<inbound-domain> across recipients. Preserve existing conversation headers. Filing confirmations contain current title and canonical link, plus the immediately preceding paragraph for appends when still readable. No confirmation for replies or drops.
