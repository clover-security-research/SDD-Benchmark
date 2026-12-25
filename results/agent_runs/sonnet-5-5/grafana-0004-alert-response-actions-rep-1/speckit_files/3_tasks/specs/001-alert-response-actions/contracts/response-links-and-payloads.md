# Contract: Response links, template function and webhook payload

## Public endpoints (no login; toggle-gated; `Cache-Control: no-store`)
- `GET /alerting/response/{token}` renders a confirmation page showing the operation, scope, matchers, duration and alert. It has no side effects, even for link pre-fetchers, and includes a CSRF token.
- `POST /alerting/response/{token}/confirm` form: `csrf`, optional `actor_name`. Creates the silence or acknowledgement. Returns an HTML result page. Rate limited.
- Responses: 400 invalid or tampered, 410 expired or rule deleted, 403 disabled for the org, 429 rate limited, 404 toggle off. Operations other than `acknowledge` and `silence` return 400 from these endpoints. `run` and `approve` tokens are rejected here and are only used as login-required UI deep links: `/alerting/response-actions/runs/{uid}` and `/alerting/response/run/{token}`.

## Token
`base64url(payload).base64url(HMAC-SHA256)`. Payload fields: `v, org, rule_uid, fp (instance fingerprint), op (acknowledge|silence|run|approve), scope (instance|rule|labels), matchers, duration, comment, action_uid?, run_uid?, exp, nonce`. Every field that determines the effect is covered by the HMAC.

## Template function
`responseLink "<op>" "key=value" …`. Supported: `scope`, `matchers` (`a=b,c=~d`), `duration` (≤ cap, default 1h), `comment`. Invalid arguments make the template fail with a clear error. The template preview renders sample links.

## Webhook payload addition
```json
"responseLinks": {
  "acknowledge": "https://grafana.example/alerting/response/<token>",
  "silence_1h": "…", "silence_4h": "…", "silence_24h": "…",
  "run_<actionUid>": "…"
}
```
The field is omitted when the rule has no attachments, the toggle is off, or response buttons are disabled for the org.

## Chat and email
Slack (bot token and incoming webhook), Teams and email render the same links as link buttons: Acknowledge, Silence 1h/4h/24h, and "Run: <action name>" per manual action.
