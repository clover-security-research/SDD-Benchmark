# Contract: Calling a Namespaced Webhook

## Request

`POST` of an `admission.k8s.io/v1` `AdmissionReview`, identical in content to a cluster-level call: full object and old object, user information, options and `dryRun`.

- HTTP/1.1 over TLS 1.2 or later. The certificate must match the host: `<name>.<namespace>.svc` for a `service`.
- Trust: `caBundle` if given, otherwise system roots. With a Secret from another namespace: the CA named by its owner, otherwise system roots.
- `Authorization: Bearer <token>` only when `authSecretRef` is set. No client certificate, API server identity or operator-configured webhook credential is ever sent.

## Response

Status 200 with a v1 `AdmissionReview` that echoes the UID, up to 4 MiB.

| Part | Treatment |
|---|---|
| `allowed: false` | Request rejected with 403, whatever status code the webhook supplied |
| `status.message` | Shown to the requester, truncated to 1 KiB |
| `patch` | JSON Patch, up to 10,000 operations. Mutating webhooks only |
| `warnings` | Prefixed with the webhook's identity, 256 characters each, first 10 |
| `auditAnnotations` | Stored under a reserved key, 1 KiB in total |

## Order

1. Platform mutators, then namespaced mutating webhooks in sequence, by config name, then config namespace, then position.
2. If the object changed, in-tree mutators and platform mutators marked `IfNeeded` run again. Namespaced webhooks do not.
3. All platform validators, then namespaced validating webhooks in parallel, at most 10 at a time.

## Destination rules

Checked when connecting, on the resolved address, for the first request and each redirect. See [research R7](../research.md#r7-http-client-and-destination-checks) for the full list.

- Refused for all: loopback, link-local, metadata, unspecified and multicast addresses; API server and etcd addresses; operator-denied destinations.
- Refused for `url`: Service addresses and in-cluster Service names.
- Refused for `service`: `default/kubernetes`, `ExternalName` Services, Services with any endpoint at a refused address, and Services the config's namespace may not use.
- If a name resolves to several addresses and one is refused, the call is refused.

## Redirects

| Rule | Value |
|---|---|
| Followed | 307 and 308, to `https://`, at most 3 |
| Not followed | 301, 302 and 303, which may change the method. Reported as `HTTPStatus` with the code |
| Too many | `RefusedDestination` |
| Time | All hops share the webhook's `timeoutSeconds` |
| Credential | Sent to the configured host. Sent to another host (name and port) only if the Secret lists it |
| In-cluster Services | A redirect to a Service other than the configured one is refused |

When the credential may not be sent, the redirect is still followed without it, and the endpoint decides.

## Limits

| Limit | Value | When exceeded |
|---|---|---|
| One webhook | `timeoutSeconds` | `Timeout` |
| All namespaced calls in one phase | 30 s | Unfinished webhooks: `Timeout`, each under its own `failurePolicy` |
| In-flight calls per config namespace, per API server | 50 | `CapacityExceeded`, immediately |

Credential lookup counts towards these times.

## Failure categories

| Category | Cause |
|---|---|
| `Timeout` | No complete response in time |
| `Connection` | DNS lookup or dial failed |
| `TLS` | Handshake or certificate verification failed |
| `HTTPStatus` | Any status other than 200, or a redirect that is not followed. Includes the code |
| `MalformedResponse` | Not a valid v1 review, wrong UID, too large, or undecodable patch |
| `RefusedDestination` | A destination or redirect rule |
| `CredentialUnavailable` | The Secret or key is missing, invalid, withdrawn or not published for this use |
| `CapacityExceeded` | The in-flight limit |

This set is closed. It is used in errors, status, events, metrics and audit.

## Namespace objects

For CREATE and UPDATE of a covered Namespace:

- Only permitted label and annotation keys can be added or changed. Anything else is discarded with a warning such as `payments-prod/labels/ns.payments.example: ignored changes to Namespace fields: metadata.labels[pod-security.kubernetes.io/enforce]`.
- A denial or failed call never blocks the request. It produces a warning and an audit entry.
- An UPDATE that changes the team label is sent to both the old and the new team's webhooks.
- DELETE and subresources are not covered.

## Pods from requesters exempt from Pod Security

If a namespaced webhook's change introduces a violation of the namespace's enforced level, the request is rejected, even though the requester is exempt. Containers and volumes that the webhook did not touch are not held against it. One that it adds or alters must comply by itself.
