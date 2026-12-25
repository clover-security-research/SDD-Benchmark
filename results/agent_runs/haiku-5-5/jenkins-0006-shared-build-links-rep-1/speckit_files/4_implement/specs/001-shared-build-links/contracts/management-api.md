# Contract: Management API and CLI

**Scope**: The REST request and the command-line tool that create, extend and revoke links (FR-009, US8). They use the same fields and the same validation as the Share dialog. Sharer-facing UI is not part of this contract; it is described in the plan's structure.

## REST

Base: `/job/{jobFullName}/{number}/sharedlinks/` (the build's sub-resource, consistent with other per-build actions in core).

### Create

`POST /job/{jobFullName}/{number}/sharedlinks/create`

Requires: `Run.SHARE` on the build (implied by Item.READ, R-13). A crumb is required as for any other POST from an authenticated user.

Request (form or JSON, same field names):

| Field | Type | Required | Rules |
|---|---|---|---|
| `label` | string | yes | 1–120 characters after trim. |
| `console` | boolean | no | Default false. |
| `tests` | boolean | no | Default false; refused when the build has no test results. |
| `artifacts` | boolean | no | Default false; refused when the build archived none. |
| `related` | boolean | no | Default false; refused when the build has no upstream or downstream builds. |
| `rerun` | boolean | no | Default false; refused when the job is disabled or not buildable. |
| `days` | int | one of `days` or `expiresOn` | 1, 7, 14 or 30. |
| `expiresOn` | date (`yyyy-MM-dd`) | one of `days` or `expiresOn` | Must not be later than `now + maxLifetime`. |
| `downloadLimit` | int | no | One of 1, 3, 5, 10; absent means unlimited. Only meaningful with `artifacts`. |

Response, 201 Created (JSON):

```json
{
  "id": "<43-char link id>",
  "url": "<root or resource root>/share/<id>/",
  "label": "…",
  "sections": ["console", "artifacts"],
  "expiresAt": "2027-01-07T12:00:00Z",
  "downloadLimit": null
}
```

Errors, 400 Bad Request (JSON `{ "error": "<message naming the problem>" }`):
- missing `label`;
- unknown section name;
- lifetime beyond the administrator's maximum;
- section not applicable to the build (FR-005);
- both or neither of `days` and `expiresOn`;
- feature disabled controller-wide (403 with the same message shape).

Refused requests never create a partial link (US8 scenario 2).

### Extend

`POST /job/{jobFullName}/{number}/sharedlinks/{id}/extend` with `days` or `expiresOn`.

Allowed for the sharer of the link (FR-042). The new expiry is at most the administrator's maximum counted from today (US2 scenario 7). Returns 200 with the same JSON shape.

### Revoke

`POST /job/{jobFullName}/{number}/sharedlinks/{id}/revoke`

Allowed for the sharer, for a job owner (`Item.CONFIGURE` on the job or folder), and for administrators (FR-041). Returns 204 on success, 403 otherwise (US7 scenario 3). Records who revoked (FR-058).

### Bulk revoke (administration)

`POST /sharedlinks/admin/revoke` with repeated `id` fields. Administrator only (FR-040). Returns 200 with per-id results.

### List (build page)

`GET /job/{jobFullName}/{number}/sharedlinks/api/json` lists live links on the build for users with `Run.SHARE` (FR-038): `id`, `label`, `sections`, `sharer`, `expiresAt`, `downloadsUsed`, `downloadLimit`, `deliveries` (status only).

## CLI

Command name: `share-build`, implemented as a `CLICommand` extension in the existing `cli/` module (**verify during implementation** that the CLI's command registration matches the other commands there).

```text
java -jar jenkins-cli.jar -s <url> share-build <job> <build-number> \
  --label <text> --sections console,artifacts --days 7 [--download-limit 3]
```

| Option | Required | Notes |
|---|---|---|
| `<job>` | yes | Job full name. |
| `<build-number>` | yes | Build number. |
| `--label` | yes | Same rule as REST. |
| `--sections` | no | Comma-separated subset of `console,tests,artifacts,related,rerun`. Default: none beyond Summary. |
| `--days` | one of | 1, 7, 14 or 30. |
| `--expires-on` | one of | `yyyy-MM-dd`. |
| `--download-limit` | no | 1, 3, 5 or 10. |

Output on success: prints the link URL on its own line (US8 scenario 3), then the expiry on the next line in ISO-8601. Exit code 0.

Output on refusal: the same message as REST on stderr, exit code 1.

## Stability

- Field names above are the public contract. Adding optional fields is allowed; renaming or removing them is a breaking change.
- The CLI prints only the URL on stdout so scripts can capture it.
