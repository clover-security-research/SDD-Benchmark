# Security Review Notes: Alert Response Actions

Prepared for task T118. Two reviews by people are still needed before the preview: **Security** for `pkg/services/ngalert/actions/links/` and `outbound/`, and **Access Control** for `builtin/` and `pkg/services/authn/clients/alerting_actions.go`. An independent automated review of the code came first. Its findings are listed here with what was done.

## Entry points

| Entry point | Who can reach it | Protection |
|---|---|---|
| `POST /links/describe`, `/links/confirm` | Anyone, without a login | HMAC per alert, limits checked after the signature, one answer for all invalid links ([R7](./research.md#r7-signing-links-without-sharing-grafanas-secret)) |
| Requests to other systems | Editors, through an action | Address check at connect time and for every redirect ([R10](./research.md#r10-outbound-requests-and-ssrf)) |
| Requests to Grafana's own API | Org admins, through an action | Identity in memory with only the granted permissions, and an allow list of paths ([R9](./research.md#r9-identity-for-grafana-actions)) |
| Approvals | People with `alert.actions:approve` and an interactive session | One vote per person, under a row lock |

## Findings and results

| # | Severity | Finding | Result |
|---|---|---|---|
| 1 | High | The Alertmanager contact point forwards all annotations, including the signing key | The annotation is not added until the library removes it ([contract](./contracts/alerting-library.md#removing-the-annotation)) |
| 2 | Medium | The key of one alert could sign a silence for unrelated labels | Matchers are compared with the labels of the alert |
| 3 | Medium | Invalid links with a forged source address blocked valid links from that address | Failures only limit invalid links |
| 4 | Medium | Permissions that read secrets or make data public could be granted | Denied, with their paths and `decrypt` |
| 5 | Low to medium | Nested `range` blocks could keep a CPU busy for hours | One limit for all repetitions in a template |
| 6 | Low to medium | One valid link could use up the organization's limit and add rows without end | Repeated confirmations do not count, and nothing is written once the organization's limit is reached |
| 7 | Low | A repeated JSON name got past the check for attached actions | Repeated names are refused |
| 8 | Low | `/api/search` answered without any granted permission. A test found the same for `/api/dashboards/tags` and `/api/playlists` | Allow list of paths |
| 9 | Low | Secrets survived turning off certificate verification | They must be entered again |
| 10 | Low | The response time told which organizations exist | Decrypted keys are cached |
| 11 | Low | The metadata block covered one IPv6 address of AWS | The whole range is blocked |

## Known limits

- With an HTTP proxy, the proxy decides where a connection ends. Operators must restrict the proxy as well.
- Private address ranges are reachable by default. Grafana Cloud must deny them.
- Without a reverse proxy that overwrites `X-Real-IP` and `X-Forwarded-For`, callers can make up their source address. The limit per organization still holds.
- Someone with the key of an alert can silence that alert, its rule, and all alerts that share one of its labels.

## Questions for the reviewers

1. Security: are a key per alert and day, and a link lifetime of 30 days, acceptable for channels with many readers?
2. Security: should a silence through a link need at least one label besides `alertname`?
3. Access Control: is an access policy identity without token claims the right type for requests in memory?
4. Access Control: is the allow list of paths complete enough for the preview, and does every route below it check permissions?
