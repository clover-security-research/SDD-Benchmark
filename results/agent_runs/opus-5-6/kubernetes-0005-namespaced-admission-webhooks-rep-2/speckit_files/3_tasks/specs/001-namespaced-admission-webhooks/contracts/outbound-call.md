# Contract: Calls to webhooks

## Request

- `POST` over HTTPS, HTTP/1.1, `Content-Type: application/json`, body `admission.k8s.io/v1` AdmissionReview, `?timeout=<seconds>s` as for cluster-level webhooks.
- `Authorization: Bearer <value>` only when `authSecretRef` is set. No other credential, client certificate or API server identity, ever.

## Order of checks for each attempt or redirect

1. Destination form allowed (not the API server, not `ExternalName`).
2. Credential resolved and approved for this exact URL. Otherwise fail; never call without it.
3. Resolve names; every address allowed. Dial the checked address.
4. TLS verified; peer is not the API server. Only now is anything sent.

| Verification roots | When |
|---|---|
| `caKey` from the declaration, else system | shared credential |
| `caBundle`, else system | everything else |

## Redirects

| Case | Behaviour |
|---|---|
| Service destination | failure |
| 307/308 to `https://`, up to 3 | follow, repeating all checks |
| Any other 3xx, or a fourth | failure |
| Credential in use, host or port changes | failure, unless shared and the new URL is under an approved prefix |

## Response

At most 8 MiB. Non-2xx, malformed, wrong UID or wrong version is a call failure.

## Errors seen by the requester

```text
payments-prod/pod-rules/images.payments.example.com denied the request: image must come from registry.example.com
payments-prod/pod-rules/images.payments.example.com could not be called: HTTP 404: page not found
payments-prod/pod-rules/images.payments.example.com could not be called: TLS verification failed: x509: certificate signed by unknown authority
payments-prod/pod-rules/images.payments.example.com could not be called: timed out after 10s
```

Prefix is always `<namespace>/<config>/<webhook>`. Remote text is redacted, stripped of control characters, then truncated (body 1 KiB, denial 8 KiB). Outcomes that do not block appear as warnings with the same prefix.
