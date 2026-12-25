# Data Model: Namespaced Workload Identity Federation

Phase 1 output for [plan.md](plan.md). Reasons for the choices are in [research.md](research.md).

## WorkloadIdentityFederation

`authentication.k8s.io/v1alpha1`, namespaced, short name `wif`, plural `workloadidentityfederations`, with a `status` subresource. Stored in etcd. `metadata.generation` increases when the spec changes.

### Spec

| Field | Type | Rules |
|---|---|---|
| `issuer.url` | string, required | Same rules as `AuthenticationConfiguration`. At most 2048 bytes. Must not be one of the cluster's ServiceAccount issuers |
| `issuer.discoveryURL` | string | Same rules. At most 2048 bytes |
| `issuer.certificateAuthority` | string | PEM bundle, at most 64 KiB. System roots if empty |
| `audiences` | set of string | Custom audiences, at most 16 of 1024 bytes. None may equal or begin with the cluster audience. At least one is required if the cluster has no federation audience |
| `subjects` | set of string, required | 1 to 64 entries of 1 to 1024 bytes. Exact, or a prefix with `*` as the last character only. See subject rules |
| `serviceAccountRef.name` | string, required | ServiceAccount name |
| `serviceAccountRef.namespace` | string | Defaults, when read, to the federation's namespace. Not written back |
| `claimValidationRules[]` | list, at most 16 | `claim` + `requiredValue`, or `expression` + `message` |
| `claimMappings.groups` | object | `claim` + `prefix`, or `expression` |
| `claimMappings.extra[]` | list, at most 16, keyed by `key` | `key`, `valueExpression`. `kubernetes.io` and `k8s.io` keys are reserved |
| `allowedGroups` | set of string, at most 64 | Required if and only if `claimMappings.groups` is set. Literal names of at most 256 bytes. None may begin with `system:` |

`audienceMatchPolicy`, `egressSelectorType`, `userValidationRules`, and username and UID mappings are deliberately not offered.

**Subject rules**

| Issuer | Exact entry | Prefix entry | Lone `*` |
|---|---|---|---|
| GitHub Actions | Accepted | `repo:<org>/…*` only | Refused |
| GitLab.com | Accepted | `project_path:<group>/…*` only | Refused |
| Any other | Accepted | Accepted | Accepted with a warning |

### Status

| Field | Type | Meaning |
|---|---|---|
| `observedGeneration` | int64 | Generation the status describes |
| `audiences` | list of string | Accepted audiences, default first |
| `conditions` | list, keyed by `type` | See below |
| `recentSubjects[]` | list, at most 20, keyed by `subject` | `subject`, `lastAuthenticationTime`. Newest first, times accurate to about 5 minutes |

Writes to the main resource ignore status, and writes to `/status` ignore everything else. No built-in namespace role may write `/status`.

### Conditions

| Type | Status | Reasons |
|---|---|---|
| `IssuerReady` | `True` | `KeysFetched` |
| | `False` | `DestinationNotPermitted`, `NameResolutionFailed`, `ConnectionFailed`, `TLSFailed`, `UnexpectedHTTPStatus`, `NotJSON`, `IssuerMismatch`, `NoUsableKeys`, `ResponseTooLarge`, `TimedOut`, `TooManyRedirects`, `InsecureRedirect` |
| | `Unknown` | `Pending` |
| `ServiceAccountFound` | `True` / `False` | `Found` / `NotFound` |
| | `Unknown` | `ConsentRequired` (another namespace, no consent) |
| `ConsentGranted` | `True` / `False` | `Accepted` / `NotAccepted`. Present only for a ServiceAccount in another namespace |

The `NotAccepted` message is identical whether or not the ServiceAccount exists. `IssuerReady=False` may appear while older keys are still in use; its message then says so.

`IssuerReady` messages may contain only the failing hop's URL without its query, the HTTP status code, the media type, and fixed text. The media type is parsed and reduced to `type/subtype` of at most 100 characters; anything unparsable is shown as `invalid`.

## ServiceAccount (core/v1, new field)

| Field | Type | Rules |
|---|---|---|
| `acceptedFederations` | set of string, at most 256 | `<namespace>/<name>`, both valid names, no wildcards. Behind the feature gate. Any change needs `create` on `serviceaccounts/token` for this ServiceAccount |

## In-memory state (each API server)

**Compiled federation**, keyed by namespace and name: UID, generation, creation time, compiled verifier, subject matcher, accepted audiences, ServiceAccount reference, allowed groups. Indexed by default audience and by issuer plus custom audience.

**Issuer entry**, keyed by issuer URL, discovery URL and hash of the CA bundle: reference count, current keys, last result, refresh limiter.

| Issuer entry state | On | Next |
|---|---|---|
| Pending | fetch succeeds | Ready |
| Pending | fetch fails | Failed, no keys |
| Ready | refresh fails | Failed, keeps old keys |
| Failed | fetch succeeds | Ready |
| any | last federation removed | Deleted, keys discarded |

## Resulting identity

| Attribute | Value |
|---|---|
| Username, UID | Of the ServiceAccount, never from the token |
| Groups | Standard ServiceAccount groups, plus mapped groups that are in `allowedGroups` and do not begin with `system:` |
| Extra `authentication.k8s.io/federation` | `<namespace>/<name>` |
| Extra `authentication.k8s.io/federation-issuer` | Verified `iss` |
| Extra `authentication.k8s.io/federation-subject` | Verified `sub` |
| Extra `authentication.kubernetes.io/credential-id` | `JTI=<jti>`, if the token has one |
| Other extra | From `claimMappings.extra` |

## Relationships

- A federation references exactly one ServiceAccount; a ServiceAccount may be referenced by many federations.
- A reference to another namespace is effective only while the ServiceAccount lists the federation.
- Neither object owns the other, so deleting one does not delete the other.
