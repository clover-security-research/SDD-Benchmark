# Contract: Trigger URL

For build systems. No account or session is involved.

```text
POST https://cloud.example.com/index.php/apps/files_feeds/trigger/<token>
```

The token is 48 random letters and digits. It contains no feed number.

```sh
curl -X POST "$TRIGGER_URL"
curl -d '{"url":"https://ci.example.com/build/512/app.zip","name":"app-512.zip"}' "$TRIGGER_URL"
```

## Body

Optional JSON object of at most 64 KiB. The declared content type is ignored, except that `multipart/form-data` cannot be read and is refused.

| Field | Meaning |
|---|---|
| `url` | Address for this run only. Any allowed `http` or `https` address. Sign-in details are used only on their saved origin |
| `name` | File name for this run. Renames the feed's file; the next run without `name` restores it |

Other fields are ignored. An address that is well formed but not allowed is accepted here and fails when it runs, so that callers learn nothing about the internal network.

## Answers

| Status | Body | When |
|---|---|---|
| 202 | `{"run":"queued"}` | Accepted |
| 400 | `{"error":"malformed"}` | Not a JSON object, wrong field types, invalid address or name, too large |
| 401 | `{"error":"signature"}` | Signature missing, wrong, expired or already used |
| 404 | `{"error":"not found"}` | Unknown URL, paused or non-triggered feed, feature off |
| 429 | `{"error":"too many calls"}` | Over 30 calls in a minute, or 10 runs waiting |

Checks run in this order: URL, rate limit, signature, body, queue. Status, headers and body are identical for every 404 case. Calls to unknown URLs from one address are answered more and more slowly, and eventually with 429.

## Signature

Needed only when the feed has a signing secret.

```text
X-Nextcloud-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>.<raw body>">
```

```sh
t=$(date +%s)
sig=$(printf '%s.%s' "$t" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
curl -H "X-Nextcloud-Signature: t=$t,v1=$sig" --data-raw "$BODY" "$TRIGGER_URL"
```

- `t` may differ from the server's clock by at most 5 minutes.
- Each signature works once. Two identical calls in the same second have the same signature, so the second is refused.
- For an empty body, sign `<t>.`.
