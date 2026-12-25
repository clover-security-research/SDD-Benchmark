# Contract: Admission Hook

## Request from Jenkins

`POST <hook URL>`, `Content-Type: application/json`, `User-Agent` as other Jenkins requests, and `X-Jenkins-Pool-Secret: <secret>` when set.

The body holds the recognized enrollment fields as sent, plus:

```json
{ "pool": "helix-gpu", "tokenNote": "nightly", "hostname": "gpu-3", "labels": ["cuda12"] }
```

The token value is never included. **Test hook** sends a sample with `"test": true`, `"hostname": "jenkins-test-enrollment"` and an empty `tokenNote`. A machine cannot set `pool`, `tokenNote` or `test`.

## Expected answer

`200` with:

```json
{ "allow": true, "reason": "optional text", "labels": ["rack-b4"] }
```

- `allow`: required boolean.
- `reason`: optional string, returned to the machine on refusal.
- `labels`: optional strings; filtered by the permitted labels.
- Unknown fields are ignored.

| Answer | Outcome |
|---|---|
| Valid, `allow: true` | Continue |
| Valid, `allow: false` | 403, whatever the unreachable setting |
| Timeout, connection or TLS failure, blocked destination, status other than 200, bad redirect, invalid or oversized answer | *Unreachable*: 503 if set to refuse; continue without hook labels if set to allow |

Total time limit: 10 seconds, including DNS and redirects.

## Destination rules

Checked for the first request and every redirect:

1. Scheme, host and port equal an entry in the pool's permitted destinations. Default ports are 80 and 443; host ignores case.
2. No resolved address is loopback, link-local, cloud metadata or otherwise blocked (research R11). The connection goes to the checked address. Through a proxy, only literal addresses can be checked.
3. HTTPS never redirects to HTTP.

At most 5 redirects; method and body are kept; the secret goes only to the configured scheme, host and port. A refused destination receives no request, and the reason appears to maintainers in Activity and in the test result.

## Test hook result

Shows final status, headers, elapsed time and up to 2 KB of body as plain text, or the reason no request was sent. The secret is redacted. Creates no agent and uses no token. One test at a time per pool; it runs on the hook executor.
