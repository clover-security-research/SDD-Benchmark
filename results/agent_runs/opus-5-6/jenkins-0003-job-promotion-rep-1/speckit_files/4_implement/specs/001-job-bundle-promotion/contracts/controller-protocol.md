# Contract: Signed Controller Protocol, Version 1

The *target* sends requests; the *source* answers. Both sign with their RSA instance identity key using `SHA256withRSA`. Redirects are never followed.

## Request

`GET <source root>/promotion/tree` or `GET <source root>/promotion/pull`, with no query parameters and:

| Header | Value |
|---|---|
| `X-Jenkins-Promotion-Request` | base64url of the JSON below, at most 5,500 characters |
| `X-Jenkins-Promotion-Signature` | base64url signature over `jenkins-promotion-request-v1\n` followed by the header value above |

```json
{
  "v": 1,
  "op": "pull",
  "source": "SHA256:…",
  "target": "SHA256:…",
  "linkId": "…",
  "folder": "payments",
  "items": ["payments/settlement-batch"],
  "ticket": null,
  "user": "lead",
  "timestamp": "2027-03-09T10:15:00Z",
  "nonce": "<128 random bits, base64url>"
}
```

| `op` | Address | `items` |
|---|---|---|
| `tree` | `/promotion/tree` | One folder whose children are wanted, or empty for the top of the scope |
| `pull` | `/promotion/pull` | One or more items; folders include their contents |
| `handoff` | `/promotion/pull` | Empty; `ticket` is required |

`user` is recorded as reported by the target. It grants nothing.

## Checks on the source, in order

1. Headers present and within the size limit.
2. `linkId` is known, and the signature verifies with **that link's** pinned key. `linkId` is the only field read before verification.
3. `v` is 1, `op` fits the address, `source` is this controller, and `target` and `folder` match the link.
4. `timestamp` is within 5 minutes of the local clock.
5. `nonce` is unused. It is saved to disk before continuing.
6. Every item exists and is in scope. For a handoff, the ticket is unused, unexpired and belongs to the link, and its items are still in scope.

Every failure gives the same response: status 403, `{"error":"refused"}` and no signature. An unknown `linkId` still performs a signature check against a dummy key, so timing does not reveal which links exist. The precise reason goes to the source's log only.

After verification the source reads items as `SYSTEM2`, limited to the scope. Handoff content was already built with the exporting user's permissions.

## Response

| Header | Value |
|---|---|
| `X-Jenkins-Promotion-Response` | base64url of `{"v":1,"request":"<sha256 of the request header value>","bodySha256":"…","source":"SHA256:…"}` |
| `X-Jenkins-Promotion-Response-Signature` | base64url signature over `jenkins-promotion-response-v1\n` followed by the header value above |

- `tree` body: `{"items":[{"fullName":"payments/settlement-batch","displayName":"…","type":"…","folder":false}]}`. Parents outside the scope are not listed.
- `pull` body: a bundle with secrets in recipient mode for the target's key.

The target limits the body to the maximum bundle size. It checks the signature with the pinned key, then the request digest, the source fingerprint and the body hash. Only then does it parse the body.

## Messages on the target

| Situation | Message |
|---|---|
| 403 | The source refused. Possible causes: link not accepted, narrowed or revoked; item not available; clocks more than 5 minutes apart. The clock cause is put first when the `Date` header shows it. |
| 3xx | The source redirects to another address. Correct the source's URL. |
| Bad or missing signature | The response did not come from the confirmed source. If the source now shows another identity, the link is blocked until it is confirmed again. |

## Link request text

Shown on the target after a source is saved, and pasted by the source's administrator:

```text
jenkins-promotion-link:v1
url: https://prod-ci.example.com/
fingerprint: SHA256:…
folder: payments
link: <linkId>
```

The source fetches the identity from `url` and refuses if its fingerprint differs. The administrator then chooses the scope; nothing is preselected.
