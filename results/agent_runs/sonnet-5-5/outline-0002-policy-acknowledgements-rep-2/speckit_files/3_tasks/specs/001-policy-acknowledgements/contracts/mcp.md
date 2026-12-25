# Contract: MCP tools

Registered in `server/mcp/tools/acknowledgements.ts` and gated by scopes, like `notifications.ts`. Every tool calls the same commands as the REST routes.

| Tool | Input | Notes |
|---|---|---|
| `list_acknowledgements` | `status?`, `limit?`, `offset?` | Same visibility as `acknowledgements.list`. |
| `get_acknowledgement` | `id` or `documentId` | Owner or member view by policy. |
| `confirm_acknowledgement` | `id`, `documentId`, `typedName?` | Same rules: typed name, once per round, audience membership. Method recorded as `app`. |

Input validation matches REST (cross-field rules checked before any mutation). Failure to pass leaves all records unchanged.
