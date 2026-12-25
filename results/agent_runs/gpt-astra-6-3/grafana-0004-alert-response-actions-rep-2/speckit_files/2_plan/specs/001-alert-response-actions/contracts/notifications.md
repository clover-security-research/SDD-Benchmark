# Notification and confirmation contract

For each unambiguous attached Grafana alert render Acknowledge, Silence 1h, 4h, 24h and Run for each manual action in Slack webhook and token messages, Teams and HTML email. Label groups with rule and distinguishing labels. Webhook alerts each carry a responseLinks object mapping acknowledge, silence_1h, silence_4h, silence_24h and run_{actionUid} to absolute URLs. Omit unavailable offers. Never fall back to a group target.

Register responseLink in all notification template contexts. Proposed positional signature is alert, operation, duration, scope, matchers, comment with trailing options optional. Use run_{actionUid} for manual runs. For example:

```gotemplate
{{ range .Alerts }}{{ responseLink . "silence" "8h" "labels" "region=\"west\"" "Maintenance" }}{{ end }}
```

Use Alertmanager matcher parsing. Reject invalid or empty selectors, selectors matching all empty labels, nonpositive durations and irrelevant parameters. Default silence to 1h with exact instance labels. Rule scope requires the exact rule UID label. Labels scope uses only supplied matchers. Preview returns illustrative inert URLs and stores no capabilities.

- GET /alerting/response/{token} reads the [offer](../data-model.md) and displays target, operation, scope, matchers, comment and duration. No mutations on GET, HEAD, preview or login redirect. Use no-store, no-referrer and redact tokens in access logs. Reject additional target parameters.
- POST /api/alerting/response/{token}/confirm accepts only a confirmation ID and same-origin form proof bound to the offer. Recheck organization controls, buttons, rule incarnation and offered binding even after page load. Return 400 on tampering, 410 on withdrawn offers and 403 when disabled. Preserve across episodes. Never resolve ambiguous targets. A new explicit confirmation can reuse a still-valid offer.
- Anonymous acknowledgement appends timeline evidence. Anonymous silence uses the org identity and returns scope, duration and actor. Reply in the original Slack thread when supported, without repeating a silence if the reply fails. Use authenticated identity when available, label unverified chat names and otherwise show “link responder”.
- Run requires login with local return path, matching organization and the [manual checks](api.md). Show proposed inputs and confirm explicitly. Pending runs send configured Slack/Teams Approve and Reject links bound to run and choice. Login, review and explicit POST are mandatory. Decision links enforce current approver rights and deadline. Show outcome and link to authorized detail. Disabling buttons suppresses new offers and prevents old confirmations, including decisions via links. In-app review remains available.
