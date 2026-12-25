# Contract: Response Links

**Feature**: `001-alert-response-actions` | **Research**: [../research.md](../research.md) (R5) | **Data model**: [../data-model.md](../data-model.md)

A response link is a signed URL that opens a confirmation page for one operation on one alert instance. It is embedded in chat messages, email and webhook payloads (see [notification-payload.md](./notification-payload.md)).

## URL format

```text
{AppURL}/alerting/respond/{token}
```

- `AppURL` is the instance's configured external URL (`root_url`).
- `token` is `base64url(payload) "." base64url(signature)`, where `signature = HMAC-SHA256(subkey, payload_bytes)`.
- The subkey is derived with HKDF from the instance signing key (`pkg/services/signingkeys`) with info label `alerting.response-links.v1`.

**Payload** (JSON, canonical field order, no optional whitespace):

```json
{ "v": 1, "org": 1, "rule": "rule-1", "fp": "a1b2c3d4e5f60718", "op": "silence",
  "dur": "4h", "scope": "instance", "matchers": [], "comment": "", "iat": 1798000000 }
```

Operations `op` and their extra fields:

| `op` | Auth needed | Extra fields | Effect on POST `Confirm` |
|---|---|---|---|
| `acknowledge` | none | none | Records an acknowledgement on the instance timeline (FR-028) |
| `silence` | none | `dur` (default `1h`), `scope` (`instance` default, `rule`, `labels`), `matchers` (for `labels`) | Creates a silence under the **Alerting actions** identity (FR-027, FR-040) |
| `run` | Grafana login | `action`, `attachment` | Creates a manual run (approval may be required) |
| `approve` | Grafana login | `action`, `run` | Records an approval for a pending run (FR-018) |

`dur` accepts the duration forms used by silences (for example `1h`, `4h`, `24h`). Values outside the range supported by silences are refused at verification.

## Endpoints

| Method | Path | Auth | Behaviour |
|---|---|---|---|
| GET | `/alerting/respond/{token}` | none for `acknowledge` and `silence`; login for `run` and `approve` | Verifies the signature and renders the confirmation HTML page. **Never changes state** (FR-023) |
| POST | `/alerting/respond/{token}` | as above | Verifies the signature again, checks the form token, then performs the operation. Returns the outcome page |

**Confirmation page** (server-rendered HTML, `html/template`, all values escaped):

- Shows the operation in words (for example "Silence instance ingest-07 for 4 hours"), the rule title and the instance labels.
- Shows a **Confirm** button and a **Cancel** link. No state changes on this page.
- Carries a form token bound to the link, to prevent cross-site confirmation (CSRF).

**Outcome page** states:

| Outcome | Shown when | Status |
|---|---|---|
| Done | Confirmed and performed | 200 |
| Already done | Link already used for the same operation (for example silence already created by this link), or approval already counted (FR-018, US2.3) | 200, no new state |
| Refused: signature invalid | Signature altered or token malformed (FR-024, US2.4) | 403, no state change |
| Refused: rule deleted | Rule no longer exists (edge case) | 410 with message that the rule no longer exists |
| Refused: responses off | Org turned response buttons off (FR-030) | 403 with a clear message, no runs or silences created |
| Refused: not alerting | Instance no longer firing for a run request | 409 |
| Refused: expired | Pending run past its expiry (FR-017) | 410 |

## Security rules

- The signature covers org, rule, fingerprint, operation and every parameter. Changing any value invalidates the token (FR-024).
- Links are never valid for another org: the org in the payload is compared with the request org context.
- Tokens are not logged in full. Logs record the operation, rule UID and outcome only.
- Form tokens and cookies on the no-login path are scoped to the link and expire with the outcome page.
- Output is HTML-escaped by `html/template`. No user-supplied text is placed in an unescaped context. Chat display names and labels are escaped (`AGENTS.md`: XSS).
- POST requests are rate limited per token to protect against replay floods. A replayed confirmed token returns "Already done".

## Lifetime

- Links are valid as long as the rule exists (FR-025, spec Assumptions). Deleting the rule refuses the link.
- Turning response buttons off for the org refuses existing links (FR-030). Per-link revocation is out of scope.

## Metrics

- `grafana_alerting_response_link_uses_total{operation, outcome}` counts link views and confirmations (FR-043). Labels are bounded: operation is one of the four values, outcome is one of the outcome states above. No rule or fingerprint labels (`contribute/backend/instrumentation.md`).
