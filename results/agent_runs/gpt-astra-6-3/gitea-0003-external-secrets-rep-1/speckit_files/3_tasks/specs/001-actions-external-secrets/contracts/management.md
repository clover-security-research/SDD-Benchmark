# Owner interfaces

Org → Actions → Secret backends and /api/v1/orgs/{org}/actions/secret-backends share explicit organization ownership checks, Actions and feature gates. Apply normal API organization scopes and web CSRF. Hide disabled routes (404), reject unauthenticated API calls (401) and nonowners (403) before object lookup. Scope every child lookup to its parent.

| Relative route | Operation |
|---|---|
| / | GET paginated summaries, POST create (201) |
| /{id} | GET detail, PATCH supplied fields (200), DELETE including grants (204) |
| /{id}/check | POST reachability check (202), poll detail for result |
| /{id}/grants | GET list, POST create (201) |
| /{id}/grants/{grant} | PATCH replace scope atomically (200), DELETE (204) |
| /audit | GET paginated events filtered by attempt and time |
| /approvals/{task} | POST approve or deny displayed repo, commit and environment for pending attempt (204) |

JSON connection input accepts name, provider (vault or aws), endpoint, region, allow_direct and bindings with repo_id, environment_id (null for none), and provider-specific auth. Vault takes role_id and secret_id. AWS takes role_arn and encrypted-at-rest source access key pair. Omitted auth preserves existing credentials only for unchanged destinations and scopes. Require replacement on rebinding. Return IDs, revision, public settings, configured flags, health and checked_at only. Never prefill credentials.

Grant JSON takes path, key, all_repos or nonempty repo_ids, unrestricted_environments or nonempty environment_ids, and allow_direct. Validate org ownership and exact canonical literals. Reject invalid fields with 422 and duplicates or stale revisions with 409. Use revision preconditions for edits. Forms show latest safe status and grant scope. Owner audit and job summaries use opaque labels only. Job viewers see ordinal and outcome under existing run permissions.
