# Contract: Authenticated RPC endpoints (`/api/collectionEmails.*`)

All POST, JSON, `auth()` required (`AuthenticationType.APP`), zod-validated, presenters used for responses. Collection ids may be slugs or UUIDs; the loaded model's `id` is used for subsequent queries.

| Endpoint | Body | Policy | Response |
|---|---|---|---|
| `collectionEmails.info` | `{ collectionId }` | `read` collection | `{ data: { address, enabled, canManage } }`; `address` omitted if disabled; 404 if collection unreadable |
| `collectionEmails.enable` | `{ collectionId }` | `update`/manage collection (or admin) | `{ data: { address } }`; idempotent if already on; 400 if feature inactive |
| `collectionEmails.regenerate` | `{ collectionId }` | manage | `{ data: { address } }`; old address dropped immediately |
| `collectionEmails.disable` | `{ collectionId }` | manage | `{ success: true }` |
| `collectionEmails.messages` | `{ collectionId, pagination }` | manage | `{ data: [InboundEmail], pagination }` newest first, last 30 days |
| `collectionEmails.original` | `{ documentId }` | `read` document | 302/stream to the private original message, checked at request time; 404 otherwise |

`InboundEmail` presented fields: `id, createdAt, from, subject, outcome, reason, spf, dkim, dmarc, documentId, documentUrl`. Sender `from` and subject are shown only to managers.

Workspace setting is carried by the existing `team.update` preferences (`inboundEmail: boolean`) and gated to admins by existing team policy.

Events emitted: `collectionEmails.enable|regenerate|disable` with `collectionId`, actor, and (never) the token in event data beyond what the collection's readers can see.
