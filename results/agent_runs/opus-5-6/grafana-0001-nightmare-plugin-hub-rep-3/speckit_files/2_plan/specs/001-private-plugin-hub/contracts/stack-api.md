# Contract: Stack API

Used by member stacks to talk to the hub. Base path `/api/plugin-hub/stack/v1`. In `standalone` mode the same Go interface is called in process. A Cloud account service can implement this contract.

## Transport and authentication

- `https` only, with normal certificate validation. The member does not follow redirects.
- Header `X-Grafana-Plugin-Hub-Token: phs_<token id>_<secret>`. A separate header is used because Grafana interprets `Authorization` as a user or service account credential.
- The hub looks up the token ID, compares the secret's hash in constant time, and takes the stack **and account** from that record. A stack identifier in a body or query is not accepted.
- A missing, wrong, replaced or removed token gets `401` with no detail. Failures are rate limited by client address and audited.
- The token gives no access to any other Grafana API, and user credentials do not work here.
- If Hub is unavailable on the hub stack, routes return `404`. Members treat that as unreachable and keep their last known state.

## Compatibility

Hub and members may run different Grafana versions. Within `v1`, only optional fields may be added and both sides ignore unknown **response** fields. Unknown enumeration values are treated as "do nothing". A breaking change needs `v2`.

## Routes

### `POST /sync`

Called every `nextSyncSeconds`. The request is the stack's complete reported state.

```json
{
  "appUrl": "https://grafana-eu.acme.example/", "grafanaVersion": "13.4.0",
  "platforms": ["linux-amd64"], "autoProvision": true,
  "plugins": [{
    "pluginId": "acme-orders-datasource", "entryUid": "fdk2…", "version": "1.3.2",
    "pinned": false, "uninstalled": false, "stopped": false,
    "lastResult": "success", "lastErrorCode": ""
  }]
}
```

```json
{
  "accountId": "…",
  "policy": {"approvedOnly": false},
  "keys": [{"keyId": "…", "fingerprint": "…", "publicKey": "…", "state": "active", "retiredAt": null}],
  "entries": [{"entryUid": "fdk2…", "status": "approved", "stopRunning": false}],
  "updates": [{"pluginId": "acme-orders-datasource", "entryUid": "gx81…", "version": "2.0.0", "major": true}],
  "assignments": [{"rolloutUid": "…", "entryUid": "h2a9…", "kind": "update", "leaseExpires": "…"}],
  "nextSyncSeconds": 60
}
```

- `keys` is the complete set, including retired and removed ones. An entry the hub no longer knows is returned as `revoked`.
- `assignments` are work the stack may start now. At most one per response.
- The stack stores keys, policy and entry states **before** acting on assignments.
- An installed entry that is missing from `entries` is an error in the response. The stack keeps its state and reports a problem.

### `GET /catalog`, `GET /entries/:uid`

Approved entries and the public list only. An entry includes origin, version, fingerprints by platform, verified manifest, approval time and approver, dependencies and, if present, template settings and credential field **names**. The member applies the visibility rules of the user API before answering a user.

### `GET /entries/:uid/artifact?platform=linux-amd64`

Returns the archive (`application/zip`).

1. Checks that the entry is `approved`.
2. Retrieves from the recorded location. With `rolloutUid` naming this stack's current claim, the prefetch cache may be used.
3. Hashes the complete file and compares it with the approved fingerprint.
4. Only then starts the response, with `X-Plugin-Hub-Sha256`.

Failures: `404`, `409 not-approved`, `422 fingerprint-mismatch`, `502 fetch-failed`. The member repeats the hash check and runs full verification.

### `GET /entries/:uid/assets/:sha256`

Returns one additional asset from the entry's signed manifest, under the same rules.

### `POST /entries/:uid/template-credentials`

Body `{installId}`. Returns `{"revision": 1, "secureJsonData": {…}}` with `Cache-Control: no-store`.

- The entry must be `approved`, and this stack must have fetched its artifact within the last 15 minutes or have the entry installed.
- The delivery is recorded before the response is sent.
- The member passes the values straight to data-source creation. It must not store, log or return them.

### `POST /results`

Body `{installId, entryUid, rolloutUid?, action, result, errorCode?, version}`. Records the outcome and evaluates the rollout's pause rule. Repeating the same `installId` has no effect.
