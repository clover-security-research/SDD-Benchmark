# Notification response link contract

## Issuance

For each authoritative Grafana-managed instance, Slack bot and incoming webhook, Teams and default HTML email render Acknowledge, Silence 1h, Silence 4h, Silence 24h and one named Run link per manual attachment. Webhook alert entries expose the equivalent `responseLinks` map with `acknowledge`, `silence1h`, `silence4h`, `silence24h` and `run:<attachmentUid>` keys. Keep grouped results tied to their individual alert entries. Use trusted evaluation context and verify it against the Grafana instance before issuing. Omit links where rollout, instance or org settings disallow them.

Notification templates call `responseLink` with the current alert, operation and optional structured arguments for duration, scope, matchers, comment or manual attachment UID. Return the signed URL or an empty string when unavailable. Reject invalid arguments during template rendering. Template preview uses a sample-only link purpose.

A silence defaults to one hour and instance scope. Scope `instance` uses the instance labels plus the issuing rule UID equality matcher, `rule` uses that UID matcher, and `labels` combines supplied valid matchers with the mandatory UID equality. Reject reserved matcher overrides. Use existing silence validation and quotas. Persist absolute start and end on first confirmation so retries preserve duration.

## Confirmation

- `GET /alerting/response/{token}` displays a read-only summary and confirmation control. Previews, crawlers and repeated opens leave state untouched. Suppress caching and referrer leakage, avoid third-party content on the page, and exclude token paths from request logs.
- `POST /alerting/response/{token}` requires explicit same-origin form confirmation with CSRF protection. Validate the purpose, expiry and immutable operation record and recheck current org policy and referenced rule, instance and attachment. Ignore replacement parameters from the request. Altered, expired, disabled or inaccessible links yield a generic refusal.
- Acknowledge and Silence allow anonymous confirmation. Acknowledge records a timeline event. Use an anonymous actor by default, and use chat identity or update the Slack thread only when the trusted Slack integration verifies the identity and can post there. For silence, the active Alertmanager must support idempotent create by stable issuance identity and lookup of the existing result before retries.
- Run, Approve and Reject require login via a safe return to the confirmation page. The management API's operation-specific permissions apply independently of token validity. Notify configured Slack or Teams destinations when a run first enters Pending approval, with a run summary and signed decision links expiring at the run deadline. Use a durable outbox keyed by run and destination for notice delivery.
- Confirmation returns the recorded result on repeated use, subject to live validation. Decision repeats by the same approver yield “Already approved by you” across channels, including after quorum. Sample-purpose URLs display examples and cannot mutate live state.
