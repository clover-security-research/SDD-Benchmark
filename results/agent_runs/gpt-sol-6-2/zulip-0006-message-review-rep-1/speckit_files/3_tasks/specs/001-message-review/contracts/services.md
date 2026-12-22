# External contracts — Message Review

## Classifier

An administrator selects a deployment-approved destination by identifier. The operator maps the identifier to a fixed endpoint and optional credentials. Hosted deployments allow only explicitly approved external services. Self-hosted operators may explicitly authorize an internal service. Use `zerver/lib/outgoing_http.py` policy and production proxy controls, forbid redirects and prevent destination selection from changing the permitted network scope.

Send JSON by POST with `held_ref`, `revision`, organization and channel identifiers, topic, raw message text, sender identifier, sender role, account age in whole days and attachment names/sizes. Exclude file bodies, upload URLs and credentials from the request body. Accept bounded JSON with `verdict` equal to `approve`, `reject` or `review`, and optional plain-text `reason`. Treat malformed responses and non-success HTTP as errors. Escape and bound displayed diagnostics and keep them out of general logs.

Serialize dispatch identity by revision, destination configuration and attempt. Use durable due work and a total 10-second deadline. Retry connection errors and HTTP 5xx once after 30 seconds while the item, version and destination remain current. Other failures leave human review available. In-flight responses apply only to the expected pending revision and approved destination. Obsolete work has no decision effect. The administrator's test uses synthetic content, displays status when available and elapsed time, caps safe diagnostics at 2,000 characters, and creates no held item.

## Email and mobile push

For currently eligible reviewers with opt-in settings, send a digest for unclaimed items in their channels, with channel, topic, sender and current content at dispatch. Include Approve, Reject, Open and eligible Approve & trust links. Push carries counts and channel names only and opens the authenticated queue. Persist a per-reviewer/type dispatch reservation allowing at most one notification in any 10-minute period. Recheck authorization and waiting state when sending.

Send one waiting email with View and Withdraw when the sender was offline at submission and remained offline for 15 minutes, based on intervening recorded activity and a presence check at dispatch. Require a still-pending item.

Use independent opaque bearer links per item, recipient, revision and action. Expire links at the earlier of seven days from issuance or the pending item's original expiry. GET shows an authorized view or confirmation without mutating state. Explicit confirmation uses CSRF-protected POST and rechecks token scope, recipient eligibility, revision, claim and lifecycle under lock. Switching actions requires a separate grant. A stale action prompts the user to obtain a current authorized view. A valid link for a terminal item yields status only and exposes no content or controls. Deactivated recipients lose authorization. Signed-out review views use private no-store responses and no-referrer policy, avoid third-party resources and token logging, and check scoped media access on every fetch. Attribute email decisions to the review team in sender-facing status and record the recipient and email source in audit metadata.
