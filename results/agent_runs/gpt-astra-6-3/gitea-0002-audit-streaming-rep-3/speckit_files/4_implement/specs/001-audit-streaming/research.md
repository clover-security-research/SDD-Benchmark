# Phase 0 research

## Capture and compatibility

**Decision** Use a separate compliance ledger and a mandatory error-returning writer inside models/db.WithTx. Persist first activation and seed policy once from validated settings.

**Rationale** services/audit/event.go exposes void Record and RecordAs. models/audit/audit_event.go omits the database ID from JSON and DeleteOldEvents has no hold predicate. modules/setting/audit.go normalizes negative days to zero. These behaviors must remain compatible for never-enabled installations.

**Alternatives considered** Changing the existing notifier alone cannot reverse committed changes. Backfilling legacy rows would imply unsupported provenance.

## Scope and forwarding

**Decision** Freeze resource ownership at mutation time and deliver independent copies keyed by event and destination revision.

**Rationale** [GitLab audit guidance](https://docs.gitlab.com/development/audit_event_guide/) informs group routing. [GitHub enterprise streaming](https://docs.github.com/en/enterprise-cloud%40latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) informs instance delivery and duplicate handling. Historical owners and stable IDs address transfers and ambiguous receipt.

**Alternatives considered** Current membership joins change history. A single shared offset lets an unavailable receiver block others.

## Delivery infrastructure

**Decision** Adapt services/webhook/deliver.go startup replay and unique queue patterns with dedicated SQL leases, services/cron scans and modules/egress policy for both protocols.

**Rationale** SQL can commit delivery obligations with the event. Go TLS and HTTP support verified names and bounded requests without another broker.

**Alternatives considered** Ordinary webhook payloads and retries lack the required durable disposition and syslog contract. Save-time DNS validation alone goes stale.

## Evidence authority

**Decision** Require an operator-managed append-only witness with conditional writes and independent reads. Protect management evidence even during chain gaps. Use Go standard library SHA-256 on versioned canonical bytes.

**Rationale** A local chain alone loses its reference point after tail deletion. Independent receipts also preserve cleanup explanations beyond local retention.

**Alternatives considered** A local backup under the same administrator and rebuilding hashes from surviving rows cannot establish continuous coverage. The witness adds availability and latency costs. Measure both during acceptance.

## Implementation inventory

| Entry points and acting identity | Authority and effect | Denial or failure exercise |
|---|---|---|
| Password web/API, authenticated user or unknown | services/auth/signin.go UserSignIn, routers/web/auth/auth.go regenerateSession, services/auth/auth_token.go CreateAuthTokenForUserID and RegenerateAuthToken | Invalid credentials, blocked account, stale rotation and unavailable witness before issuance. Session backend writes are external. |
| Web/API repository administrator, Git/SSH authenticated pusher | services/repository/repository.go UpdateRepository, MakeRepoPrivate and PushCreateRepo, collaboration.go AddOrUpdateCollaborator and deleteCollaboration | Invalid access mode, blocked user, visibility rollback and unavailable witness. Git creation and pushes need separate storage reconciliation. |
| Transfer initiator and recipient, site cleanup | services/repository/transfer.go transferOwnership, delete.go DeleteRepositoryDirectly | Collision, wrong recipient, rename failure and deletion rollback. Git and wiki renames have compensation. Notifications and post-commit storage removal lack durable reconciliation. |
| Organization owners, invited users and synchronization jobs | services/org/user.go RemoveOrgUser, team.go AddTeamMember, RemoveTeamMember and UpdateTeam | Last owner, blocked member, concurrent membership and failed SQL. Watch updates run separately. |
| Registry client and cleanup worker | services/packages/packages.go createPackageAndAddFile, AddFileToExistingPackage, RemovePackageVersion, RemovePackageFileAndVersionIfUnreferenced and RemovePackage | Duplicate version, quota refusal and failed blob write. Newly created blobs have cleanup on failure. Registry specialization callbacks require independent reconciliation. |
| Web/API secret administrator, registration token and authenticated runner | services/secrets/secrets.go CreateOrUpdateSecret and deleteSecret, routers/api/actions/runner/runner.go Register and UpdateTask, services/actions/task.go PickTask | Invalid name, absent secret, revoked registration and failed claim. Runner response delivery cannot be rolled back. |
| Site administrators, CLI and directory sync | services/user/update.go UpdateUser and UpdateAuth, routers/web/admin/users.go NewUserPost and bot token handlers | Alternate credentials, role loss and unavailable witness. Token return, mail and CLI output require commit gating. |

The witness interface uses GET /head, POST /prepare, POST /confirm and GET /records/{ordinal} relative to the configured base. Each preparation supplies id, ordinal, previous, digest and optional control. The witness must reject a stale previous head or unresolved prior preparation. The response includes head, ordinal and pending operation ID. Confirmation is idempotent for a matching ID and head and clears pending without advancing ordinal. Historical reads include the original preparation, receipt head and confirmation state.
