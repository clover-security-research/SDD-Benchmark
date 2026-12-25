# Contract: Controller-Link Protocol (version 1)

Machine-to-machine interface between a **target** controller (the one that pulls) and a **source** controller (the one that serves). All three endpoints are served by an unprotected root action at `/controller-link/` on every controller.

## Endpoint summary

| Method | Path | Authentication | Purpose |
|---|---|---|---|
| GET | `/controller-link/identity` | none | public identity document |
| POST | `/controller-link/browse` | request signature | list one source folder within scope |
| POST | `/controller-link/pull` | request signature | return a bundle of the requested items |

The two POST endpoints are excluded from crumb checking (they are never session-authenticated). Their handlers ignore cookies, `Authorization` headers and any other caller credentials, and they change no item, setting or staged content.

## Identity document

```json
{ "v": 1,
  "signingKey": "<base64 DER SubjectPublicKeyInfo, RSA-3072>",
  "encryptionKey": "<base64 DER SubjectPublicKeyInfo, RSA-3072>",
  "encryptionKeySignature": "<base64 RSASSA-PSS(SHA-256) by signingKey over the encryptionKey DER bytes>" }
```

- Fingerprint: `sha256:` + lower-case hex of SHA-256 over the `signingKey` DER bytes. This is the value people compare out of band.
- The document contains nothing else: no version, URL, item names or link information.
- A reader rejects a document larger than 16 KiB, with keys that are not RSA of at least 3072 bits, or with a bad `encryptionKeySignature`.

## Link-request document (target → source administrator, carried by a person)

```text
-----BEGIN JENKINS CONTROLLER LINK REQUEST-----
<base64 of JSON { "v":1, "targetUrl":"…", "targetFolder":"team", "linkId":"…32 hex…", "identity":{ …identity document… } }>
-----END JENKINS CONTROLLER LINK REQUEST-----
```

It is not secret and not signed: its authenticity comes from the administrator comparing the fingerprint computed from it with the one the folder owner reads from their own settings page. The source treats every field as untrusted text.

## Signed request

Body (`Content-Type: application/json`, at most 64 KiB):

```json
{ "v": 1,
  "op": "browse",
  "aud": "sha256:<source fingerprint as pinned by the target>",
  "iss": "sha256:<target fingerprint>",
  "linkId": "…32 hex…",
  "targetFolder": "team",
  "path": "apps/mobile",
  "iat": "2026-12-24T10:15:30Z",
  "nonce": "<base64 16 random bytes>" }
```

For `op: "pull"`, `path` is replaced by `"items": ["apps/mobile/ios-nightly", …]` (full names on the source; jobs or folders; a folder means the folder and everything below it).

Header: `X-Jenkins-Link-Signature: <base64 RSASSA-PSS(SHA-256, MGF1-SHA-256, salt 32) over the exact body bytes>`.

The target sends no cookies, no credentials and no user identity; the request does not follow redirects.

### Source processing order

1. Read at most 64 KiB; parse JSON. No other work is done before step 3 succeeds.
2. Look up the accepted link with `targetFingerprint == iss` and the same `linkId`.
3. Verify the signature with that link's stored signing key.
4. Check `v`, that `op` equals the endpoint called, that `aud` equals this controller's fingerprint, and that `targetFolder` equals the link's.
5. Check `iat` is within 5 minutes either side of the source's clock and not earlier than this process's start time.
6. Record `(link, nonce)`; refuse if already present.
7. Resolve the requested path or items as the system and check each against the link's non-stale scope entries (equal to an entry, or beginning with an entry followed by `/`).
8. Serve.

**Any failure in steps 1–7, and any requested item that does not exist, produces the same response: status `404`, `Content-Type: text/plain`, fixed body `Not found`, no other headers that vary by cause.** In a pull, one out-of-scope or missing item fails the whole request. The reason is written to the source's diagnostic log (never the signature or body) for the administrator.

Pulls do not depend on any user account on the source: within scope, items are exported regardless of who asked on the target.

## Signed response

Status `200`. Headers:

- `X-Jenkins-Link-Response: <base64url of JSON>` where the JSON is
  `{ "v":1, "op":"…", "iss":"sha256:<source fp>", "aud":"sha256:<target fp>", "nonce":"<request nonce>", "requestSha256":"<hex of request body>", "bodySha256":"<hex of response body>", "iat":"…" }`
- `X-Jenkins-Link-Signature: <base64 RSASSA-PSS over the exact bytes of the decoded X-Jenkins-Link-Response value>`

Body:

- `browse`: JSON `{ "path":"apps/mobile", "children":[ { "name":"ios-nightly", "kind":"job" }, { "name":"android", "kind":"folder" } ] }`. Only children inside scope are listed. No descriptions, URLs or other attributes.
- `pull`: a bundle ([bundle-format.md](./bundle-format.md)) whose `secrets.json`, if any, has mode `recipient`, sealed to the encryption key stored in the accepted link, with the request `nonce` in the associated data. Item paths in the bundle are relative to the parent of each requested item.

### Target processing order

1. Stream the body to a temporary file, hashing it, enforcing the bundle size limit (browse: 1 MiB).
2. Verify `X-Jenkins-Link-Signature` with the **pinned** source signing key.
3. Check `iss` is the pinned fingerprint, `aud` is its own, `op`, `nonce` and `requestSha256` match the request just sent, and `bodySha256` matches the hash from step 1.
4. Only then parse the body. A pulled bundle then goes through the same validation, staging, preview, authorisation and apply as an upload.

If step 2 or 3 fails, the body is deleted unread and nothing is staged. The target then fetches `/controller-link/identity`; if the fingerprint differs from the pinned one the link becomes `IDENTITY_CHANGED` and cannot be used until the folder owner compares and confirms the new fingerprint.

On a `404` the target compares the response's standard `Date` header with its own clock; a difference above 5 minutes is shown to the user as a probable clock difference. Otherwise the user sees one message covering "link not accepted for this folder, or item not available".

## Security properties

| Property | Mechanism |
|---|---|
| Request made by the target controller (FR-036) | signature by the target's signing key, held only in its `ConfidentialStore` |
| Bound to operation, source, folder, items, time, single use | `op`, `aud`, `targetFolder` + `linkId`, `path`/`items`, `iat`, `nonce` are all inside the signed bytes |
| Link usable only from the accepted folder (FR-034) | `targetFolder` and `linkId` must both match; a renamed folder changes the name, a re-created folder has a new `linkId` |
| Scope enforced, no existence oracle (FR-037, FR-038) | step 7 and the single refusal response |
| Secrets readable only by the target (FR-040) | AES-256-GCM key wrapped with the target's encryption key; independent of transport |
| Response comes from the pinned source and answers this request (FR-041) | signed header over `requestSha256`, `nonce` and `bodySha256` |
| A captured response is useless elsewhere | recipient-mode bundles are refused on upload; associated data contains the nonce |
| No cross-host redirect (FR-042) | redirects are never followed |
| Minimal work before verification | 64 KiB read limit, one lookup, one signature verification; nonce stored only after verification |

## Connection check (when a source is added or tested)

`GET {url}/controller-link/identity` with: `http`/`https` only; no user-info, query or fragment in the configured URL; no credentials, cookies or signature; connect timeout 5 s, total 15 s; at most 16 KiB read; at most 3 redirects, each to the same host and never from `https` to `http`. Outcome is one of `CONTROLLER` (with fingerprint), `UNREACHABLE`, `NOT_JENKINS`, `REDIRECTED` (host name only), `HTTP_STATUS` (number only). The response body is used only to parse an identity document and is otherwise discarded; it is never displayed, stored or logged.
