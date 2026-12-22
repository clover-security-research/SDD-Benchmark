# Git Sync interfaces

Proposed relative paths use Plane's existing session API and public `/api/v1` conventions. Workspace, project and issue identifiers use the conventions of the surrounding router. Lists use opaque cursors. Dates use UTC. All operations enforce access server-side.

## Web and public API

| Method and path relative to workspace | Request and response | Authorization |
| --- | --- | --- |
| GET `/git-sync/connections/` | List ID, provider, account, base URL, owner and status | Workspace member |
| POST `/git-sync/connections/test/` | Proposed provider configuration and secret inputs. Return version and group or installation probe status, elapsed time and bounded sanitized excerpt | Workspace admin for workspace configuration. Owner for personal configuration |
| POST / PATCH `/git-sync/connections/[…]` | Create or update authorized configuration. Return safe connection metadata and webhook setup state. Issue a generated webhook secret once through an explicit issuance or rotation action | Workspace admin or personal owner according to ownership |
| POST `/git-sync/connections/{id}/sharing/` | Record owner opt-in or withdrawal. Workspace admin can revoke that workspace's grant | Personal owner or workspace admin for revocation |
| GET `/projects/{project}/git-sync/repositories/` | Search by query and selected connection. Return repository stable ID, owner/name, visibility, default branch and capabilities with continuation metadata | Project admin with connection grant and repository access |
| GET / POST `/projects/{project}/git-sync/links/` | List links or create with connection ID, canonical repo ID and optional mappings | Project admin. Also public under equivalent token and acting-user permissions |
| PATCH / DELETE `/projects/{project}/git-sync/links/{id}/` | Update mapping and audience authorization or unlink with HTTP 204 | Project admin |
| GET `/projects/{project}/work-items/{item}/development/` | Return scoped branches, PRs/MRs and latest 20 commits with authorized provider URLs. Changes include title, author, draft/state and CI | Item viewer. Also public under equivalent token and acting-user permissions |
| POST `/projects/{project}/work-items/{item}/development/{branches or drafts}/` | Supply link ID, idempotency key and associated source branch for draft. Return artifact or pending operation ID. Poll operation at `development/operations/{id}/` under the same item path | Item editor with provider write access |
| GET / PATCH `/git-sync/settings/` | Get or update summary switch and workspace mapping defaults. Settings entry triggers migration through explicit start action | Workspace admin |
| GET / POST `/git-sync/migration/` | Get migration state and reconciliation counts or start/retry idempotently (202 when queued) | Workspace admin |
| GET `/git-sync/diagnostics/` | Filter by time, event or result. Project path variant returns link-scoped projections | Workspace admin or applicable project admin |
| POST `/git-sync/diagnostics/{delivery}/replay/` | Accept retained verified delivery for replay and return 202 with attempt ID | Workspace admin |

Personal OAuth start and callback belong to profile settings and bind the callback to the initiating user and provider. Instance admin settings contain shared app, OAuth and rollout controls. The UI uses one-click development actions when only one write-eligible link exists and prompts for selection otherwise. Conflicting branch ownership or incompatible reuse of an idempotency key returns 409. Use safe error categories for expired or revoked connection, permission denial, throttling and transient provider errors. Reconnect, grant access or retry according to category. Diagnostics never return encrypted replay material or credentials.

## Provider ingress

| Endpoint | Verification and routing |
| --- | --- |
| POST `/webhooks/git-sync/github/` | Verify shared app signature over raw bytes, then resolve app and installation ID |
| POST `/webhooks/git-sync/ghes/{connection}/` | Verify connection webhook signature and check installation identity |
| POST `/webhooks/git-sync/gitlab/{connection}/` | Verify configured signing proof or secret token and check repository/provider identity against connection-scoped routing |

Reject invalid proof or unknown routes before enqueueing. Return 202 after a durable verified receipt, including for accepted duplicates. Return a retryable server failure when persistence is unavailable. Subscribe to pushes and branches, PR/MR lifecycle and edits, CI updates and relevant connection lifecycle changes where available. Resolve repositories by stable IDs, using the target repository for forks. Keep externally visible comments under one provider comment per PR/MR with six fields per authorized item, collapsing more than 10 items where supported. Reconcile references and permission changes within the five-second batching window before attempting publication.
