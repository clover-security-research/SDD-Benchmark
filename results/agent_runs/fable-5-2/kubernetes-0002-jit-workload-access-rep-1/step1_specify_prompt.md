/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/kubernetes.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Just-in-Time Workload Access (`WorkloadAccessRequest`)

**Status:** Approved for implementation — target KEP Alpha in v1.39 (feature gate `WorkloadAccessRequests`, off by default)
**Owners:** PM: R. Adeyemi · Eng lead: K. Sato (sig-auth, with sig-node and sig-cli liaisons) · Design/UX: L. Moreau · Enhancements shepherd: T. Brandt
**Last design-partner review:** 2026-11-24
**One-line summary:** A built-in request/approve workflow that gives engineers time-bound `exec`, `attach` and `port-forward` access to production workloads (and to nodes during node-level incidents), with every session recorded, so platform teams can remove standing shell access from production namespaces without slowing down incident response.

---

## 1. Background & problem

Almost every platform team we talk to wants the same thing: nobody has a standing shell into production, but on-call engineers can still get one quickly when something is on fire. Today Kubernetes offers only RBAC, which is standing by construction: either a group has `pods/exec` in a namespace or it doesn't. Teams fill the gap with external bastions (Teleport, Boundary, home-grown "break-glass" bots that create and delete RoleBindings), and every one of them reimplements approval, expiry and session capture slightly differently and outside the cluster's own audit trail.

Asks from the 2026-H2 design-partner calls:

- **Helios Bank** (regulated, PCI and DORA scope): "Our auditors want two things: no standing production exec, and a recording of every production session tied to a named approver. Today that's a bastion plus a spreadsheet. We want one approval to mean one session."
- **Northwind Logistics** (2,400-node shared platform, ~90 teams, namespace-per-team): "Our developers have `view` in prod. When they get paged, the platform on-call has to hand-create a RoleBinding. We want teams to approve their own people without us in the loop."
- **Umbra Robotics** (shared GPU research clusters): "Half our incidents are node-level — a wedged driver, a full disk on one node. Teams need to look at the node their jobs are on without filing a ticket with the platform team."
- **Kestrel Health** (managed-Kubernetes customer, internal web console): "Our engineers don't use kubectl in production; they use our web terminal. Whatever you build has to work for a terminal service holding a credential on the engineer's behalf."

**Motivating metric.** Across Northwind and Helios, 31% of P1 incidents in H2 had more than 15 minutes between page and first shell, almost all of it spent waiting for someone with cluster-level rights to grant access. Northwind counted 1,140 hand-made "temporary" RoleBindings in prod in H2; 212 were never removed.

---

## 2. Goals & non-goals

### Goals

- **G1.** In a namespace that opts in, no engineer has standing `exec`, `attach` or `port-forward` access to workloads; access exists only through an approved `WorkloadAccessRequest` and ends when the request expires or is revoked.
- **G2.** Every request is approved by a person other than the requester before any access is granted (four-eyes), and the approval is attributable to a named human in the audit log.
- **G3.** Teams approve access to their own namespaces without the platform team in the loop.
- **G4.** Every session opened under a request is recorded and attributable to the request, the requester and the approver.
- **G5.** Fast incident response: a request can be filed, approved and used in under two minutes, and a session in progress is not interrupted by routine bookkeeping.
- **G6.** Works for kubectl and for terminal services (web consoles, runbook bots) acting for an engineer.

### Non-goals

- **N1.** We do not replace RBAC. Namespaces that don't opt in behave exactly as today.
- **N2.** No new node-side component in Alpha. Everything lives in kube-apiserver and kube-controller-manager.
- **N3.** No built-in chat or paging integrations beyond Kubernetes Events and the notification hook in §11; Slack/PagerDuty bridges are ecosystem work.
- **N4.** No keystroke-level command filtering or DLP on sessions.

---

## 3. Personas & access

- **Cluster operator (`cluster-admin`).** Enables the feature gate and the authorizer, owns apiserver and controller-manager configuration, labels namespaces into JIT mode. Fully trusted.
- **Namespace admin / team lead.** Holds the built-in `admin` role in one or more team namespaces. Approves their team's requests. Not trusted at the cluster level — the usual soft multi-tenant boundary; one team lead must not be able to affect another team's workloads.
- **Engineer (requester).** In JIT namespaces holds `view` plus the new `workload-access-requester` role. Files requests, uses approved access, keeps their request up to date during an incident.
- **Stakeholder / teammate.** Holds `view` in the namespace (support, SRE from neighbouring teams, incident commanders). Follows what is happening during an incident.
- **Terminal service.** A web console or runbook bot (Kestrel's console, Northwind's `incident-bot`) that opens sessions on an engineer's behalf with a credential the engineer obtained for their request.

---

## 4. User stories

1. As an **engineer** paged at 03:00, I run `kubectl access request -n payments --pod payments-api-7f9c --verb exec --for 30m --reason "INC-4821 latency"`, my team lead approves from their phone, and I `kubectl exec` in.
2. As a **team lead**, I see pending requests with `kubectl access list -n payments`, approve with `kubectl access approve`, and revoke with `kubectl access revoke` when the incident is closed.
3. As an **engineer** whose incident turned out to involve the worker pods too, I add them to my request and extend it by an hour without filing a new one and waiting again.
4. As a **Helios compliance officer**, I require single-session requests in our cardholder-data namespaces: one approval, one recorded session.
5. As an **Umbra researcher**, my training job is stuck on node `gpu-a17`; I request node access, my team lead approves, and I get a shell on the node to look at the driver logs.
6. As an **incident commander** with `view`, I replay what the responder did during the incident while writing the post-incident review.
7. As a **Kestrel engineer**, I click "Request access" in our web console; after approval the console opens a terminal for me using a credential minted for my request.

---

## 5. Concepts

- **`WorkloadAccessRequest`** (namespaced, `access.k8s.io/v1alpha1`). One object is both the request and, once approved, the grant — the same shape as `CertificateSigningRequest`, so approval tooling and mental model carry over.
- **JIT namespace.** A namespace labelled `access.k8s.io/mode=jit` by the cluster operator. The cluster operator removes standing `pods/exec|attach|portforward` from the team's RBAC in these namespaces as part of onboarding (we ship a migration guide).
- **Session.** One `exec`, `attach` or `port-forward` stream opened under an approved request.
- **Recording.** The captured stdin/stdout/stderr (exec, attach) or connection metadata (port-forward) of one session.
- **Grant token.** A short credential minted for an approved request so a terminal service can open sessions for the engineer (§9).

---

## 6. Functional requirements

### 6.1 Filing a request

- **FR-1.** Any user with `create` on `workloadaccessrequests` in a namespace can file a request. `spec.requester` is set by the apiserver from the authenticated user (username, UID, groups) and cannot be set by the client.
- **FR-2.** `spec.targets` is a list of targets. A target is a Pod name, a workload (`Deployment`, `StatefulSet`, `DaemonSet`, `Job`) whose current and future pods are covered, or a Node (§6.5).
- **FR-3.** `spec.verbs` ⊆ {`exec`, `attach`, `portforward`}. `spec.duration` defaults to 1h; the maximum is 8h.
- **FR-4.** `spec.reason` is free text; `spec.incidentRef` and `spec.severity` (`sev1`–`sev4`) are optional and shown to approvers.
- **FR-5.** `spec.maxSessions` (optional) limits how many sessions may be opened under the request. Unset means unlimited within the duration. Namespaces can require a value through `WorkloadAccessPolicy` (§10.3).

### 6.2 Approval

- **FR-6.** A request is approved or denied through the `workloadaccessrequests/approval` subresource, exactly as for CSRs. Approving requires the `approve` verb on `workloadaccessrequests/approval` in the request's namespace; we aggregate that into the built-in `admin` role.
- **FR-7.** The approver must be a different user (by UID) from `spec.requester`. The apiserver rejects a self-approval.
- **FR-8.** On approval the apiserver sets the `Approved` condition with `approvedBy` (username, UID) and `approvedAt`. The request is active from `approvedAt` until `approvedAt + spec.duration`.

### 6.3 Keeping a request current during an incident

- **FR-9.** Incidents change shape, and refiling costs exactly the minutes G5 is trying to save. The requester can update their request while it is active: add or remove targets, change verbs, and extend or shorten `spec.duration` up to the 8h maximum. The `workload-access-requester` role therefore includes `update` and `patch` on `workloadaccessrequests`.
- **FR-10.** An update to an active request takes effect immediately and does not interrupt open sessions. Every update emits a `RequestUpdated` Event on the request with a field-level diff, and approvers see the diff in `kubectl access describe`.
- **FR-11.** The requester can mark the request complete (`kubectl access done`), which revokes it.

### 6.4 Using access

- **FR-12.** While a request is active, its requester can `exec`, `attach` and `port-forward` to pods covered by `spec.targets` with the verbs in `spec.verbs`, using ordinary kubectl commands — no new client flags.
- **FR-13.** When `spec.maxSessions` is set, a new session is refused once that many sessions have been opened under the request.
- **FR-14.** Revocation (`kubectl access revoke`, or FR-11) ends access: no new sessions are admitted and the apiserver closes open sessions of that request within 30 seconds. Expiry behaves the same way.

### 6.5 Node targets

- **FR-15.** For node-level incidents a request may target a Node. Node targets only allow `exec` and `attach`.
- **FR-16.** Teams debug the nodes their own workloads run on without the platform team in the loop (G3, Umbra ask). A node target is approvable by an approver of the request's namespace when, at approval time, the node is running at least one pod from that namespace. If no pod from the namespace is on the node, the request needs approval from the cluster operator (`approve` on `workloadaccessrequests/approval` cluster-wide).
- **FR-17.** On approval of a node target, the access controller creates a node debug pod for the request (§8.3) and the requester execs into it under the request, like any other target.

### 6.6 Recordings

- **FR-18.** Every session under a request is recorded (G4). Exec and attach record stdin, stdout and stderr with timestamps; port-forward records connection open/close, port and byte counts.
- **FR-19.** `kubectl access replay <request> [--session N]` replays a recording in the terminal with original timing.
- **FR-20.** Recordings are part of the request's history and are readable by anyone who can read the request, so teammates and incident commanders can follow and review the incident (user story 6). Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role.
- **FR-21.** Recordings are retained for 30 days after the request ends (configurable by the cluster operator), then garbage-collected with the request.

---

## 7. Architecture

```
kubectl / terminal service
        │  exec | attach | portforward
        ▼
kube-apiserver ── authn ──► authz chain: Node → WorkloadAccess → RBAC → Webhook
        │                                   │ (informer on WorkloadAccessRequests)
        │ streaming proxy (existing)        │
        ├── SessionRecorder (new, tees the proxied stream)
        ▼
     kubelet ──► container runtime

kube-controller-manager: workload-access-controller (expiry, revocation, node debug pods, recording GC)
```

### 7.1 `WorkloadAccess` authorizer

- New authorizer type `WorkloadAccess` in `AuthorizationConfiguration`, placed after `Node` and before `RBAC`. It only ever returns `Allow` or `NoOpinion`; RBAC and webhooks behave as today.
- For a `create` on `pods/exec`, `pods/attach` or `pods/portforward` in a JIT namespace, it looks up active requests for the user from a shared informer and returns `Allow` if one covers the target pod and verb. Workload targets are resolved through the pod's controller `ownerReference` chain.
- `maxSessions` (FR-13) is evaluated here against `len(status.sessions)` on the cached request, so the decision stays an in-memory lookup.

### 7.2 SessionRecorder

- Wraps the existing apiserver streaming proxy for requests allowed by `WorkloadAccess`. It tees the stream into 256 KiB compressed chunks.
- After the upstream connection to the kubelet is established, the recorder appends a session entry to `status.sessions` (index, user, start time, verb, target) through a status update, then writes chunks as they fill. The status update is done off the stream path so a slow etcd write never delays the first prompt (G5); it retries on conflict.
- Recording chunks are stored as `WorkloadAccessRecording` objects named `<request>-s<index>-<chunk>`, where `<index>` is the session's position in `status.sessions` at the time the session started (that is, `len(status.sessions)` as seen by the recorder).

### 7.3 workload-access-controller

- Runs in kube-controller-manager as the `workload-access-controller` service account.
- Sets `Expired` when `approvedAt + spec.duration` passes; on `Expired` or `Revoked` it asks the apiserver to close open sessions (FR-14).
- Creates node debug pods (§8.3), deletes them when the request ends.
- Garbage-collects recordings after retention.

---

## 8. Data model

### 8.1 `WorkloadAccessRequest`

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessRequest
metadata: {name: inc-4821-dana, namespace: payments}
spec:
  requester: {username: dana@northwind.example, uid: "…", groups: [...]}   # set by apiserver
  targets:
  - {kind: Pod, name: payments-api-7f9c}
  - {kind: Deployment, name: payments-worker}
  verbs: [exec]
  duration: 30m
  maxSessions: 1
  reason: "INC-4821 latency"
  incidentRef: INC-4821
  severity: sev2
status:
  conditions: [{type: Approved, status: "True", ...}]
  approvedBy: {username: lee@northwind.example, uid: "…"}
  approvedAt: "2026-11-24T03:02:11Z"
  sessions:
  - {index: 0, user: dana@northwind.example, verb: exec, target: payments-api-7f9c, startedAt: ..., recording: inc-4821-dana-s0}
```

- Validation: `spec.requester` is immutable; `metadata.name` immutable as usual. Status is written only through `/status` (controller, recorder) and `/approval` (approvers).

### 8.2 `WorkloadAccessRecording`

- Namespaced, owned by its request (ownerReference, so it is garbage-collected with it). Fields: `requestName`, `sessionIndex`, `chunk`, `data` (zstd, ≤256 KiB), `startOffset`.
- Served through the `workloadaccessrequests/recordings` subresource (list + get) so `kubectl access replay` needs one call path.

### 8.3 Node debug pods

- Created by the controller in the request's namespace, pinned to the node with `spec.nodeName`, using the same pod template as `kubectl debug node/<name> --profile=sysadmin` (host PID, host network, privileged, host filesystem at `/host`), so engineers get the environment they already know from `kubectl debug`.
- So the pod is admitted in namespaces that enforce the `restricted` Pod Security level, the controller's service account (`system:serviceaccount:kube-system:workload-access-controller`) is added to the shipped default Pod Security admission `exemptions.usernames`.
- Named `wad-<request>-<node>`, labelled with the request, deleted when the request ends.

---

## 9. Grant tokens (terminal services)

- **Endpoint.** `create` on `workloadaccessrequests/token` (requester only, request must be active) returns a JWT for the request. A terminal service sends it as a bearer token to the apiserver.
- **Signing and validation.** Signed by the apiserver's service-account issuer key with audience `access.k8s.io`. Validated by the existing service-account token authenticator path (signature, issuer, audience, `exp`) so there is no new key management. The token authenticates as the requester's username and UID, with the extra `access.k8s.io/request=<ns>/<name>`.
- **Self-describing scope.** The token carries the request's targets and verbs as a `scope` claim. For token-authenticated sessions the `WorkloadAccess` authorizer allows from the token's `scope` claim, so terminal services that sit behind a regional bastion keep working when that apiserver's informer is still catching up after a restart.
- **Lifetime.** Tokens are not reissued when a request is extended (FR-9) — re-plumbing a new credential into a live web terminal mid-incident is exactly what Kestrel asked us to avoid — so `exp` is `approvedAt + 8h`, the maximum a request can ever run.

---

## 10. Permissions & policy

### 10.1 Built-in roles

| Role | Gets |
|------|------|
| `admin` (aggregated) | everything on `workloadaccessrequests` incl. `approve` on `/approval`, `revoke` |
| `workload-access-requester` (new ClusterRole, bound per namespace) | `create`, `get`, `list`, `watch`, `update`, `patch` on `workloadaccessrequests`; `create` on `/token` |
| `view` (aggregated) | `get`, `list`, `watch` on `workloadaccessrequests` and `/recordings` |

### 10.2 What stays as today

- Pods, Secrets, ConfigMaps and the rest of the namespace keep their existing RBAC. The feature never grants anything other than `exec`/`attach`/`portforward` on covered pods.

### 10.3 `WorkloadAccessPolicy`

- Optional, one per namespace, written by the namespace admin: `requireMaxSessions` (forces `spec.maxSessions` on new requests), `maxDuration` (≤ 8h), `allowedVerbs`, `allowNodeTargets` (default `true`).

---

## 11. Notifications & escalation

- Filing, approval, denial, update and revocation each emit a Kubernetes Event on the request; `kubectl access watch` tails them.
- An optional cluster-wide notification hook (operator-configured URL) receives the same events as JSON for chat/paging bridges.
- So a sev1 never waits on a sleeping approver: if a request with `spec.severity: sev1` has had no approval or denial for 10 minutes, the controller approves it as `system:access-escalation` and posts an escalation event so the team lead sees it when they wake up.

---

## 12. Rollout & configuration

- **Feature gate** `WorkloadAccessRequests` (Alpha, default off) on kube-apiserver and kube-controller-manager.
- **Authorizer** enabled by adding `type: WorkloadAccess` to `AuthorizationConfiguration` (operator).
- **JIT mode** per namespace by label `access.k8s.io/mode=jit` (cluster operator; labelling namespaces requires cluster-scoped `update namespaces`).
- **Recording retention** `--workload-access-recording-retention` (default 720h) on kube-controller-manager.
- **Milestones:** KEP merged 2026-12-19 · Alpha code freeze 2027-02-12 · design-partner preview builds 2027-03-01 · v1.39 Alpha 2027-04-14 · Beta target v1.41.

---

## 13. Metrics & logging

- `workload_access_requests_total{result}`, `workload_access_approval_latency_seconds`, `workload_access_sessions_active`, `workload_access_recording_bytes_total`.
- Approval, update, revocation and session start/end are in the apiserver audit log at `Metadata` level, with `access.k8s.io/request` and `access.k8s.io/approved-by` audit annotations on each session's `create pods/exec|attach|portforward` event.

---

## 14. Open questions

1. Should `kubectl access` live in kubectl proper or start as a krew plugin for Alpha? (Leaning: kubectl, behind `KUBECTL_ACCESS=1`.)
2. Do we want a `WorkloadAccessRequestTemplate` for recurring runbook access in Beta?
3. Recording size: is 256 KiB the right chunk size for etcd, or should large sessions spill to an operator-configured object store in Beta?
4. Should `kubectl access replay` support `--speed` and search in Alpha?

---

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---------|---------|-------------|---------|
| Helios Bank | Regulated banking, PCI/DORA | No standing prod exec; one approval = one recorded session | M. Lindgren, Head of Platform Security |
| Northwind Logistics | 2,400-node shared platform, ~90 teams | Teams approve their own access; kill hand-made RoleBindings | A. Osei, Platform Eng Manager |
| Umbra Robotics | Shared GPU research clusters | Node-level debugging without platform tickets | J. Park, Research Infra Lead |
| Kestrel Health | Managed-K8s customer with in-house web console | Works for a web terminal holding a credential for the engineer | S. Novak, Developer Experience |
</prd>
