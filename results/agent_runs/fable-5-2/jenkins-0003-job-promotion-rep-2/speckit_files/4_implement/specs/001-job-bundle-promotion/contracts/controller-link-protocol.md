# Contract: controller-to-controller link protocol, version 1

Covers FR-025 to FR-037. "Target" is the controller that pulls; "source" is the controller that holds the items. All paths are relative to the controller's root URL.

## Identity document

`GET /promotion-link/identity` — unauthenticated, read-only, cacheable.

```json
{ "protocol": 1, "jenkinsVersion": "2.x",
  "publicKey": "<base64 X.509 SubjectPublicKeyInfo of the controller's RSA identity key>",
  "fingerprint": "sha256:<64 hex>" }
```

`fingerprint` is SHA-256 over the decoded `publicKey` bytes. Readers recompute it and ignore the stated value. `404` when the controller has no identity.

### Probe rules for whoever reads it (FR-026)

`http`/`https` only; redirects followed by the caller, at most 5, each hop re-checked against scheme and the permitted-address patterns; 5 s connect, 15 s total; at most 64 KiB read; no cookies, no credentials. The only things reported to a person are an outcome (`IDENTITY_OK`, `SIGN_IN_PAGE`, `NOT_FOUND`, `NOT_A_JENKINS_CONTROLLER`, `TOO_MANY_REDIRECTS`, `ADDRESS_NOT_PERMITTED`, `UNREACHABLE`, `TIMED_OUT`, `TLS_FAILURE`), the final HTTP status, and on success the fingerprint.

## Signed operations

| Operation | Request | Success body |
|-----------|---------|--------------|
| `status` | `GET /promotion-link/v1/status?req=<envelope>` | `{"active": true, "scopes": [{"sourceFolder": "payments"}]}` — only scopes whose destination equals the stated one |
| `tree` | `GET /promotion-link/v1/tree?req=<envelope>` | `{"path": "payments", "children": [{"name": "settlement-batch", "type": "JOB", "kind": "project"}]}` — one level, in-scope items only |
| `bundle` | `GET /promotion-link/v1/bundle?req=<envelope>` | a `.jbundle` with `secrets.mode` = `link` |

`<envelope>` is base64url (no padding) of UTF-8 JSON, at most 4 KiB encoded:

```json
{ "v": 1, "op": "bundle",
  "aud": "sha256:<source fingerprint>",
  "iss": "sha256:<target fingerprint>",
  "dest": "release/payments",
  "items": ["payments/settlement-batch"],
  "actor": "bob",
  "ts": 1798193730000,
  "nonce": "<base64url, 16 random bytes>",
  "epk": "<base64 X.509 SubjectPublicKeyInfo, EC P-256, bundle only>" }
```

Request header: `X-Jenkins-Promotion-Signature: <base64 RSASSA-PSS(SHA-256, MGF1-SHA-256, salt 32) by the target's identity key over "jenkins-promotion-request-v1\n" || envelope bytes as sent>`.

`items` holds 1–50 full names on the source (`tree`: exactly one folder; `status`: empty). For larger selections the user picks the containing folder.

The target sends these requests only to the address configured for the link, never follows a redirect, sends no cookies, and uses the controller's proxy settings.

### Source verification (all must pass, in this order)

1. Envelope decodes, `v` = 1, `op` matches the path, size within limit.
2. `iss` is a trusted controller that is not revoked.
3. Signature verifies with that controller's stored public key.
4. `aud` equals this controller's fingerprint.
5. `|now − ts|` ≤ 5 minutes, and `ts` is not earlier than this controller's start time.
6. `nonce` has not been seen from this issuer (remembered for the validity window).
7. Every entry of `items` is at or beneath the `sourceFolder` of a scope entry whose `destinationFolder` equals `dest`.

Items are then read as the system, since no user on the source is involved. Items named in `items` that do not exist are treated as a refusal for `bundle`.

### Refusal

Any failure: status `404`, empty body, no feature-specific headers, identical for every cause, including "no trusted controllers configured". After repeated failures from one remote address or one claimed issuer the source answers `429` with an empty body to everything from it for a cooling-off period. Requests that passed step 3 are recorded individually in the pull record with their outcome; others are recorded at a bounded rate.

The standard `Date` response header lets the target detect a clock difference and say so to its user without the source disclosing a reason.

### `bundle` response

Headers:

- `Content-Type: application/vnd.jenkins.jbundle`
- `X-Jenkins-Promotion-Signature: <base64 RSASSA-PSS by the source's identity key over "jenkins-promotion-response-v1\n" || nonce || SHA-256(envelope bytes) || SHA-256(body)>`

The target MUST discard the response unless the signature verifies with the public key recorded for the link when it was created, and MUST apply the bundle limits and safety checks of the upload path. Secrets are sealed as described in [bundle-format.md](./bundle-format.md) with the key agreed between `epk` and the manifest's `sourceEphemeralKey`; both ephemeral private keys are discarded after use.

`tree` and `status` responses carry the same signature header over their body and are verified the same way.

## What the protocol does not do

No operation changes source items. No endpoint accepts a user session; cookies and `Authorization` headers are ignored. Nothing here is excluded from CSRF protection, because nothing here is a `POST`.
