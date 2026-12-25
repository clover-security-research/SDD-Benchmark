# Contract: Response Links

**Owner**: `pkg/services/ngalert/responseactions/links/` | **Feature**: [../spec.md](../spec.md) | **Research**: [R-07](../research.md#r-07-response-link-signing-and-confirmation-flow)

A response link is a signed, self-describing reference to one operation on one alert instance. Links are shown in chat and email and must work without a Grafana session for Acknowledge and Silence (FR-029). Links are not stored; their integrity comes from the signature (spec Key Entities).

## URL format

```text
<link_base_url>/alerting/response/<token>
```

- `link_base_url` is the instance setting `[unified_alerting.response_actions] link_base_url`. When empty, the Grafana external address is used.
- `<token>` is `base64url(payload) "." base64url(signature)`, using unpadded base64url.

## Payload

Canonical JSON with keys in this order (the signature is computed over these exact bytes):

| Key | Type | Required | Meaning |
| -------- | ------ | -------- | ------- |
| `v` | integer | yes | Format version. `1`. |
| `org` | integer | yes | Organisation ID. |
| `rule` | string | yes | Rule UID. |
| `inst` | string | yes | Alert instance label fingerprint. |
| `op` | string | yes | `ack`, `silence`, `run` or `approve`. |
| `params` | object | depends on `op` | See operation parameters below. |
| `iat` | integer | yes | Issue time (Unix seconds). For auditing only. |

## Signature

```text
key       = HMAC-SHA256(key = [security] secret_key, message = "alerting-response-links/v1")
signature = HMAC-SHA256(key = key, message = payload_bytes)
```

- Verification recomputes the signature and compares with `hmac.Equal`.
- Any change to org, rule, instance, operation or parameters changes the signature, so the link is refused (FR-030).
- Rotating `[security] secret_key` invalidates all existing links. The links are then refused, which is the outcome the spec expects for a key change.

## Operation parameters

| Operation | `params` | Defaults and limits |
| --------- | -------- | ------------------- |
| `ack` | `comment` (optional string, max 500 characters) | None. |
| `silence` | `duration` (Go duration string such as `1h`, `4h`, `24h`), `scope` (`instance`, `rule` or `labels`), `matchers` (required when `scope = labels`), `comment` (optional) | Duration missing: **1h** (FR-034, spec edge case). Duration zero, negative or unparseable: refused with a message. Scope missing: `instance`. |
| `run` | `attachmentUID` | Requires Grafana login to confirm (FR-029). |
| `approve` | `runUID`, `decision` (`approve` or `reject`) | Requires Grafana login to confirm (FR-025). |

Silence scopes (FR-034):
- `instance`: matchers equal the alert instance's labels. This is the default.
- `rule`: matches the rule's identifier label.
- `labels`: the matchers given in the link.

## Routes

| Method and path | Auth | Behaviour |
| ---------------------------------- | ---- | --------- |
| `GET /alerting/response/{token}` | none | Verifies the signature, org, rule, instance and organisation switch. Renders a confirmation page describing the operation. **Changes no state** (FR-031). |
| `POST /alerting/response/{token}` | none for `ack` and `silence`; login for `run` and `approve` | Verifies again, then performs the operation. |

Route rules:
- `run` and `approve` links, when not logged in, redirect to login and return to the same token. After login, the POST is shown as a confirmation on the run page (FR-029).
- Verification failure returns a generic 404 page that does not say which check failed. This avoids telling a caller whether a rule exists.
- Organisation switch off returns 403 with "Response buttons are turned off for this organisation." (FR-038, SC-009). The check reads the current value on every request.
- Rule deleted returns 404 (spec edge case).
- A link for an alert instance that has resolved still works. Silence creates the matchers; acknowledgement is recorded against the instance reference (spec edge case).

## Confirmation result

After a successful POST, the page shows the result and the actor:
- Silence: "Silenced for {duration} by {actor}." with the silence's end time.
- Acknowledge: "Acknowledged by {actor}."
- Actor is the Grafana user's name, or the chat display name for chat-initiated links (FR-035). It is shown as provided by the chat platform.

Each use is recorded on the alert instance timeline with the actor (FR-033, FR-035) and counted in `link_uses_total` (R-14).

## Security properties

- All values rendered into the page go through `html/template` escaping. Labels from alerts are untrusted input.
- Tokens are not logged in full. Logs show the operation, org, rule and instance fingerprint.
- The POST confirms the operation the signed token contains. The form carries only the token, so a page cannot change the operation.
- Replay of a silence or acknowledgement is accepted while the rule exists (spec Assumptions, "Chat link lifetime"). Run and approve always require login.
