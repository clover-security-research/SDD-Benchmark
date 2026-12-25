# Contract: controller link protocol, version 1

All calls go from **target** to **source**. No browser session, cookie or user account is used. All responses have `Cache-Control: no-store`.

## Identity

`GET <source>/promotion-link/identity` (public)

```json
{ "protocol": 1, "publicKey": "<base64 X.509 RSA key>", "jenkinsVersion": "2.591" }
```

Fingerprint: `SHA256:` plus lowercase hex SHA-256 of the encoded key. Returns 404 without an instance identity.

## Signed operations

`GET <source>/promotion-link/list` and `GET <source>/promotion-link/pull`, with header:

`X-Jenkins-Promotion-Request: <base64url(payload)>.<base64url(signature)>` (at most 6,000 characters)

| Payload field | Meaning |
|---|---|
| `v` | 1 |
| `op` | `list` or `pull`; must match the URL |
| `key` | Target's public key |
| `source` | Fingerprint of the intended source |
| `destination` | Full name of the target folder |
| `items` | `pull`: selected source full names. `list`: optional folder to browse |
| `time` | UTC time in milliseconds |
| `nonce` | 16 random bytes |
| `ecdh` | `pull`: ephemeral P-256 public key |
| `user` | Target user ID, recorded as reported by the target |

The payload is JSON compressed with DEFLATE; inflation is limited to 256 KB. The signature is SHA256withRSA over ASCII `jenkins-promotion-request-v1`, a newline, and the compressed payload bytes.

### Source checks, in order

1. Header length, decoding and required fields.
2. The fingerprint of `key` is an accepted controller, and the signature is valid.
3. `source` is this controller, `op` matches, and `time` is within 5 minutes either way.
4. `nonce` is unused by this signer; store it durably before continuing. Keep it for at least 11 minutes.
5. Every item is within a folder shared with this signer and exact `destination`, compared as text before lookup.
6. Produce the result with read access limited to the shared folders.

Failure of 1–4 gives an unsigned 403 with one generic body; the exact reason is logged on the source only. A clock difference is the exception: once the signature is verified, the 403 is signed and carries `clock`. Failure of 5, or a missing item, gives the same signed 404 `not-available`.

## Signed responses

`X-Jenkins-Promotion-Response: <base64url(signature)>`, SHA256withRSA over ASCII lines:

```text
jenkins-promotion-response-v1
<HTTP status>
<hex SHA-256 of the complete request header value>
<hex SHA-256 of the response body>
```

The target downloads to a size-limited temporary file and verifies the signature with the **confirmed** key before parsing. Unsigned or invalid responses are never shown, only classified.

- **list** body: `{"items":[{"path":"payments/settlement-batch","type":"…","folder":false}]}`, limited to shared folders.
- **pull** body: the container in [bundle-format.md](bundle-format.md) with these differences:
  - `format` is `jenkins-link-response`, so upload rejects it and the link client rejects `jenkins-job-bundle`;
  - `protection` is `{"kem":"ECDH-P256-HKDF-SHA256","ecdh":"<source ephemeral key>","cipher":"AES-256-GCM","iv":"…"}`;
  - HKDF salt is the SHA-256 of the request header value and its info is `jenkins-promotion-secrets-v1`; authenticated data uses the prefix `jlink/1` instead of `jbundle/1`.

Manifest paths are relative as for an exported file. A selection split over several pulls must have no duplicate paths; if one pull fails, nothing is staged.

## Connection rules

- Address checks are in [research R10](../research.md#r10-outgoing-connections-and-address-checks) and apply to every request and redirect.
- At most 5 redirects, to the same host only (case-insensitive). Allowed: same scheme and port, or HTTP to HTTPS. HTTPS to HTTP is refused.
- A redirected signed request is sent with a new nonce and signature.
- Failures map to: `SIGN_IN_PAGE`, `WRONG_PATH`, `NOT_JENKINS`, `NO_IDENTITY`, `OTHER_HOST` (host name only), `FORBIDDEN_ADDRESS`, `UNREACHABLE`, `TLS`, `IDENTITY_CHANGED`, `NOT_ACCEPTED`, `CLOCK`, `NOT_AVAILABLE`. The HTTP status is shown when known. Returned content never is.
