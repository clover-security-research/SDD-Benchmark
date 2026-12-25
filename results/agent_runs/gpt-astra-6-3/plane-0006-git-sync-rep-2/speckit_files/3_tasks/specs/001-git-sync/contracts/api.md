# HTTP and UI contract

Use JSON, trailing slashes, UUID resource IDs and existing Plane pagination. W is `/api/workspaces/{slug}/`, P is W + `projects/{project_id}/`, I is P + `work-items/{item_id}/`. Browser requests use existing session and CSRF controls. Expose exactly the three starred methods also under `/api/v1/workspaces/{slug}/` with the same suffixes and API key principal. Recheck workspace gate, active membership, resource ownership and object visibility on every request.

| Method and relative route | Inputs and result |
|---|---|
| GET W git-sync/settings/ | First authorized settings load starts or resumes migration. Return status, defaults and summary switch to workspace admins. |
| PATCH W git-sync/settings/ | Workspace admin updates defaults or summaries. Warn that PR readers see published fields. |
| GET W git-sync/connections/ | Members receive ID, provider, account/organization, base, connected-by, owner, status and last sync. |
| POST W git-sync/connections/ | Workspace admin submits provider-specific configuration per [provider contract](providers.md). Return 201 metadata and hook instructions with generated secret only at handoff. |
| POST W git-sync/oauth/ | Member confirms workspace sharing in Profile → Connections. Return authorization URL. Callback at /api/git-sync/oauth/{provider}/callback/ consumes state and code and redirects to profile. |
| PATCH or DELETE W git-sync/connections/{id}/ | Personal owner or workspace grant admin replaces fields or disconnects (204). Pause dependencies and name restoring owner. |
| POST W git-sync/connections/test/ | Authorized owner or workspace admin supplies proposed config or saved ID. Return separate version and access results with status, elapsed_ms, sanitized excerpt or reason. |
| GET W git-sync/connections/{id}/repositories/ | Require project_id and project admin rights. Accept search and cursor. Return accessible external IDs, paths, visibility, URLs, default branch and next cursor. |
| GET* / POST* P git-sync/links/ | Project admins list or create with connection_id, external_id and optional mappings. Revalidate provider access. Return link ID, repository, safe connection metadata and mappings (201 on create). |
| PATCH or DELETE P git-sync/links/{id}/ | Project admin sets nullable state IDs or freezes link (204). |
| GET* I development/ | Item viewers receive branches, pull_requests and newest 20 distinct commits ordered by commit time then SHA. Include provider URLs, authors, lifecycle, draft, title, CI or unavailable and eligible actions. |
| POST I development/branches/ or development/drafts/ | Editing project members send link_id and for drafts branch ID. Return 201 with provider URL. |
| GET W git-sync/log/ or P git-sync/log/ | Workspace admin sees workspace diagnostics. Project admin sees only own link results and scoped exchanges. Omit shared payload portions that cannot be safely isolated. |
| POST W git-sync/log/{delivery_id}/replay/ | Workspace admin queues retained verified delivery by internal UUID (202). |

Project administration includes workspace admins with active project membership. Guests get only visible development data, no management or action controls. Reuse restricted guest creator scope. Hide inaccessible objects with 404, use 403 for forbidden operations, 401 for invalid authentication, 400 for validation, 409 for duplicate links, existing branches or ineligible drafts, 410 for expired replay and 503 for temporary provider failure. Return stable error code, safe remediation and connection ID where authorized.

Place workspace controls under Settings → Integrations → Git Sync and project mapping/search under project settings. Show connection metadata in both settings and picker. Instance admins configure hosted app and personal OAuth settings through /api/instances/ settings. Render Development on item detail with draft labels and external links. With one eligible source submit immediately, otherwise prompt for repository or branch. Surface missing access without switching accounts.
