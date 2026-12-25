# Settings and onboarding

Use authenticated APP POST /api/directorySync.<action> with existing data envelope, schema validation and policy errors. Derive team from session. Re-read eligibility, active membership and ability per call. Deny unauthorized actions with 403 and hide foreign IDs with 404. Only enabled teams expose management. Admins retain enablement and delegation controls while eligible.

| Action | Input → data | Authority |
| --- | --- | --- |
| setEnabled | enabled boolean → enabled | Admin |
| delegate | userId, allowed boolean → current grant | Admin |
| info | empty → provider, address, tokenPresent, people/group counts, lastRequestAt, rolling 24h error count, defaultRole, mappings | Admin or delegated |
| generate, rotate | provider on generation, empty on rotation → address and one-time token | Admin or delegated |
| updateRoles | defaultRole, mappings array of externalId and role → saved configuration and revision | Admin or delegated |
| logs, export | optional status (integer or class like 4xx), method, resource, search, snapshot, cursor and limit → newest first entries and next cursor for logs, downloadable JSON array for export | Admin or delegated |
| handovers, reassign | empty → outstanding items, or handoverId and recipientId → disposition | Admin only, available for outstanding obligations after disablement |

Generate only without current token. Return ol_scim_ plus 40 cryptographically random alphanumeric characters with Cache-Control no-store. Keep only in transient component state. Overview offers separate copy controls and badges, presets and setup instructions for Okta, Microsoft Entra ID, JumpCloud, OneLogin and Other. Roles validates unique identifiers. Logs polls during setup at 500 ms and shows expandable masked details. Combine filters with AND. Search email or externalId across sanitized path, query, headers and body. Bind snapshot upper bound to filters and team, paginate by receivedAt and id, ignore pagination on streaming export. Always exclude entries aged 30 days or more.

Authentication contains toggle. Members shows delegation with warning about token and Admin mapping powers, managed or suspended provider and suspension time. Disable managed edits in profile, Members and Groups. Ordinary profiles expose title alone as new metadata. Delegation confers no other settings rights.

Welcome mail uses workspace sender and Get started. Address change subject is “Your Outline sign-in email changed”. GET /auth/directory-sync with purpose-specific signed grant validates current state, issues normal workspace session and redirects to fixed home without SSO or email-login checks. Strip grant from logs, disable caching and referrers. Invalid or expired grants show a generic failure. Daily administrator mail links to authenticated handover review. Only the POST action transfers ownership.
