# Email to Outline interfaces

## Provider submissions

| Proposed endpoint | Supported input | Acceptance |
|---|---|---|
| POST /api/email.inbound.ses | Signed SNS notification containing inline MIME or a configured storage action, or signed subscription confirmation | Validate signature, integration scope and destination before confirmation or staging. Return HTTP 200 after durable acceptance or recognized replay. |
| POST /api/email.inbound.mailgun/mime | Authenticated Mailgun raw MIME route or stored-message route notification | Verify the integration, signing key, timestamp and replay identity. Return HTTP 200 after durable acceptance or recognized replay. |

Reject untrusted requests and malformed envelopes without writing content. Use provider-compatible permanent rejection where supported. Return a retryable server failure when durable acceptance cannot be completed. Bound requests before general body parsing. Resolve routing from the verified envelope recipient, and separately extract the outer From from MIME.

Collection addresses use `<collection-slug>-<10 lowercase alphanumerics>@<inbound-domain>`. Add `+<page-url-id-or-slug>` before the domain for append. Match against the issued base address and validate the suffix in its workspace. Invalid or inaccessible targets use the base filing behavior and receive an ordinary filed confirmation. Thread replies use a purpose-specific signed local part carried in Reply-To, preserving existing email threading headers.

## Workspace and collection controls

- Settings → Features → Email to Outline uses the existing authenticated workspace settings flow. Workspace admins can toggle it where instance configuration and rollout allow it.
- Extend the authenticated collection presenter with the currently usable address for readers. Expose copy actions in the Overview footer and collection header menu.
- Add authenticated APP-only RPC operations `collections.emailEnable`, `collections.emailRegenerate` and `collections.emailDisable`, taking `id` via the same slug-aware collection loading conventions as existing routes. Require collection management permission or workspace admin status. Return current address state and use canonical collection IDs for writes.
- Add paginated `collections.emailDeliveries` for the same management audience. Return received time, sender, subject, outcome, reason, available verdicts, file omission summary and result link only if the viewer can currently read it. Include retired address deliveries for the retention window. Use standard RPC error and pagination conventions.

## Content and outbound mail

- Show email origin and actual sender in page header, history and activity. Render “View original message” for a readable page with saved originals, with per-delivery access on pages with multiple receipts.
- Serve originals and copied files using authenticated document-bound attachment access for preview and download. Check access at the point of delivery for every request, including range requests. Use private storage and prevent sharing of long-lived bearer URLs or public cached copies.
- Deliver confirmations to the verified account's address after commit. Include title and canonical page link. For appends include the immediately preceding top-level paragraph when available and still readable. An ineligible append target is never named in a fallback confirmation.
- New comment, reply and mention notifications use the existing subscription and threading behavior. Include the signed Reply-To only when the feature is available for that workspace. A forwarded notification carries the same destination and credits the eligible mailbox that actually replied.
