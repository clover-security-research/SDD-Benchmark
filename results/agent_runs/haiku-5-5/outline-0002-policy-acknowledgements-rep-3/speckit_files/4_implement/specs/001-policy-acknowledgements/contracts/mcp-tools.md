# Contract: MCP tools

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **REST contract**: [rest-api.md](./rest-api.md)

Three MCP tools in `server/mcp/tools/acknowledgements.ts` (FR-042). Each tool calls the same commands and policies as the REST endpoints in `rest-api.md`, so the rules are identical. The workspace must have `TeamPreference.MCP` enabled, as for every MCP tool.

## acknowledgements_list_open

List open requests where the signed-in user is in the audience.

- **Input**: `{ toConfirm?: boolean }` (default true)
- **Output**: list of `{ id, documentId, documentTitle, dueAt, message, ownStatus, progress }` for the caller. No other people's data.
- **Policy**: same as `acknowledgements.list`.

## acknowledgements_get_status

Read the caller's own status for one request.

- **Input**: `{ id: UUID }` or `{ documentId: UUID }`
- **Output**: `{ id, documentId, status, dueAt, ownStatus, progress: { confirmed, total }, packProgress }`.
- **Policy**: same as `acknowledgements.info` for non-privileged readers. Owners and admins receive the same output as the app's report summary, without rows.

## acknowledgements_confirm

Confirm on the caller's own behalf.

- **Input**: `{ id: UUID, documentId: UUID, typedName?: string }`
- **Output**: `{ alreadyConfirmed: boolean, packProgress }`.
- **Validation**: identical to `acknowledgements.confirm`. A missing or blank typed name when required is refused and changes nothing (FR-045). Method is `app`.
- **Tests required**: an invalid combination leaves the request and confirmations unchanged; a repeat returns the existing row.

## Out of scope for MCP

- Starting, editing, closing, withdrawing, exporting, and in-person recording are not exposed through MCP in this release. They remain app and REST only.
