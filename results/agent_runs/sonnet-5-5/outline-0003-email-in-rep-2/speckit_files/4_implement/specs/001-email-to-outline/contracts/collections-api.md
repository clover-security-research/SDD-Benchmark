# Contract: Collection email API

RPC style under `/api`, `POST` with JSON, normal authentication (`AuthenticationType.API` and `APP` for reads; management is session or API key per the collection policy, as other collection updates). Responses use the standard `{ data, policies }` envelope.

## Collection presenter additions
`collection.emailAddress: string | null` — present only when the caller can read the collection **and** the feature is active for the team. Never present for callers without read access (FR-003). Policies add `readEmailAddress`, `manageEmailAddress` (update/manage on collection) and `readEmailLog`.

## `collections.enableEmail`
Body `{ id }`. Requires `manageEmailAddress`. Creates the active address (idempotent: returns the existing one). Event `collections.email_enabled`.

## `collections.regenerateEmail`
Body `{ id }`. Requires `manageEmailAddress`. Retires the current address and creates a new one in one transaction; old token drops immediately. Event `collections.email_regenerated`.

## `collections.disableEmail`
Body `{ id }`. Requires `manageEmailAddress`. Retires the active address. Event `collections.email_disabled`.

## `collections.emailMessages`
Body `{ id, offset?, limit? }`. Requires `readEmailLog`. Returns paginated entries (last 30 days, newest first):

```json
{ "data": [{ "id": "uuid", "createdAt": "iso", "sender": "a@b.c", "subject": "text",
  "outcome": "filed|added_to_page|unknown_sender|address_off|failed|dropped|replied",
  "reason": "text|null", "checks": { "spf": "pass", "dkim": "pass", "dmarc": "fail" },
  "documentId": "uuid|null" }], "pagination": {} }
```
Non-managers receive `403`.

## `documents.emailOriginal`
Body `{ id }` (id or slug). Requires `read` on the document. Returns a redirect to the signed, short-lived URL of the stored `.eml`; `404` if the document has no email source. Authorization is by the document, not the attachment id.

## Document and comment presenters
`document.emailSource: { senderName, sentAt } | null` (only for readers of the document); `comment.source: "email" | null`.

## Errors
`404` for unknown or inaccessible collection/document (no distinction), `403` for insufficient policy on a readable collection, `400` when the feature is not active (`inbound_email_unavailable`).
