# Contract: App event deliveries

Deliveries use the existing webhook sender: `POST` JSON to the app's webhook address, headers `X-Gitea-Event`, `X-Gitea-Event-Type`, `X-Gitea-Delivery`, `X-Gitea-Signature` and `X-Hub-Signature-256` (HMAC-SHA256 with the app's webhook secret), GitHub/Gogs header aliases as for `gitea` webhooks, same retry and redelivery.

## Payload

The repository-webhook payload for the event, plus:

```json
"installation": { "id": 42, "account": { "id": 7, "login": "halvard", "type": "Organization" } }
```

## Subscribable events and required permission

| Event (`X-Gitea-Event`) | Gitea hook events included | Required installation permission |
|---|---|---|
| `push` | push | contents: read |
| `create` / `delete` | create, delete | contents: read |
| `pull_request` | pull_request, _assign, _label, _milestone, _sync, _review_request | pull_requests: read |
| `pull_request_review` | pull_request_review_approved/_rejected/_comment | pull_requests: read |
| `issues` | issues, issue_assign, issue_label, issue_milestone | issues: read |
| `issue_comment` | issue_comment, pull_request_comment | issues: read (issue) / pull_requests: read (PR) |
| `release` | release | releases: read |
| `status` | status | commit_statuses: read |
| `repository` | repository | metadata (always) |
| `member` | collaborator added/removed (repository); team membership added/removed (organization) | metadata for repository; organization_members: read for organization |

Delivery condition (FR-033): app not suspended ∧ installation on the repository owner active ∧ repository covered ∧ event in installation's **accepted** events ∧ required permission in installation's accepted permissions (at least read) ∧ webhook active. Organization `member` deliveries are sent only to installations on that organization with `organization_members: read`, and contain no repository names.

## Lifecycle events (always delivered, FR-035)

| Event | `action` values | Extra fields |
|---|---|---|
| `installation` | `created`, `deleted`, `suspend`, `unsuspend`, `new_permissions_accepted` | `repositories` (for `created` with selected repos), `sender` |
| `installation_repositories` | `added`, `removed` | `repository_selection`, `repositories_added`, `repositories_removed`, `sender` |

`installation.deleted` and `suspend` are sent even though the installation is no longer active. While suspended, no other events are queued; events during suspension are dropped, not replayed.
