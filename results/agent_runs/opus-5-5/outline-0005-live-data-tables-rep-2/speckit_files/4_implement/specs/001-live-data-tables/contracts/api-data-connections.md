# API Contract: `dataConnections.*`

RPC endpoints under `/api/` (POST, JSON), implemented in `server/routes/api/dataConnections/` (`dataConnections.ts` and `schema.ts` with zod schemas used by the `validate` middleware). All endpoints require authentication via the `auth()` middleware and return `{ data, policies? }` or the standard error shape. Workspace scope comes from `ctx.state.auth.user.teamId`. A connection from another team responds `404`. When the feature is off for the workspace (FR-044), every endpoint responds `403` with `{ error: "data_tables_disabled" }`.

## Shapes

```ts
type DataConnectionAuthType = "none" | "bearer" | "header" | "query" | "basic";

/** Returned to every member (FR-005). */
interface DataConnectionListItem {
  id: string;
  name: string;
  authType: DataConnectionAuthType;
  createdBy: { id: string; name: string; avatarUrl: string | null };
  collectionIds: string[] | null; // null = all collections
  sendReaderIdentity: boolean;
}

/** Returned to admins only. Never contains the secret (FR-002). */
interface DataConnectionDetail extends DataConnectionListItem {
  baseUrl: string;
  authName: string | null; // header or query parameter name
  username: string | null;
  hasSecret: boolean;
  createdAt: string;
  updatedAt: string;
}
```

## Endpoints

| Endpoint | Who | Request | Response | Notes |
|----------|-----|---------|----------|-------|
| `dataConnections.list` | member, admin (not guest) | `{ offset?, limit? }` | `DataConnectionListItem[]` + pagination | FR-005. |
| `dataConnections.available` | document editor | `{ documentId }` | `DataConnectionListItem[]` | Only connections where `isAvailableIn(document.collectionId)` (FR-010). The document is loaded and `authorize(user, "update", document)` is called first. |
| `dataConnections.info` | admin | `{ id }` | `DataConnectionDetail` | |
| `dataConnections.create` | admin | `{ name, baseUrl, authType, authName?, username?, secret?, sendReaderIdentity?, collectionIds? }` | `DataConnectionDetail` | `baseUrl` must be `http(s)` (FR-001). Each `collectionIds` entry must be a collection in the team. Emits `dataConnections.create`. |
| `dataConnections.update` | admin | `{ id, …same fields optional }` | `DataConnectionDetail` | `secret` is write-only. Changing the `baseUrl` origin without a new `secret` clears it (`hasSecret: false`) (FR-003). Emits `dataConnections.update` without secret values. |
| `dataConnections.test` | admin | `{ id }` or unsaved `{ baseUrl, authType, authName?, username?, secret? }` | `{ status: number \| null, ok: boolean, durationMs: number, error?: string }` | One `GET` to `baseUrl`, using the same address and network rules as table fetches (FR-004). For an unsaved form with an existing `id`, a missing `secret` uses the stored one only if the origin is unchanged. Rate limited 20/min/user. |
| `dataConnections.delete` | admin | `{ id }` | `{ success: true }` | Soft delete. Emits `dataConnections.delete`. Its tables show `sourceRemoved` for 30 days (FR-007). |

## Errors

| Case | HTTP | `error` |
|------|------|---------|
| Not admin for info/create/update/test/delete | 403 | `authorization_error` |
| Non-`http(s)` base URL, invalid `authName`, collection not in team | 400 | `validation_error` |
| Test target is internal and not allowed | 400 | `invalid_request` with "This address is not reachable from Outline" |
| Rate limited | 429 | `rate_limit_exceeded` |
