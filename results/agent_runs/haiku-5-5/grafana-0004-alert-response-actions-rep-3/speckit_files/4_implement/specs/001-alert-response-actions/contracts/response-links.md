# Contract: Response Links

Covers FR-016 to FR-021, FR-025, Story 1 and the response-link edge cases. Shared by notifications, the webhook payload (see [notifications-and-webhook.md](./notifications-and-webhook.md)), and the confirmation endpoints in [response-actions-api.md](./response-actions-api.md).

## Link format

```text
{root_url}/alerting/response/{operation}?p={payload}&s={signature}
```

- `root_url`: the Grafana external URL (`[server] root_url`).
- `operation`: one of `acknowledge`, `silence`, `run`, `approve`.
- `p`: base64url-encoded canonical JSON of the parameters (see below). Stable key order.
- `s`: base64url-encoded HMAC-SHA256 over the exact bytes of `p`, using the signing key derived from `security.secret_key` with the purpose label `alerting.response-links.v1`.

### Parameters (canonical JSON in `p`)

| Field | Required | Applies to | Description |
|-------|----------|------------|-------------|
| `v` | yes | all | Link format version. `1`. |
| `op` | yes | all | The operation (`acknowledge`, `silence`, `run` or `approve`). Signed with the other fields, so a link cannot be replayed under another operation's path. Added during implementation; see research.md, Implementation decisions. |
| `org` | yes | all | Organisation ID. |
| `rule` | yes | all | Alert rule UID. |
| `instance` | yes | acknowledge, silence, run, approve | Hash of the instance labels (research.md Decision 6). |
| `episode` | yes | acknowledge, silence, run | `fired_at` of the instance episode (ms). Makes an acknowledgement idempotent per episode. |
| `duration` | silence only | silence | Duration string, `1h`, `4h`, `24h`, or any Go duration up to the org limit. Default `1h` when omitted from a template (User Story 7 scenario 2). |
| `scope` | silence only | silence | `instance` (default), `rule`, or `labels` (FR-021). |
| `matchers` | silence with `scope=labels` | silence | Explicit label matchers. Without them the silence matches the instance labels. |
| `comment` | optional | silence | Shown on the silence. |
| `action` | run only | run | Action UID. |
| `attachment` | run only | run | Attachment UID. |
| `run` | approve only | approve | Run UID. |

Unknown fields are a verification error. Signature verification happens before any field is read for behaviour.

## Operations and state effects

| Operation | Method on server | Without a Grafana login | Effect on POST Confirm |
|-----------|------------------|-------------------------|------------------------|
| `acknowledge` | GET shows the page; POST records | Yes | Writes `alert_response_ack` and a timeline annotation (FR-022). |
| `silence` | GET shows the page; POST creates a silence | Yes | Creates a silence via `SilenceService` with the chosen scope and duration (FR-021). |
| `run` | GET redirects into Grafana; the run is requested after confirmation | No (login required, FR-017) | Creates a `run` with trigger `link` and state `queued` or `pending_approval`. |
| `approve` | GET redirects into Grafana | No (login required, FR-017) | Records an approval for the run (FR-012, FR-014). |

## Required behaviour

1. **GET never changes state** (FR-019, Story 1 scenario 5). A GET renders what will happen: operation, alert name, instance labels, duration, scope, and the expected effect. Link previews from chat applications perform GET requests only.
2. **POST requires the same signature** (FR-018). A POST with a changed `p` or `s` is refused with HTTP 400 and no state change.
3. **Rule missing**: the page says the alert no longer exists and changes nothing (edge case).
4. **Rule edited but still present**: the link continues to work against the current rule and instance identity (edge case).
5. **Organisation has disabled buttons** (FR-025): GET and POST return a clear "response buttons are disabled" message and change nothing. Existing messages keep their links.
6. **Silence link with `scope=rule` on a rule without instance labels** applies to the whole rule (edge case).
7. **Silence expiry**: the silence follows normal silence behaviour (Story 1 scenario 6). No additional state.
8. **Double press**: Acknowledge and Approve are idempotent and return "Already approved by you" or "Already acknowledged", never an error (FR-014, SC-005).

## Errors

| Condition | HTTP status | Body message (user-facing) |
|-----------|-------------|----------------------------|
| Signature invalid or payload malformed | 400 | "This link is not valid. Nothing was changed." |
| Organisation disabled buttons | 403 | "Response buttons are disabled for this organisation. Nothing was changed." |
| Rule no longer exists | 404 | "The alert for this link no longer exists. Nothing was changed." |
| Run expired (approve) | 409 | "This run expired and was not executed." |
| Action deleted after run requested | 409 | "The action for this run was deleted. The run was not executed." |

Messages are plain text in the page. They never echo payload content unescaped (XSS, AGENTS.md Principles).

## Metrics

`grafana_alerting_response_link_uses_total{operation}` (FR-049). Incremented on a successful POST, and optionally on refusals with a separate `result` label, to keep cardinality low.
