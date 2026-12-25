# Contract: Management interfaces (web UI, REST, CLI)

Operations on hooks and deliveries, with the permission each one needs. Related: FR-001 to FR-012,
FR-043 to FR-055, [data-model.md](../data-model.md), [research.md](../research.md) R22.

Job path below is the job's URL path (`job/<name>` for top-level jobs, `job/<folder>/job/<name>` for nested).

## Permissions

| Operation | Permission on the job |
|---|---|
| View hooks (no secrets), history, expanded deliveries | `Item.READ` (FR-050) |
| Create, edit, enable or disable, delete, take ownership, regenerate secret | `Item.CONFIGURE` (FR-051) |
| Redeliver a delivery | `Item.BUILD` (FR-052) |
| Change instance-wide webhook settings | Administer (FR-053) |

Every operation that starts a build also checks the owner's permission (FR-035); this is separate from
the caller's permission on the job.

## Web UI routes

| Method | Path (under job URL) | Purpose |
|---|---|---|
| GET | `webhooks/` | Hook list, owner at the top of each hook page, banner for legacy remote-trigger token (FR-058) |
| POST | `webhooks/create` | Create a hook; response shows the secret once (FR-004) |
| GET | `webhooks/{hookId}/` | Hook page: URL, owner, configuration, audit list (FR-011). Never shows the secret. |
| POST | `webhooks/{hookId}/edit` | Edit name, events, ref pattern, mappings, also-start jobs, callback URL, enabled (FR-008) |
| POST | `webhooks/{hookId}/regenerate` | New secret; old one is rejected from now on (FR-005) |
| POST | `webhooks/{hookId}/take-ownership` | Caller becomes owner (FR-009) |
| POST | `webhooks/{hookId}/delete` | Delete the hook (FR-010) |
| POST | `webhooks/convert-legacy` | Create a Generic hook from the legacy token; caller is owner (FR-058) |
| GET | `webhooks/deliveries/` | Deliveries tab: last 500 per hook (FR-043) |
| GET | `webhooks/deliveries/{storeId}/` | Expanded delivery: headers, query, body, mapped parameters (FR-045). Masked headers (FR-046). |
| POST | `webhooks/deliveries/{storeId}/redeliver` | Redeliver (FR-047). Hidden from users without `Item.BUILD`. |

All POST routes require a crumb and `@RequirePOST`, as other Jenkins configuration forms do.

## REST (JSON via `api/json` on each page)

| Method | Path | Returns |
|---|---|---|
| GET | `job/.../webhooks/api/json` | Hooks without secrets (FR-054) |
| GET | `job/.../webhooks/deliveries/api/json?hook={hookId}` | Deliveries, same detail as the Deliveries tab, including the expanded fields (FR-055) |
| POST | `job/.../webhooks/api/create` | Body: `preset`, `name`. Returns hook with the secret, once (FR-054) |
| POST | `job/.../webhooks/{hookId}/api/delete` | 200 on success (FR-054) |
| POST | `job/.../webhooks/deliveries/{storeId}/api/redeliver` | New delivery record reference (FR-054, FR-047) |

Responses for a JSON body:

```json
{
  "id": "5f0c9d2a1b3e4f607182a3b4c5d6e7f8",
  "name": "release-on-push",
  "preset": "GITHUB",
  "owner": "release-lead",
  "events": ["push", "pull_request"],
  "refPattern": "refs/heads/main",
  "enabled": true,
  "callbackUrl": null,
  "alsoStartJobs": [],
  "mappings": [
    {"parameter": "BRANCH", "path": "$.ref"},
    {"parameter": "GIT_SHA", "path": "$.after"},
    {"parameter": "SENDER", "path": "$.sender.login"}
  ],
  "url": "https://jenkins.example.com/webhook-trigger/5f0c9d2a1b3e4f607182a3b4c5d6e7f8"
}
```

The create response adds `"secret": "<value>"` once. Later responses never include `secret`.

## CLI (`hudson/cli/`)

| Command | Arguments | Behaviour |
|---|---|---|
| `list-webhooks` | `JOB` | Lists hooks without secrets. Needs `Item.READ`. |
| `create-webhook` | `JOB NAME PRESET` | Creates a hook and prints its URL and secret once. Needs `Item.CONFIGURE`. |
| `delete-webhook` | `JOB HOOK_ID` | Needs `Item.CONFIGURE`. |
| `redeliver-webhook` | `JOB STORE_ID` | Needs `Item.BUILD`; follows FR-047 (secret not checked again). |

Exit codes follow the other CLI commands in the repository: `0` success, non-zero with the message on
stderr for an error.

## Errors

- Creating a 21st hook: refused with "This job already has the maximum of 20 webhooks." (edge case).
- Invalid callback URL on save: refused with the reason.
- Path that does not parse on save: refused with the position of the error.
- Missing permission: `403` for REST and CLI, the standard Jenkins access-denied page for the UI.
