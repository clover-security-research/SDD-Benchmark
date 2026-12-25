# Contract: Response Links

Shared by Grafana, which verifies links, and `github.com/grafana/alerting`, which builds them. Both sides must pass the same test vectors, kept in `pkg/services/ngalert/actions/links/testdata/vectors.json` and copied into the library.

## Annotation

Grafana adds the private annotation `__alert_response_ref__` to Grafana-managed alerts while the feature and the organization's links are on. Value: JSON.

| Field | Type | Meaning |
|---|---|---|
| `v` | int | `1` |
| `org` | int | Organization ID |
| `rule` | string | Rule UID |
| `inst` | string | Instance key |
| `start` | int | Start of the firing state, Unix seconds |
| `day` | int | Issue day: Unix time divided by 86400 |
| `ttl` | int | Link lifetime in seconds |
| `key` | string | Alert key, base64url |
| `buttons` | bool | True when the rule has at least one attachment |
| `runs` | list | Manual actions: `uid`, `name` |

It is omitted for resolved alerts. The value changes at most once a day, so repeated sends are stable. A reader must ignore an annotation with an unknown `v`.

Alerts do not get the annotation yet, because the current library would send it to other systems. See [alerting-library.md](./alerting-library.md#removing-the-annotation).

This annotation is a credential. Remove it wherever alerts leave Grafana for anything other than its own Alertmanager.

## Link

```text
<root_url>/alerting/respond#t=<payload>.<signature>
```

- `payload`: base64url, without padding, of a UTF-8 JSON object.
- `signature`: base64url, without padding, of `HMAC-SHA256(alertKey, "grafana-response-link/v1\n" || payload)`, computed over the encoded payload. Neither side needs canonical JSON.

`alertKey = HMAC-SHA256(orgLinkKey, "grafana-response-ref/v1\n" || org || "\n" || rule || "\n" || inst || "\n" || day)`, with integers in decimal.

| Field | For | Meaning |
|---|---|---|
| `v`, `org`, `rule`, `inst`, `start`, `day` | all | From the annotation |
| `op` | all | `ack`, `silence` or `run` |
| `exp` | all | Expiry, Unix seconds |
| `dur` | `silence` | Seconds |
| `scope` | `silence` | `instance`, `rule` or `labels` |
| `m` | `silence` | List of `[name, value]` pairs: the exact matchers, for every scope |
| `c` | `silence` | Optional comment, up to 500 characters |
| `act` | `run` | Action UID |

Matchers are always listed in full, so the confirmation page shows exactly what is signed.

## Building matchers

| Scope | Matchers |
|---|---|
| `instance` | The rule UID, and every label except private (`__…__`) labels, `alertname` and `grafana_folder`. This matches `generateSilenceURL` in the library |
| `rule` | The rule UID |
| `labels` | The requested labels. The rule UID is **not** added |

For `labels`, the `matchers` parameter is a comma-separated list of label names (`region,cluster`, recommended) or `name=value` pairs, with optional double quotes around values. No link is produced if:
- a named label is missing or empty on the alert;
- a `name=value` pair does not equal the alert's own label, which also catches a value containing `,` that would add matchers;
- another operator (`!=`, `=~`, `!~`) is used;
- there are no matchers.

## `responseLink`

```gotemplate
{{ range .Alerts.Firing }}
  {{ responseLink . "silence" "duration" "8h" "scope" "labels" "matchers" "region" }}
{{ end }}
```

`responseLink <alert> <operation> [<name> <value>]…`

- Operation: `acknowledge` or `silence`. Names: `duration` (default `1h`, maximum `7d`), `scope` (default `instance`), `matchers`, `comment`.
- Returns the URL, or an empty string when no safe link can be made (including resolved alerts and alerts without the annotation). The rest of the notification is still delivered, and the reason is logged without the link.
- An unknown operation or parameter is a template error, so preview and save report it.
- In preview, returns `<root_url>/alerting/respond#sample`. The page explains that it is a sample.

## Verification

`describe` and `confirm` apply the same checks, in this order:

1. Size at most 8 KiB, and two parts.
2. Payload decodes strictly: no unknown, duplicate or missing fields, and only fields allowed for `op`.
3. Signature matches, in constant time. Unknown organizations are checked against a dummy key.
4. Limits: `dur` 1 minute to 7 days; `exp` no later than the end of the issue day plus one day plus the configured lifetime; matchers valid for the scope, all exact, at least one non-empty.
5. `exp` is in the future.
6. Feature on, links on for the organization, rule exists.
7. For `silence`: the matchers cover the alert of the link. With scope `labels`, every matcher equals a label of the alert, as notifications show it. With scope `instance`, no label of the alert is missing. If the alert no longer exists, scope `labels` answers `linkExpired`, because there is nothing to compare with.
8. For `run`: logged in, and all checks of `POST /runs`.

| Failure | Response |
|---|---|
| Checks 1 to 4 | `400`, `invalidLink`. The same message for every cause, and nothing about the organization, rule or instance |
| Expired | `410`, `linkExpired`, with a link to the alert in Grafana |
| Links or feature off | `403`, `linksDisabled` |
| Rule deleted | `410`, `ruleDeleted` |
| `run` without login | `401`, `loginRequired`. The description shows nothing about the alert |
| Too many attempts | `429` |

Repeating a confirmation that still applies changes nothing and does not count. Other authentic links count toward the shared per-source and per-organization limits. Failed attempts are limited per replica in memory, never cause a database write, and never block an authentic link from the same address (see [research R15](../research.md#r15-rate-limits)).

## Results of `confirm`

| `result` | Meaning |
|---|---|
| `acknowledged` | Recorded |
| `already_acknowledged` | Already recorded for this episode, with who and when |
| `silenced` | Created, with end time |
| `already_silenced` | The earlier silence is still active, with its end time |
| `run_created` | With the run, to follow on the page |

## Page

Route `/alerting/respond`, registered with `reqNoAuth` before `/alerting/*` in `pkg/api/api.go`.

1. `app.ts` moves the token from the fragment to memory and removes it from the address bar **before** `initEchoSrv()`.
2. The page calls `describe` and shows alert name, effect, matchers and duration, with one confirm button.
3. Nothing changes until the button is pressed. There is no automatic submission.
4. For `run` without login, the token is kept in `sessionStorage` while the person logs in, then removed.
5. The page has no external links or resources that would receive the URL, and sets `Referrer-Policy: no-referrer`.
