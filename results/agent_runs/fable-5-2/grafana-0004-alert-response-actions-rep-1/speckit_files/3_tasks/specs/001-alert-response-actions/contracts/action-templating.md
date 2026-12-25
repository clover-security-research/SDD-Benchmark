# Contract: Action Templating and Outbound Requests

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) R6, R7, R9

Covers FR-003, FR-004, FR-006 to FR-008, FR-019, FR-046: what an action author can write, and what the receiver of an HTTP action sees.

## Template language

Go templates with the same functions as notification templates, plus `toJson`.

## Template data

| Field | Content |
|---|---|
| `.Labels` | The alert instance's labels (map) |
| `.Annotations` | The instance's annotations (map) |
| `.Values` | Evaluation values by RefID (map of number) |
| `.Status` | `firing` or `resolved` |
| `.Rule.UID`, `.Rule.Title` | The rule |
| `.Inputs` | The run's resolved inputs (attachment values, defaults, and requester-supplied open inputs) |
| `.ExternalURL` | Grafana's root URL |
| `.Run.UID` | The run identifier |

Secure header values are not available to templates. A label, annotation or value that does not exist renders as empty. A required input without a value fails the run before anything is sent, with reason `missing_input:<name>`.

## Where template expressions may appear

| Part of the request | Allowed | Treatment of the rendered value |
|---|---|---|
| URL scheme, user-info, port | No | Saving is refused |
| URL host | Only when the action has no secure headers | Must be a host name of letters, digits, dots and hyphens; otherwise the run fails |
| URL path | Yes | Percent-encoded as one path segment; `/`, `?`, `#`, `@` cannot create structure; a value of `.` or `..` fails the run |
| URL query | Yes | Query-encoded |
| Header value | Yes | A value containing a line break fails the run |
| Secure header value | No | Stored as given, never templated |
| Body | Yes | Inserted as written; use `toJson` for structured bodies |
| Grafana API request path | Yes, as a whole path segment only | Percent-encoded as one segment; `.` and `..` fail the run |

The encoding is added by Grafana according to position. Authors do not call an escaping function for URLs.

After rendering, the URL is parsed again; if its scheme, host or port differ from what the saved template fixes, the run fails with reason `url_changed`.

Alert data and inputs are only ever data. Template syntax inside a label, annotation or input value is not evaluated.

## `toJson`

`{{ .Labels.host | toJson }}` renders the value as a JSON literal, with quotes and escaping, for example `"web-1"`. It accepts strings, numbers, booleans, maps and lists.

```text
{"extra_vars": {"host": {{ .Labels.host | toJson }}, "summary": {{ .Annotations.summary | toJson }}}}
```

`POST /actions/lint` and the editor warn when a body whose content type is JSON inserts `.Labels`, `.Annotations`, `.Values` or `.Inputs` without `toJson`.

## Requests sent by HTTP actions

| Aspect | Behaviour |
|---|---|
| Identification | `User-Agent: Grafana`; `X-Grafana-Action-Run-Id: <run uid>`, the same on every attempt; `X-Grafana-Action-Attempt: 1..3` |
| Timeout | The action's timeout (default 10 s, maximum 60 s) per attempt, covering connect, send and reading the answer |
| Success | Status is in the action's accepted codes (default any 2xx) |
| Retries | Automatic runs only: connection error or 5xx answer, up to two more attempts after about 2 s and about 10 s. Manual and test runs are not retried |
| Redirects | Followed up to `max_redirects` (default 3). Each hop is checked against the destination rules. Secure headers are sent only while scheme, host and port equal the configured ones |
| Destinations | Checked against the address actually connected to. Blocked by default: loopback, link-local (including instance-metadata addresses), unspecified. Operator lists in [configuration-and-permissions.md](./configuration-and-permissions.md). A blocked destination fails the run with reason `destination_blocked` |
| Response | Status, headers and the first 4 KiB of the body are kept; the rest is discarded |

Receivers should treat `X-Grafana-Action-Run-Id` as an idempotency key: a retry after a timeout may repeat a request that was already processed.

## Masking in run records

Applied before a record is stored, shown or logged:

- Values of the action's secure headers, and of `Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key`, and any header whose name contains `token`, `secret`, `password`, `apikey` or `api-key`, are replaced with `[REDACTED]` in request and response headers.
- Any occurrence of a secure header's value in the recorded URL, request body, response headers or response body is replaced with `[REDACTED]`.

**Copy as curl** produces a command from the masked record with `<REDACTED: header-name>` in place of masked values.

Secrets written anywhere other than a secure header, for example in the URL or body, are not masked. This is stated in the editor and the documentation.
