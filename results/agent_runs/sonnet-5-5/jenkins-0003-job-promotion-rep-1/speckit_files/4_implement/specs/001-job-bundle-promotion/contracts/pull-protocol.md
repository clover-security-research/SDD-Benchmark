# Contract: controller-to-controller pull protocol (v1)

Actors: **Target** (asks), **Source** (serves). Both expose `InstanceIdentityProvider.RSA` keys; fingerprint = lowercase hex SHA-256 of the X.509 `SubjectPublicKeyInfo` DER.

## Link & trust establishment
1. Folder owner (target) saves `name`+`rootUrl`; target reads `<rootUrl>/instance-identity/` (bounded redirects), stores public key + fingerprint (shown for out-of-band comparison).
2. Source administrator opens **Trusted controllers**, pastes the target's fingerprint and public key (displayed on the target at `/manage/trusted-controllers` → "This controller"), selects scopes, accepts. Until then every pull fails generically.

## Request token (target → source)
Compact JWS (`alg=RS256`, `typ=jbundle-pull+jwt`). Claims:
| claim | value |
|---|---|
| `iss` | target fingerprint |
| `aud` | source root URL as the target stored it (normalised) |
| `op` | `tree` \| `bundle` |
| `paths` | for `bundle`: sorted item paths; for `tree`: the browsed path |
| `iat`, `exp` | `exp - iat ≤ 300 s` |
| `jti` | 128-bit random |
Sent as `Authorization: Bearer <jws>` on `POST /promotion-pull/{tree|bundle}` with a JSON body repeating `paths` (verified equal to the claim).

## Source verification (all must pass; any failure → same response)
Known, accepted, non-revoked `iss`; signature valid with stored key; `aud` equals this controller's root URL; `now ≥ iat − 30 s`, `now < exp`, `exp − iat ≤ 300 s`; `jti` unseen (cache 10 min); every path within an accepted scope and resolvable; then items are read as `SYSTEM`. Failures: HTTP `404`, body `{"error":"not found"}`, same headers/timing class; counted per remote address and `iss` guess; over 10 failures/min → `429`.

## Response
`tree`: JSON `{ "items":[{"path","type","isFolder"}] }` limited to scope.
`bundle`: `.jbundle` whose `secrets.enc` uses mode 2 (wrapped to the target's key from the token's `iss`), plus header `X-Jbundle-Signature: <base64 RS256 over SHA-256(response body)>` and `X-Jbundle-Source: <source fingerprint>`.

## Target verification
Signature verifies against the **stored** source public key/fingerprint (not one from the response); manifest `sourceFingerprint` equals stored; else abort with "identity changed" and no staging. Responses never cached; every preview triggers a new pull.

## Test connection
Re-reads identity and compares to stored fingerprint; prominent warning on mismatch; does not auto-update.

## Versioning
`typ` string carries the version; unknown versions are rejected by the source with the generic failure.
