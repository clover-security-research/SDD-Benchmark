# Service Desk validation results

## Implementation decisions

- The checkout already uses migration IDs 343 through 369. Service Desk uses migration 370 in the current migration package.
- Browser tests use the repository’s Playwright `.test.ts` convention.
- Setup instructions are in this checkout at `docs/usage/service-desk.md`.

## Release criteria

The local trial used a disposable SQLite instance and loopback SMTP and IMAP test mailboxes.

| Criterion | Result |
| --- | --- |
| SC-001 | The trial submitted 10 form reports and 10 IMAP reports. It counted 20 requests and captured 20 acknowledgements with distinct request subjects within 30.2 seconds. The SQLite replay test also checks that repeated delivery creates one logical request and one acknowledgement per eligible customer. |
| SC-002 | Direct, Outlook-style, desk-address reference and forwarded replies landed on the original request within 1.33 seconds. The reference and forwarding cases added eligible CCs. The unrelated direct reply was excluded. |
| SC-003 | The staged checks denied anonymous direct issue and portal access. The verified reporter saw the public request body and could not see the agent's internal note. The portal rejected reuse of the confirmation. Automated tests cover generic listing and count exclusion and revoked webhook authorization. The full disclosure matrix remains pending. |
| SC-004 | A test account with only Desk write access handed off to a same-owner private repository in 0.15 seconds. The account could not access the private target before or after escalation. A same-target retry returned the existing link. The design-partner first-attempt completion trial remains pending. |
| SC-005 | Post-release measurement follows the schedule in the specification. |

## Automated checks

The Go build, focused SQLite integration tests, migration test, Go and frontend lint, asset build, and Swagger validation passed. All six Service Desk browser tests passed in Chromium using isolated runtime libraries.

PostgreSQL, MySQL, MSSQL, Firefox and WebKit validation remain pending.
