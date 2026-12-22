# Contract: Controller-to-Controller Signed Protocol (source side)

These are the endpoints a **source** controller serves to **targets**. They live under the root action `/promotion-source/` (`PromotionSourceRootAction`, an `UnprotectedRootAction`).

- They run without a user session: authentication is by signature only.
- Item access runs as `ACL.SYSTEM2`, limited to the folders shared with the verified target (FR-022).
- `PromotionSourceCrumbExclusion` exempts only the exact paths `/promotion-source/tree`, `/promotion-source/pull` and `/promotion-source/handoff`. These ignore cookies and never act as a browser user.

## 1. `GET /promotion-source/identity`

No authentication.

```json
{ "v": 1, "kind": "jenkins-promotion-identity",
  "fingerprint": "8f:1a:…:c2",
  "publicKey": "MIIBIjANBgkq…",        // base64 X.509 SubjectPublicKeyInfo, RSA
  "rootUrl": "https://dev-ci.example/" }
```

`Content-Type: application/json`. Before accepting the response, the target checks that:

- `kind` matches;
- the fingerprint equals `KeyUtils.fingerprint(publicKey)`;
- the `X-Instance-Identity` response header, if present, encodes the same key.

Anything else is reported as `NOT_IDENTITY_PAGE`. The target applies the FR-017 rules (redirects, address checks, no body echo) to this fetch.

If the source has no instance identity, it returns `503 {"error":"IDENTITY_UNAVAILABLE"}`.

## 2. Signed request envelope (all of `tree`, `pull` and `handoff`)

```http
POST /promotion-source/pull HTTP/1.1
Content-Type: application/json
X-Jenkins-Promotion-Signer: <target fingerprint>
X-Jenkins-Promotion-Signature: base64(SHA256withRSA(targetPrivateKey, <exact body bytes>))

{ "v": 1,
  "op": "pull",                                  // "tree" | "pull" | "handoff"; must equal the path
  "requestId": "3e1d…uuid",
  "timestamp": 1765620930123,                    // epoch ms
  "target": "<target fingerprint>",              // must equal X-Jenkins-Promotion-Signer
  "targetRootUrl": "https://prod-ci.example/",   // information only
  "audienceFingerprint": "<source fingerprint>",
  "audienceUrl": "https://dev-ci.example/",
  "items": ["payments/settlement-batch"],        // pull: sorted, unique; tree: [ "<path>" ] or []
  "ticket": null }                               // handoff only
```

Verification order. The first failure wins, and the response is always `403 {"error":"<CODE>"}` with no item data (FR-020):

| # | Check | Code |
|---|---|---|
| 1 | Body ≤ 64 KB and valid JSON, `v == 1`, `op` equals the path segment | `BAD_REQUEST` (400) |
| 2 | Signer header is present and is a known `TrustedTarget` | `UNKNOWN_SIGNER` |
| 3 | Target is not revoked | `SIGNER_REVOKED` |
| 4 | Signature verifies with the pinned public key, and `target` == signer | `BAD_SIGNATURE` |
| 5 | `abs(now − timestamp) ≤ 5 min`, and `timestamp ≥ startTime − 5 min` | `STALE_REQUEST` |
| 6 | `requestId` not seen (10-minute cache) | `REPLAYED_REQUEST` |
| 7 | `audienceFingerprint` == own fingerprint; `audienceUrl` matches the configured root URL (normalised) when one is set | `WRONG_AUDIENCE` |
| 8 | Every requested item path is inside the target's `sharedFolders` | `ITEM_NOT_SHARED` |

The `requestId` is recorded only after the signature verifies (step 4), so unsigned traffic cannot fill the cache. Every refusal is logged at FINE with the code and the signer, never with the body.

## 3. `POST /promotion-source/tree`

`items` holds `[path]` (empty or `""` means the top of each shared folder). Response:

```json
{ "path": "payments",
  "children": [ { "name": "settlement-batch", "fullName": "payments/settlement-batch",
                  "type": "org.jenkinsci.plugins.workflow.job.WorkflowJob", "isFolder": false } ] }
```

The source only lists items inside shared folders. For the top-level call, it returns the shared folders themselves.

## 4. `POST /promotion-source/pull`

Response `200`, `Content-Type: application/vnd.jenkins.bundle+zip`. The body is a [bundle](./bundle-format.md) with these properties:

- `kind=PULL` and `recipient` = target fingerprint.
- Secrets use the `rsa-oaep256-aes256gcm` scheme with the target's pinned key, and all secrets are included (the source admin's sharing authorises this, FR-021 and FR-022).
- `signature.json` is signed by the source.

The source counts `pulls`. If an item vanished between the check and the export, the response is `404 {"error":"SOURCE_ITEMS_MISSING","items":[…]}`. Such items are inside shared folders, so naming them reveals nothing beyond what was shared.

## 5. `POST /promotion-source/handoff`

`ticket` is required. The ticket must exist, be unexpired (10 minutes), be unused, and have `targetFingerprint == signer`. Otherwise the response is `403 HANDOFF_TICKET_INVALID`. The response is the ticket's bundle (`kind=HANDOFF`), plus the headers `X-Jenkins-Promotion-Source-User` and `X-Jenkins-Promotion-Destination`. The ticket is deleted after a successful response.

The handoff bundle is built at ticket creation **with the source user's permissions** (FR-003, FR-023), not as SYSTEM. Shared-folder limits do not apply, because the user is pushing content they can read. The target still only accepts it from a linked source (FR-025).

## 6. Target-side client behaviour

- Uses `PromotionHttp` (proxy-aware, no cross-host redirects, address policy; see research R10).
- Verifies the pulled bundle's `signature.json` signer == pinned `SourceLink.fingerprint`. On mismatch, it marks the link `IDENTITY_CHANGED` and fails with `SOURCE_IDENTITY_CHANGED`.
- Streams the response to the staging directory with the same limits as an upload.
