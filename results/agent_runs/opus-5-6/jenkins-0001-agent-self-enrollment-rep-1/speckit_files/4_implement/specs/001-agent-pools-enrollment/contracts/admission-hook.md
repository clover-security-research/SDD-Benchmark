# Contract: Admission hook

Jenkins calls the pool's hook once per enrollment, after token, name and ceiling checks and before anything is saved.

## Request

```http
POST <configured URL>
Content-Type: application/json
X-Jenkins-Pool-Secret: <shared secret, if configured>
```

The body is the enrollment request plus two fields that always override same-named input:

```json
{
  "name": "build-17",
  "labels": ["cuda12"],
  "facts": {"image": "gpu-2026-12"},
  "pool": "helix-gpu",
  "tokenNote": "launch template"
}
```

`name` is the final, normalised agent name. **Test hook** sends sample values plus `"test": true`; the machine cannot set `test`. The enrollment token and connection secret are never sent.

## Answer

```json
{"allow": true, "labels": ["rack-b4"]}
```
```json
{"allow": false, "reason": "Unknown asset"}
```

`allow` must be a JSON boolean. `labels` (≤ 100) and `reason` are optional. Labels are filtered by the pool's allowed labels.

## Outcomes

| Answer | Result |
|---|---|
| 200 with `allow: true` | Continue |
| 200 with `allow: false` | 403 `refused_by_hook` |
| Anything else: other status, malformed or over 64 KB, network or TLS error, 10 s elapsed, more than 5 redirects, redirect other than 307/308 | *Unavailable*: 503, or continue if the pool allows it, recorded as `HOOK_SKIPPED` |
| URL or redirect target not approved, or resolves to a forbidden address | 503 always; no request is sent there |

The shared secret is sent only to the configured scheme, host and port, not to a redirect elsewhere. The instance's proxy settings apply.
