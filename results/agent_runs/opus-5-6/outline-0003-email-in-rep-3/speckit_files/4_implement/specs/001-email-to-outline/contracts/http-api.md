# Contract: HTTP API

RPC style under `/api`, `POST` unless noted, zod-validated, standard `{ data, policies, pagination }` envelope and error format. Collection ids accept slugs; the loaded model's `id` is used afterwards. Every route returns `404` when the feature is unavailable for the workspace.

## Collection addresses

| Method | Input | Ability | Result |
|--------|-------|---------|--------|
| `emailAddresses.info` | `collectionId` | `readEmailAddress` | active address, or `data: null` |
| `emailAddresses.create` | `collectionId` | `manageEmailAddress` | new address; returns the existing one if already on |
| `emailAddresses.regenerate` | `id` | `manageEmailAddress` | new address; caller becomes owner |
| `emailAddresses.delete` | `id` | `manageEmailAddress` | `{ success: true }` |

```ts
interface EmailAddress {
  id: string;
  collectionId: string;
  address: string;
  createdAt: string;
  /** Managers only. */
  createdBy?: User;
  /** Managers only. */
  lastReceivedAt?: string | null;
}
```

The address is never part of the collection presenter, so shares cannot leak it.

## Delivery log

`inboundMessages.list` – input `collectionId`, `offset`, `limit`; ability `manageEmailAddress`; newest first, last 30 days, `kind = collection` only.

```ts
interface InboundMessage {
  id: string;
  createdAt: string;
  /** The matched user, if any. */
  user?: User;
  /** Address, when there is no match or the viewer has `readEmail`. */
  sender?: string;
  subject: string;
  status: InboundMessageStatus;
  reason: string | null;
  checks: { spf?: string; dkim?: string; dmarc?: string };
  /** Only when the viewer can read the page. */
  document?: { id: string; title: string; url: string };
}
```

When the page exists but the viewer cannot read it, `document` is absent and nothing says so.

## Held messages

`AuthenticationType.APP` only: an API key must not be able to confirm an identity.

| Method | Input | Who | Result |
|--------|-------|-----|--------|
| `inboundMessages.held` | – | signed-in user | own held messages: `id`, `subject`, `createdAt`, `heldUntil`, destination name if readable |
| `inboundMessages.confirm` | `id` | the matched user | `held` → `received`, processing scheduled |
| `inboundMessages.reject` | `id` | the matched user | `held` → `rejected`, content deleted |

- Another user, an unknown id, and a message no longer held all return the same `404`.
- Both changes are `POST` with CSRF protection. There is no `GET` that changes state, so link scanners have no effect.
- Two simultaneous confirmations: the row lock lets one succeed.

## Original messages

| Method | Input | Who | Result |
|--------|-------|-----|--------|
| `inboundMessages.originals` | `documentId` | `read` on the page | `[{ id, senderName, createdAt, size }]` |
| `inboundMessages.original` (`GET`, `POST`) | `id` of a `DocumentEmail` | signed-in, `read` on the page | file stream |

Headers of `original`: `Content-Type: application/octet-stream`, `Content-Disposition: attachment; filename="message.eml"`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox`, `Cache-Control: private, no-store`. No redirect and no signed URL. Share tokens are not accepted. `original`, `originals` and `held` are added to the read scope in `AuthenticationHelper`.

## Changes to existing responses

- `documents.*`: `sourceMetadata.emailSender { id, name }` for signed-in viewers; absent on public shares.
- `revisions.*`, `notifications.*`, `events.list`: `emailSender` where the change came by email. `authType` is unchanged.
- `teams.update`: accepts `preferences.inboundEmail`.
- Team presenter: `inboundEmailEnabled` (instance and rollout), separate from the preference, so the settings page can be shown while the feature is off.
- `attachments.redirect`, `files.get`: document-scoped files return `403` without read access to their page. All other files behave as before.
