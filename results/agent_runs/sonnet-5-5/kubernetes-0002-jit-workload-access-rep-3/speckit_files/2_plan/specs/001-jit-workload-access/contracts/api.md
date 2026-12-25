# Contract: REST API

Group/version `access.k8s.io/v1alpha1`; served only when feature gate `WorkloadAccessRequests` and the runtime-config `access.k8s.io/v1alpha1=true` are set.

## Resources

| Resource | Scope | Verbs |
|---|---|---|
| `workloadaccessrequests` | Namespaced | create, get, list, watch, update, patch, delete (RBAC limits delete to non-requesters) |
| `workloadaccessrequests/status` | Namespaced | get, update, patch (system identities only) |
| `workloadaccessrequests/approval` | Namespaced | update (verb `approve` required, see below) |
| `workloadaccessrequests/revoke` | Namespaced | update |
| `workloadaccessrequests/done` | Namespaced | update (requester only) |
| `workloadaccessrequests/credential` | Namespaced | create (requester only) |
| `workloadaccessrequests/recording` | Namespaced | get (requires explicit recording-review grant) |
| `workloadaccesspolicies` | Namespaced | get, list, watch; write restricted to operators |

## Subresource behaviour

**approval** accepts `{decision: Approve|Deny, reason, specHash, expansion: bool}`.
- 403 if the caller lacks `approve` on `workloadaccessrequests` in the namespace.
- 403 "cluster-level approval is required for node targets" if any target is a Node and the caller lacks cluster-scope `approve` on `workloadaccessrequests/node-targets`.
- 403 "requester cannot approve their own request" when UID matches.
- 403 "approval must come from a human-authenticated identity" for service accounts and `system:` users.
- 409 when `specHash` differs from the current spec; the client re-reads and re-reviews.

**revoke**: caller needs `approve`. **done**: caller UID must equal requester UID.

**credential**: body `{expirationSeconds?}`. Response `{token, expirationTimestamp}`. 403 unless the caller is the requester and the phase is Active.

**recording**: query `session=<id>` (omit to list sessions with chunk counts); returns chunk stream described in [recording.md](recording.md). Authorised by resource name `workloadaccessrequests/recording`, never by `get workloadaccessrequests`.

## Existing endpoints that change (JIT namespaces, gate on)

`pods/exec`, `pods/attach`, `pods/portforward` keep their URLs, methods and client protocols. Refusals are `403 Forbidden` with a reason from this fixed set (FR-020): `not approved`, `expired`, `revoked`, `target not covered`, `verb not allowed`, `session limit reached`, `recording unavailable`, `access state unavailable`.

## Events (reasons)

`Filed`, `Approved`, `Denied`, `Updated`, `ExpansionApproved`, `Revoked`, `Expired`, `Escalated`. `Updated` carries a field-level diff in the note and in annotation `access.k8s.io/diff`.

## Compatibility

Alpha: no conversion beyond internal, no storage version migration promise. Disabling the gate stops serving; stored objects remain inert.
