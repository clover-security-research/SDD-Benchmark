# Contract: Session Admission, Recording and Closure

## Admission sequence (exec/attach/portforward `Connect`)
1. Authorization has allowed and set the covering request in context. If RBAC allowed with no covering request, skip all of this (non-JIT path, unchanged).
2. **Reserve**: read the request, check `phase=Active`, `now<activeUntil`, `sessionsAdmitted<maxSessions`. Update `status` with `sessions += {index: nextSessionIndex, phase: Admitted, …}`, `sessionsAdmitted++`, `nextSessionIndex++`, using the read `resourceVersion`. On 409, re-read and repeat from the checks. Cap at 10 retries, then 429 `could not reserve a session slot; retry`.
3. **Refuse** with 429 `session limit (N) reached for request <name>` when the limit is hit.
4. Add audit annotations and register the session in the in-process registry.
5. Start streaming. The recording writer starts asynchronously. The prompt does not wait on it.
6. On "established" mark the session `Established`. If connect fails before that, release: `sessionsAdmitted--`, phase `Failed`. The index is not reused.
7. On end write `endTime`, `endReason`, and flush the final recording chunk.

## Fail-closed recording
- The writer has a bounded buffer. Overflow, a failed write after retries, or the byte cap cancels the session. The user sees `session ended: recording could not be stored (<reason>)`, and the session is marked `Terminated` with `endReason=RecordingFailed`.

## Closure
- The registry cancels sessions on revoke or expiry within 5 s of state change and always before 30 s. Narrowing only affects new sessions.

## Replay reader
`GET` recordings by label `access.k8s.io/request=<name>,access.k8s.io/session=<N>` and order by `spec.sequence`. The client sleeps by frame deltas.
