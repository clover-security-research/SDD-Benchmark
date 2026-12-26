# Settings and interactive contracts

Use validated POST /api/ RPCs with existing data/policies envelopes, APP session authentication, CSRF protection and team from session. Reload availability, membership and policy at action time including export. Deny with 403 after revocation. No client-supplied workspace selector.

| RPC | Input and result | Authority |
| --- | --- | --- |
| directorySync.toggle | enabled boolean → enabled and credential presence | Admin in Authentication |
| directorySync.delegate | local userId, allowed → current grant | Admin in Members |
| directorySync.info | No input → provider, base URL, rotation times, managed people and group counts, last request, rolling 24-hour error count, role rules and version | Admin or manager |
| directorySync.generate | provider on initial setup → one-time secret, base URL and previous expiry. No-store. Keep provider fixed during rotation. | Admin or manager |
| directorySync.test | No input → latest authenticated discovery probe status and timestamp. Prompt provider to test with its saved bearer. | Admin or manager |
| directorySync.roles | defaultRole, mappings of externalId to role, expected version → accepted version or stale 409 | Admin or manager |
| directorySync.logs / directorySync.export | Optional exact status or class, method, resource, email, externalId combined with AND. List accepts cursor and limit. Export streams all matches as JSON array under one snapshot. | Admin or manager |
| directorySync.handovers / directorySync.reassign / directorySync.revoke | List pending metadata or act by itemId and active same-team recipientId for transfer. Return resulting state or stale 409. | Admin only |

Keep logs and handovers available after connection disable for their remaining lifetimes. Require enabled sync for configuration and probes. Use identical sanitized DirectoryExchange projections for list details and download. Search email case-insensitively and externalId exactly across decoded query, headers and request body including PATCH values. Page newest first by receivedAt and ID.

Directory sync navigation follows policy. Show Overview, Roles and Log. Provide separate URL and secret copy buttons and clear secret from memory on dismissal. Provide badges and in-product guides with presets for Okta string active, Entra object PATCH, JumpCloud PUT and OneLogin untyped emails, plus Other using core defaults. Each guide covers bearer setup, matching email, group push, assignment and probe. Show Allow managing directory sync in Members and management and suspension labels with provider and time only there. Profile exposes title. Lock managed fields and pushed group controls. Preserve all other settings permissions.

GET /auth/directory/start accepts a dedicated signed token and issues a normal workspace session with redirect to home. Check purpose, workspace, user, active status, recipient binding, generation and seven-day expiry on every use. No consumption on success. Suppress URL logging, referrer and caching. Invalid links return a generic expired-link page without creating a session. Admin Reassign links navigate to authenticated settings and never mutate on GET.
