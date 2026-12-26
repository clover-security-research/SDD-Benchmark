# Contract: Controller Exchange Protocol, Version 1

Used by a target to read from a source. Both addresses ignore cookies, credentials and any signed-in user. The signature is the only authority.

| Path on the source | Purpose |
|---|---|
| `POST /promotion-exchange/list` | List exposed items |
| `POST /promotion-exchange/pull` | Fetch a bundle |

## Request

`Content-Type: application/json`, at most 1 MB.

```json
{
  "version": 1,
  "operation": "pull",
  "source": "SHA256:…",
  "target": "SHA256:…",
  "targetPublicKey": "base64 X.509",
  "destinationFolder": "payments",
  "items": ["settlement-batch"],
  "user": "marta",
  "timestamp": "2026-12-26T09:30:00Z",
  "nonce": "base64, 16 bytes or more"
}
```

`items` is empty for `list`. A folder in `items` includes everything below it. Paths follow the rule in [data-model.md](../data-model.md#trustedcontroller-on-the-source).

`X-Jenkins-Promotion-Signature` holds a base64 SHA256withRSA signature over the bytes `jenkins-promotion-request-v1\n` followed by the exact body.

## Checks on the source, in order

1. Body size, JSON shape, version, and operation matching the path
2. `target` is a trusted controller, and `targetPublicKey` matches its fingerprint
3. The signature is valid
4. `source` is this controller
5. `timestamp` is within 5 minutes of the source's clock, in either direction
6. `nonce` is new for this target. It is saved to disk before continuing and kept until the timestamp can no longer be accepted
7. Every item is within an exposure for exactly `destinationFolder`

**Any failure** returns `403` with the fixed body `{"error":"refused"}`. The source logs the reason. An item that does not exist and one that is not exposed are treated alike.

## Response

`list` returns `application/json`:

```json
{ "items": [{ "path": "settlement-batch", "type": "hudson.model.FreeStyleProject", "folder": false }] }
```

`pull` returns `application/zip`, a bundle using the `controller` scheme for the requesting target and destination.

| Header | Content |
|---|---|
| `X-Jenkins-Promotion-Response` | base64 JSON: `version`, `operation`, `source`, `target`, `requestSha256`, `bodySha256` |
| `X-Jenkins-Promotion-Signature` | SHA256withRSA over `jenkins-promotion-response-v1\n` followed by the decoded header bytes |

The target reads the body to a staged file, up to its size limit, and checks the signature against the confirmed key, both digests and both fingerprints **before** opening it. If another key signed the response, the link becomes unconfirmed.

## Audit

For each request from a trusted controller, accepted or refused, the source records the time, controller, user name, destination, items, outcome and reason. The user name is a statement by the target and never affects access. Requests from unknown controllers are only logged, at a limited rate.
