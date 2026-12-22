# Contracts: Email to Outline

## Provider HTTP ingress

Proposed endpoint `POST /api/email.inbound/:provider/raw-mime`, where provider is `ses` or `mailgun`. Instance readiness and provider selection govern ingress. Apply route-specific size limits while consuming request bytes. Use trusted transport and verified envelope metadata. Never route using MIME To, Cc, or forwarded headers.

| Provider | Expected inputs | Authentication and storage |
|---|---|---|
| SES | SNS envelope, expected topic/receipt binding, receipt recipients, request ID, optional verdicts, inline MIME or configured S3 location | Validate SNS signature and topic before interpreting notification. Confirm subscriptions through the configured SNS service after verification. Look up approved bucket/key with origin-bound credentials. |
| Mailgun | Authenticated route form with raw MIME or store notification, recipient, request/token identity and available diagnostics | Verify HMAC and timestamp, transport provenance and replay binding. Retrieve stored MIME only from configured origin with scoped credentials. Support a trusted relay for verified raw MIME or approved object reference. |

Return 200 after durable receipt or a known duplicate. Reject unauthenticated requests and oversized or malformed inputs without enqueuing. For authenticated permanent invalid input use the provider’s terminal response convention, including 406 for Mailgun. Return 503 for transient pre-receipt storage failures. Later policy drops receive no mail response.

Collection aliases use `<collection-slug>-<token>@<domain>` and append aliases use `<collection-slug>-<token>+<document-url-id-or-slug>@<domain>`. Thread aliases use a reserved `reply+` prefix and versioned signed opaque identifier. Match whole normalized envelope destinations, retaining suffixes, and verify alias signatures and workspace binding. Resolve URL IDs or full slugs through the canonical document URL identifier and verify workspace, publication and read access.

## Authenticated RPC and UI

| Proposed interface | Input | Result and authorization |
|---|---|---|
| Collection presenter | Existing collection request | Nullable current address for collection readers. Management capability separately indicates controls. |
| `collections.emailEnable`, `collections.emailRegenerate`, `collections.emailDisable` | Collection ID or supported slug | Current address after update, or null after disable. Requires manage ability or workspace admin. Serialize concurrent changes and audit. |
| `collections.emailDeliveries` | Collection ID, bounded page size and cursor | Newest-first 30-day history with receipt time, sender, subject, available verdicts, outcome, omissions, confirmation status and nullable authorized target link. Requires manage ability or workspace admin, including after revocation. |
| Existing team update | Inbound email preference | Workspace admins change availability for eligible workspaces. Existing collection addresses remain configured for reenablement. |
| Authenticated original and page-bound asset streaming | Opaque source or attachment ID | Authorize against the associated document on every request. Serve original as `message/rfc822` with safe attachment disposition, and render permitted assets from stable page-scoped URLs. Use private/no-store responses and uniform denial without object metadata or storage location. |

Readers can copy the live collection address from the header menu and see it in Overview. Document readers can open the original associated with each filing or append. Comment mail uses a common thread Reply-To across recipients while ordinary notification headers and subscription behavior persist.
