# Contract: Status messages, metrics and audit

## `IssuerReady` messages

Rendered from fixed templates. Values in `<>` are the only variable parts; none is taken from a response body or header other than the media type of `Content-Type`.

| Reason | Message template |
|---|---|
| `KeysFetched` | `Fetched <n> keys from "<jwks url>"` |
| `HTTPStatus` | `GET "<url>" returned HTTP <code> (content type "<media type>", <n> bytes)` |
| `RedirectRefused` | `GET "<url>" redirected to "<target>"; not followed: <too many redirects \| target is not https \| destination not permitted>` |
| `InvalidDocument` | `GET "<url>" returned HTTP 200 (content type "<media type>", <n> bytes) but the document is not usable: <not JSON \| issuer does not match spec.issuer.url \| jwks_uri missing or not https \| no usable keys \| too large>` |
| `NameResolution` | `GET "<url>": host name could not be resolved` |
| `Connection` | `GET "<url>": connection failed` |
| `TLSVerification` | `GET "<url>": TLS verification failed: <certificate signed by unknown authority \| certificate not valid for host \| certificate expired \| handshake failed>` |
| `Timeout` | `GET "<url>": no response within 10s` |
| `DestinationNotPermitted` | `GET "<url>": destination not permitted: <loopback \| link-local \| non-public address not allowed by the cluster operator \| API server endpoint \| ...>` |
| `IssuerReservedByOperator` | `Issuer "<url>" is configured by the cluster operator; this federation is not used` |
| `NamespaceLimitExceeded` | `Namespace has more than <max> federations; this one is not used` |
| `ClusterAudienceNotConfigured` | `The cluster operator has not set a federation audience; no federated token is accepted` |
| `InconsistentAcrossAPIServers` | `<n> of <m> API servers cannot use this issuer; most recent: <one of the messages above>` |

When a redirect was followed, the message of the final outcome is prefixed with `(redirected from "<original url>") `.

Sanitisation: URLs without query/fragment/userinfo, ≤ 512 bytes; media type ≤ 100 bytes, token characters only, otherwise `unknown`; whole message ≤ 1024 bytes.

`DestinationNotPermitted` deliberately does not state the resolved IP address.

## `ServiceAccountFound` messages

| Reason | Message |
|---|---|
| `Found` | (empty) |
| `NotFound` | `ServiceAccount "<ns>/<name>" does not exist; federated tokens are rejected` |
| `NotPermitted` | `ServiceAccount "<ns>/<name>" has not permitted this federation; add "<fed-ns>/<fed-name>" to its annotation authentication.k8s.io/permitted-federations` |

## Write-rate bounds

Per federation, per API server: at most one status write per 30 s for `recentSubjects` changes. Condition transitions are written promptly, under a limiter of 5 status writes/s per API server across all federations. Tokens that are rejected cause no write.

## Metrics (stability: ALPHA)

| Name | Type | Labels |
|---|---|---|
| `apiserver_authentication_federation_attempts_total` | counter | `result`: `success`, `reused`, `no_match`, `invalid` |
| `apiserver_authentication_federation_issuer_fetch_total` | counter | `kind`: `discovery`, `jwks`; `result`: `success`, `name_resolution`, `connection`, `tls_verification`, `timeout`, `destination_not_permitted`, `http_status`, `redirect_refused`, `invalid_document`, `rate_limited` |
| `apiserver_authentication_federation_issuer_fetch_duration_seconds` | histogram | `kind`, `result` (as above) |
| `apiserver_authentication_federation_reuse_cache_entries` | gauge | none |

`no_match`: the token named a federation issuer but no candidate federation's audience matched. `invalid`: at least one candidate was tried and none passed. Tokens whose issuer no federation names are not counted. No label value is derived from tenant input.

## Audit

No new audit code. Events for federated requests carry `user.username` = the ServiceAccount, `user.uid`, `user.groups`, and `user.extra` including `authentication.k8s.io/federation` and, when present, `authentication.kubernetes.io/credential-id`. Federation objects are audited as ordinary resources under the cluster's audit policy.

## Logs

Verification failures are logged at `V(4)` with the federation's namespace/name and a failure category; token contents and subjects are not logged below `V(6)`, and signatures never.
