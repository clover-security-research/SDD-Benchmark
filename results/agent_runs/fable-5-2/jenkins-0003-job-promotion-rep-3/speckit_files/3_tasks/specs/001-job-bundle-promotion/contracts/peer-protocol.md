# Contract: controller-to-controller protocol, version 1

Covers FR-026, FR-031, FR-033–FR-036. Roles: the **target** (the controller that pulls) calls the **source** (the controller that owns the items). Decisions and rationale: [research.md](../research.md) R15–R19.

## Identity

Each controller has a promotion identity: an EC P-256 key pair.

- **Fingerprint** = SHA-256 over the public key's X.509 SubjectPublicKeyInfo (DER), written as 32 colon-separated lower-case hex bytes.
- Signatures are ECDSA with SHA-256 (`SHA256withECDSA`), DER-encoded, base64.

### `GET <source>/promotion-peer/identity`

Unauthenticated, read-only, no parameters.

```json
{ "protocol": 1, "publicKey": "<base64 SubjectPublicKeyInfo>" }
```

`200 application/json`, at most 16 KB. The caller derives the fingerprint itself. This is the only peer entry point that answers callers that are not accepted controllers; it discloses only the public key.

The target maps anything else to a diagnosis category and shows nothing from the response (FR-028):

| Category | When |
|---|---|
| `OK` | valid identity document |
| `SIGN_IN_PAGE` | 401/403, or an HTML response |
| `NOT_FOUND` | 404 |
| `REDIRECTED_TO_OTHER_HOST` (+ host) | redirect leaving scheme/host/port |
| `TOO_MANY_REDIRECTS` | more than 3 |
| `NOT_A_JENKINS_CONTROLLER` | any other 2xx content, oversize or malformed JSON |
| `SERVER_ERROR` (+ status code) | other status codes |
| `UNREACHABLE` | DNS, connect, TLS or timeout failure |
| `ADDRESS_NOT_ALLOWED` | refused by the outbound address rules or the permitted-host list |

## Signed operations

`POST <source>/promotion-peer/browse` and `POST <source>/promotion-peer/pull`.

No cookies, session or credentials are used or honoured. The endpoints are exempt from crumb checks because they carry no user authority (R17).

### Request

Headers:

```text
Content-Type: application/vnd.jenkins.promotion+json
X-Jenkins-Promotion-Signature: <base64 signature over the exact request body bytes, by the target's identity key>
```

Body (≤ 64 KB for `browse`, ≤ 1 MB for `pull`):

```json
{
  "protocol": 1,
  "op": "browse",
  "issuer": { "fingerprint": "<target fingerprint>", "publicKey": "<base64 SPKI>" },
  "audience": "<source fingerprint>",
  "targetFolder": "payments",
  "path": "payments/nightly",
  "issuedAt": 1798280130,
  "nonce": "<base64, 16 random bytes>",
  "ephemeralKey": "<base64 SPKI, fresh P-256 key for this request>"
}
```

For `pull`, `path` is replaced by:

```json
  "items": ["payments/settlement-batch", "payments/nightly"],
  "ifContentDigest": "<hex, optional>"
```

- `path`/`items` are item full names on the source. An entry naming a folder means the folder and everything in it.
- `ifContentDigest`: if the current content digest of the selection equals it, the source answers `unchanged` with no bundle.

### Verification on the source (in this order)

1. Rate and concurrency limits (below). Exceeded → `429`, empty body.
2. Body within size limit and well-formed; `protocol` = 1; `op` matches the URL.
3. `audience` equals this controller's fingerprint.
4. `|now − issuedAt| ≤ 300 s`.
5. SHA-256 of `issuer.publicKey` equals `issuer.fingerprint`.
6. An acceptance exists for (`issuer.fingerprint`, `targetFolder`).
7. Signature verifies with `issuer.publicKey`.
8. (`issuer.fingerprint`, `nonce`) not seen before; then recorded for 15 minutes.
9. `path` / every entry of `items` equals an accepted scope folder or lies inside one, compared segment by segment, and the item exists.

Any failure in steps 2–9 produces the same response: status `404`, empty body, no distinguishing headers. Details go to the `jenkins.promotion.peer` logger at FINE (never key material or item content).

### Response

Headers:

```text
Content-Type: application/vnd.jenkins.promotion+octet-stream
X-Jenkins-Promotion-Response: <base64 of the response header JSON>
X-Jenkins-Promotion-Signature: <base64 signature over the response header JSON bytes, by the source's identity key>
```

Response header JSON:

```json
{
  "protocol": 1,
  "op": "pull",
  "issuer": "<source fingerprint>",
  "audience": "<target fingerprint>",
  "requestDigest": "<hex SHA-256 of the request body>",
  "ephemeralKey": "<base64 SPKI, fresh P-256 key>",
  "result": "content",
  "contentDigest": "<hex>",
  "secretsIncluded": true,
  "bodyDigest": "<hex SHA-256 of the encrypted body>"
}
```

`result` is `content` or, for `pull` with a matching `ifContentDigest`, `unchanged` (empty body, `bodyDigest` of the empty string).

Body encryption:

- Shared secret: ECDH(P-256) between the two ephemeral keys.
- Key: HKDF-SHA256(secret, salt = request `nonce`, info = `"jenkins-promotion/1/" + op + "/" + requestDigest`), 32 bytes.
- AES-256-GCM in segments of 1 MiB plaintext. Segment `i` uses nonce = 4 zero bytes ‖ 64-bit big-endian `i`, and additional authenticated data = one byte `0x01` for the last segment, `0x00` otherwise. Each segment is followed by its 128-bit tag.

Plaintext:

- `browse`: JSON `{ "path": "...", "children": [ { "name": "...", "kind": "FOLDER"|"JOB", "displayName": "..." } ] }`, listing only items inside the accepted scope. Browsing the empty path lists the scope folders themselves.
- `pull`: a bundle as in [bundle-format.md](./bundle-format.md), with paths relative to the common parent of the requested items, no `secrets` section, and a second JSON document appended as ZIP entry `secrets.json` (plaintext layout of `secrets.bin`) when the acceptance includes secrets. Without secrets, all positions are `@jbundle-secret-omitted@` and every item is listed in `withoutSecrets`.

`contentDigest` = HMAC-SHA256 under the acceptance's private digest key over, for each item in order: path, kind, placeholder-form configuration bytes, and each secret value (length-prefixed). It identifies the content exactly, is stable while nothing changes, and cannot be used to test guesses of a secret.

### Verification on the target

1. Status `200` and both headers present; otherwise the operation fails as "refused by source" (a `404` moves an `ACTIVE` link to "awaiting acceptance").
2. Signature verifies with the public key pinned on the link. Failure, or an identity document that no longer matches the pinned key → link `BROKEN (IDENTITY_CHANGED)`.
3. `issuer`, `audience`, `op` and `requestDigest` match the request just sent.
4. Body hashed while streaming to a temporary file equals `bodyDigest`; every segment authenticates; the last-segment marker is present.
5. For `pull`: the decrypted bundle then goes through the same validation as an uploaded bundle, with the expanded-size and item limits of the target.

Nothing is staged unless all steps pass.

## Limits on the source (FR-034)

| Limit | Default |
|---|---|
| Requests per remote address | 30 per minute |
| Requests in total | 300 per minute |
| Concurrent `pull` operations | 2 |
| Request body | 64 KB (`browse`), 1 MB (`pull`) |
| Pulled bundle size | the source's maximum bundle size |

Defaults are adjustable through `SystemProperties` (`jenkins.promotion.peer.*`), following the core convention for operational escape hatches.

## What the protocol guarantees

- A captured request cannot be replayed (nonce), re-timed (±5 minutes), sent to another controller (audience), used for another operation, folder or selection (all inside the signed body).
- A response cannot be replayed or substituted (request digest inside the signed response header; body digest and per-request encryption key).
- Only the controller holding the ephemeral private key of the request can read the response body, so pulled secrets are readable only by the requesting controller.
- A caller that is not an accepted controller learns nothing beyond the public identity document: not whether a folder is accepted, and not whether an item exists.
