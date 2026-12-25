# Contract: Plugin Hub HTTP API

Base path `/api/plugin-hub`. Present only when `pluginHub` is enabled and licensed; otherwise routes are not registered (404). Account is derived from the authenticated identity, never from the request. Cross-account IDs return `404`. JSON only. No response, error body, log or audit event ever contains credential values.

| Method & path | Permission | Purpose | Success | Errors |
|---|---|---|---|---|
| `GET /catalog` | org member | Merged public + private list; each item has `signatureLevel` (`grafana`/`commercial`/`private`), `status` | 200 | — |
| `GET /catalog/{pluginId}/{version}` | org member | Detail: manifest summary, files, permissions, template non-secret settings + `secureFieldNames` | 200 | 404 |
| `POST /entries` (multipart archive + optional template) | `plugins.hub:submit` | Verify and create `submitted` entry | 201 | 400 invalid signature/checksum/key/template/duplicate (reason code), 403 |
| `GET /entries/{id}/review` | `plugins.hub:curate` | Manifest summary, file list, permissions, diff vs last approved (or `firstVersion: true`) | 200 | 404, 403 |
| `POST /entries/{id}/approve` | `plugins.hub:curate` | Approve; 403 if caller is submitter | 200 | 403, 404, 409 wrong state |
| `POST /entries/{id}/revoke` | `plugins.hub:curate` | Revoke | 200 | 403, 404, 409 |
| `POST /entries/{id}/install` | `plugins.hub:install` | Install in caller's stack; creates data source from template | 202 | 403, 404, 409 not approved / ID collision, 422 verification failed |
| `PUT /installs/{pluginId}/pin` body `{version, scope}` | `plugins.hub:install` (stack) / account admin (account) | Pin | 200 | 403, 404, 409 revoked |
| `DELETE /installs/{pluginId}/pin` | same | Unpin | 204 | 403 |
| `PUT /stack-policy` body `{autoProvision, allowMajor}` | `plugins.hub:install` | Opt in to provisioning | 200 | 403 |
| `GET/POST /keys`, `POST /keys/{keyId}/retire`, `POST /keys/{keyId}/revoke` | account admin | Keyring management (Grafana keys rejected) | 200/201 | 400, 403, 404 |
| `GET/POST/DELETE /sources` | account admin | Register artifact hosts | 200/201/204 | 400 invalid host, 403 |
| `GET /installs` | org member | Install state per stack incl. failures and revoked flags | 200 | — |

## Error shape
`{ "message": string, "reason": "invalid_signature" | "checksum_mismatch" | "unknown_key" | "key_revoked" | "duplicate_version" | "source_not_allowed" | "not_approved" | "id_collision" | "bad_template" | ... }` — reasons are stable codes, messages contain no secrets or internal addresses.

## Template write shape
`template: { settings: {...}, secure: { "<field>": "<value>" } }` accepted on `POST /entries` only; reads return `template: { settings, secureFieldNames: ["<field>"] }`.

## Configuration
`[plugin_hub]` section: `max_concurrent_installs` (default 5), `revocation_policy` (`deactivate` default | `flag`), `update_check_interval`.
