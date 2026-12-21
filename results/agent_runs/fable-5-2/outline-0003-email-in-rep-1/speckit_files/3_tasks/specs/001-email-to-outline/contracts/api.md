# Contract: Client API

RPC endpoints under `/api/`, following the repository's conventions: `POST`, JSON body, `validate()` with a zod schema, presenters for responses, `policies` alongside `data`. All require authentication. All respond 404 when inbound email is not configured on the instance, and with a validation error when the feature is off for the workspace, except where noted.

Routes live in `server/routes/api/collectionEmailAddresses/` and `server/routes/api/inboundMessages/`.

## Policies

Defined in `server/policies/collectionEmailAddress.ts` on the `Collection` model.

| Ability | Granted when |
|---------|--------------|
| `readEmailAddress` | The user can `read` the collection. |
| `manageEmailAddress` | The user can `update` the collection (collection manager or workspace admin). |
| `readEmailLog` | Same as `manageEmailAddress`. |

`presentPolicies` for a collection includes these three abilities, so the client shows or hides controls without extra requests.

## `collectionEmailAddresses.info`

Returns the active address of a collection.

- **Body**: `{ collectionId: string }` (UUID or slug; the loaded collection's `id` is used afterwards).
- **Authorisation**: `readEmailAddress`.
- **Response**: `{ data: CollectionEmailAddress | null, policies }`.
- **Not available** through share links or to unauthenticated requests (FR-003).

```text
CollectionEmailAddress {
  id: string
  collectionId: string
  address: string          // "<localPart>@<INBOUND_EMAIL_DOMAIN>"
  createdById: string | null
  lastReceivedAt: string | null
  createdAt: string
}
```

Retired addresses are never returned by any endpoint.

## `collectionEmailAddresses.create`

Turns email on.

- **Body**: `{ collectionId: string }`.
- **Authorisation**: `manageEmailAddress`.
- **Behaviour**: Creates an active address owned by the caller. If one is already active it is returned unchanged (idempotent). Runs in a transaction with a row lock on the collection.
- **Event**: `collectionEmailAddresses.create`.
- **Rate limit**: `RateLimiterStrategy.TenPerMinute`.
- **Errors**: 403 not authorised. 400 collection archived or deleted. 400 feature off for the workspace.

## `collectionEmailAddresses.regenerate`

- **Body**: `{ collectionId: string }`.
- **Authorisation**: `manageEmailAddress`.
- **Behaviour**: Retires the active address with reason `regenerated` and creates a new one owned by the caller, in one transaction. The old address is rejected from commit (FR-002).
- **Event**: `collectionEmailAddresses.regenerate`.
- **Rate limit**: `RateLimiterStrategy.TenPerMinute`.
- **Errors**: 400 when no address is active.

## `collectionEmailAddresses.delete`

Turns email off.

- **Body**: `{ collectionId: string }`.
- **Authorisation**: `manageEmailAddress`.
- **Behaviour**: Retires the active address with reason `turned_off`. Allowed even when the feature is off for the workspace.
- **Event**: `collectionEmailAddresses.delete`.
- **Response**: `{ success: true }`.

## `inboundMessages.list`

The delivery log (FR-034, FR-035).

- **Body**: `{ collectionId: string, limit?: number, offset?: number }` with the standard `pagination()` middleware.
- **Authorisation**: `readEmailLog`.
- **Behaviour**: Rows for any address of the collection, active or retired, from the last 30 days, newest first. `duplicate` rows are excluded.
- **Response**: `{ data: InboundMessage[], pagination }`.

```text
InboundMessage {
  id: string
  createdAt: string
  fromAddress: string | null
  subject: string | null
  outcome: "filed" | "appended" | "unknown_sender" | "unverified" | "address_off" | "failed" | null
  reason: string | null           // reason code, translated by the client
  authResults: { spf: string | null, dkim: string | null, dmarc: string | null }
  document: { id: string, url: string, title: string } | null
}
```

`document` is present only when the caller can `read` that document. Otherwise it is `null` and the title is not disclosed (User Story 5, scenario 3). `outcome` is `null` while a message is still being processed.

## `documents.email_original`

Opens the original message (FR-018, FR-019). Added to `server/routes/api/documents/`.

- **Body**: `{ id: string, attachmentId?: string }`. `id` is the document. `attachmentId` selects one original when a page has several from appends.
- **Authorisation**: `read` on the document. The attachment must be document-scoped, belong to this document, and be referenced by the document's or one of its revisions' `sourceMetadata.email`.
- **Response**: `{ data: { url: string, expiresAt: string } }`, where `url` is a signed storage URL valid for 5 minutes with a download content disposition.
- **Not available** through share links.

## Changed: `attachments.redirect`

For attachments where `isDocumentScoped` is true:

- A signed-in user who can `read` the attachment's document is required. Otherwise 403. A missing document is 403.
- Response sets `Cache-Control: private` with the signed URL's minimum lifetime.

All other attachments behave as before.

## Changed: document and revision presenters

`sourceMetadata.email` is presented as:

```text
email: {
  sentBy: { id: string, name: string } | null
  receivedAt: string
  hasOriginal: boolean
}
```

`messageId`, `inboundMessageId` and `originalAttachmentId` are not sent to clients. In shared (public) presentations the `email` object is omitted.

## Changed: public environment

`INBOUND_EMAIL_ENABLED: boolean` is exposed to the client. The inbound domain is only ever sent as part of an address the caller is allowed to see.

## Changed: team preferences

`teams.update` accepts `preferences.emailToOutline: boolean`. Workspace admins only, as for other preferences.
