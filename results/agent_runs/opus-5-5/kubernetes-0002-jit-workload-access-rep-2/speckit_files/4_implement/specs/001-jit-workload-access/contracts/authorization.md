# Contract: Authorization, Session Admission, Credentials and RBAC

## 1. Authorizer chain (gate on)

```text
[WorkloadAccessCredentialGuard] → <configured chain: Node, RBAC, webhooks, ...> → [WorkloadAccess]
```

| Authorizer | Position | Possible decisions | Rule |
|------------|----------|--------------------|------|
| `WorkloadAccessCredentialGuard` | first | `Deny`, `NoOpinion` | If the user is in group `system:workloadaccess-credentials`: `NoOpinion` for `get`/`create` on `pods/exec`, `pods/attach`, `pods/portforward`, and `Deny` (`request credentials can only open sessions covered by their request`) for everything else. Every other user gets `NoOpinion`. |
| `WorkloadAccess` | last | `Allow`, `NoOpinion` | `Allow` iff the namespace is JIT (or is `kube-workload-access`) **and** the resource is `pods/exec\|attach\|portforward` with verb `get`/`create` **and** some Usable request of this user (or the request named by the credential) Covers(pod, verb). Otherwise `NoOpinion` with a reason from §3. It returns `NoOpinion` when the context carries the `WithoutJIT` marker. |

Both implement `authorizer.Authorizer` and the `ConditionsAwareAuthorize` interface (unconditional decisions). Neither can `Deny` a non-credential user, so nothing existing authorization allows is ever refused (FR-003).

## 2. Session gate (pod `Connect` handlers)

Order inside `ExecREST`/`AttachREST`/`PortForwardREST.Connect`, after the existing `ensureAuthorizedForVerb`:

1. If the gate is off or the namespace is not JIT → existing behaviour.
2. Re-authorize with the `WithoutJIT(ctx)` marker. If that allows and the user is not a credential identity → existing behaviour (standing access, not recorded).
3. If the request is not a WebSocket upgrade → 403 *client too old* (§3).
4. Quorum GET the candidate requests: the request named by the credential, or else the caller's Usable requests that cover the target, in name order. Re-check everything. Claim a session number by CAS on `status` (retry on conflict; enforces `maxSessions`).
5. Write recording chunk 0. If that fails → 503 *recording unavailable*. The claimed number is kept and marked `endTime=now` with reason `RecordingFailed`, so numbers are never reused.
6. Add audit annotations to the pod subresource request (FR-052):
   - `workloadaccess.k8s.io/request: <ns>/<name>`
   - `workloadaccess.k8s.io/request-uid`
   - `workloadaccess.k8s.io/session: <n>`
   - `workloadaccess.k8s.io/approver: <username>`
   - `workloadaccess.k8s.io/credential-id: <id or empty>`
   - `workloadaccess.k8s.io/on-behalf-of: <requester>`
7. Register with the `SessionTracker`. Return the translator or tunneling handler with the recorder observer and a cancellable context attached.

## 3. Session refusal messages (FR-027), returned as `403 Forbidden` unless noted

| Reason label (metric) | Message |
|-----------------------|---------|
| `no_active_request` | `namespace "<ns>" requires an approved workload access request for <verb>; file one with: kubectl access request <ns>/<pod> --verb=<verb> --reason=...` |
| `verb_not_approved` | `workload access request "<name>" does not approve <verb> (approved: <verbs>)` |
| `target_not_covered` | `workload access request "<name>" does not cover pod "<pod>"` |
| `session_limit_reached` | `workload access request "<name>" has reached its session limit (<n> of <n> used)` |
| `request_ended` | `workload access request "<name>" is <Expired\|Revoked\|Denied>` |
| `expansion_pending` | `the requested scope is awaiting re-approval on workload access request "<name>"; the previously approved scope remains usable` |
| `recording_unavailable` (503) | `session recording unavailable; workload access sessions cannot run unrecorded, retry shortly` |
| `state_unverifiable` (503) | `workload access state cannot be verified yet; retry in a few seconds` |
| `client_unsupported` | `workload access sessions require a WebSocket-capable client (kubectl v1.31 or newer)` |
| `not_requester` | `workload access request "<name>" belongs to <requester>; only they may use it` |

When open sessions are closed (FR-025), the client gets a final stderr or close message: `session closed: workload access request "<name>" <expired|was revoked|no longer covers this target|was deleted|recording failed>`.

## 4. Request credential token

- Format: `k8swac.<base64url(requestUID)>.<base64url(32 random bytes)>`, sent as `Authorization: Bearer ...`.
- Authenticator output:

  ```yaml
  username: system:workloadaccess:<namespace>:<request-name>
  uid: <credentialID>
  groups: [system:workloadaccess-credentials, system:authenticated]
  extra:
    workloadaccess.k8s.io/request-uid: [<uid>]
    workloadaccess.k8s.io/credential-id: [<id>]
    workloadaccess.k8s.io/on-behalf-of-username: [<requester username>]
    workloadaccess.k8s.io/on-behalf-of-uid: [<requester uid>]
  ```

- It is rejected (401) if:
  - the prefix is not `k8swac.`
  - the request cache is unsynced
  - no request has that UID
  - the hash does not match
  - the credential has expired
  - the request is not Usable

  The service-account authenticator never accepts this token (it is not a JWT) (FR-043).

## 5. Approval-time authorization checks (in the `approval` REST handler)

1. RBAC: `create` on `workloadaccessrequests/approval` in the namespace (done by the generic handler).
2. Self-approval (FR-011): refuse if `approver.username == requester.username` or (`approver.uid != ""` and `approver.uid == requester.uid`). Credential identities are already denied by the guard.
3. For each `Node` target: `authorizer.Authorize({user, verb: approve, apiGroup: workloadaccess.k8s.io, resource: nodetargets, namespace: "", name: <node>})` must return Allow (FR-015).
4. Policy re-check (admission plugin).

## 6. Bootstrap RBAC

| ClusterRole | Aggregates to | Rules |
|-------------|---------------|-------|
| `workload-access-requester` (new, user-facing) | — (bind per namespace) | `workloadaccessrequests`: `create, get, list, watch, update, patch`; `workloadaccessrequests/revocation`: `create`; `workloadaccessrequests/credential`: `create`; `workloadaccesspolicies`: `get, list, watch` |
| `system:aggregate-to-admin` (extended) | `admin` | Everything in requester, plus `workloadaccessrequests`: `delete`; `workloadaccessrequests/approval`: `create`; `workloadaccessrecordings`: `get, list, watch`; `workloadaccesspolicies`: `create, update, patch, delete` |
| `system:aggregate-to-view` (extended) | `view` (and therefore `edit` and `admin`) | `workloadaccessrequests`, `workloadaccesspolicies`: `get, list, watch` |
| `system:workloadaccess:node-approver` (new, unbound) | — | `nodetargets.workloadaccess.k8s.io`: `approve` (bind with a ClusterRoleBinding) |
| `system:controller:workloadaccess-controller` | — | requests: `get, list, watch`; requests/status: `update, patch`; recordings: `list, watch, delete`; pods in `kube-workload-access`: `create, get, list, watch, delete` (namespace Role); namespaces `kube-workload-access`: `get, update, patch` (resourceNames); events: `create, patch` |

No bootstrap role grants `workloadaccessrequests/status`, `workloadaccessrecordings` `create/update/patch/delete`, or anything in `kube-workload-access` to users (FR-046, FR-029, FR-037). These rules are added only when the gate is on. With the gate on, the policy fixtures in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata` are regenerated.
