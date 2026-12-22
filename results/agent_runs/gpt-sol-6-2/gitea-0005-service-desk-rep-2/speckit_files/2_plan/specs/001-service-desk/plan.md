# Implementation Plan for Gitea Service Desk

**Branch** `001-service-desk` | **Date** 2026-12-09 | **Spec** [Service Desk](spec.md)

## Summary

Add an opt-in Service Desk to Gitea 1.27. Requests use repository issue numbers and workflows with an explicit visibility policy. Mail and web intake share request creation, agents work from the Desk tab, participants use an address-scoped portal, and a narrowly scoped service creates same-owner engineering issues.

## Technical Context

- **Language and version** Go 1.27, toolchain 1.27.4. Go HTML templates, TypeScript and Vue 3 where interactive behavior warrants it. Node ≥22.18 and pnpm 12.17.0.
- **Dependencies** Existing Chi, XORM, Gitea mailer and incoming mail, attachments, markup, captcha, issue notifications, audit and webhook infrastructure. No new runtime service required.
- **Storage** Existing SQLite, PostgreSQL, MySQL and MSSQL backends and configured attachment storage. Use XORM transactions and unique keys for claims and retries.
- **Testing** Go unit tests for parsing and policy decisions, database integration for authorization and transaction boundaries, Playwright for critical browser flows.
- **Target** Existing Gitea web server deployments. SMTP is required for acknowledgements and portal links. Incoming mail is required only for email intake and email replies.
- **Performance** Deliver acknowledgements within two minutes in the specified staging trial. Bound remote image count, size and time and keep fetches outside database transactions.
- **Scope** One desk per repository, portal across desks on the same instance, one linked engineering issue per request. Preserve the release exclusions in the specification.

## Constitution Check

The constitution file contains an unratified template with no project-specific gates. Before research, the plan scope was checked against the repository instructions and development guides. After design, the proposed layout follows existing dependency direction and API conventions, the persistence design includes an upgrade path, and the validation guide covers every role and delivery surface. No justified deviations are required.

## Project Structure

```text
specs/001-service-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── service-desk.md
```

| Repository area | Planned integration |
| --- | --- |
| `models/issues/`, `models/repo/`, `models/unit/`, `models/perm/access/`, `modelmigration/` | Visibility markers, permission unit and new XORM records, indexes and upgrade path |
| `services/issue/`, proposed `services/servicedesk/` | Reuse issue mutations. Coordinate intake, participant conversations, queue state, portal and escalation. Keep shared access rules below dependent callers to avoid import cycles. |
| `services/mailer/incoming/`, `services/mailer/`, `services/attachment/` | Mail dispatch and threading, role-specific messages and protected storage |
| `modules/setting/`, `custom/conf/app.example.ini` | Instance flags and defaults, with companion configuration documentation in the Gitea docs repository |
| `routers/web/`, `templates/`, `web_src/`, `options/locale/locale_en-US.json` | Repository settings, Desk queue, form, portal and My requests |
| `routers/api/v1/`, `modules/structs/`, `services/convert/` | Desk endpoints and authorized existing issue and comment projections |
| `modules/indexer/issues/`, `services/projects/`, `services/feed/`, `services/notifications/`, `services/webhook/`, `services/audit/` | Filter before disclosure, isolate integration delivery and audit settings |
| `tests/integration/`, `tests/e2e/` | Role matrix, lifecycle and staged workflow validation |

## Implementation Sequence

1. **Access and storage (FR-012–014).** Add default-off configuration, the agent permission unit and protected issue/comment markers. Centralize object policy and enforce it before list/count/pagination, lookup, rendering, indexing, download, mutation or async delivery. Cover shared issue actions and background consumers before exposing intake.
2. **Intake and delivery (FR-001–005, FR-010–011).** Route desk addresses through existing incoming mail, sharing creation and upload validation with the form. Persist participant identities, inbound claims and outbound thread references. Create mail intents transactionally and process them after commit. Sanitize HTML and store eligible images using the configured proxy and destination policy.
3. **Agent and participant workflows (FR-006–007, FR-009, FR-011).** Add the Desk list and agent conversation controls, instance portal and reporter dashboard. Use shared projections and recipient rules for all entry points. Update waiting and reopen state in the same transaction as the public comment.
4. **Engineering and operations (FR-008, FR-014–016).** Add same-owner target selection and delegated creation with a durable link, then mirror engineering events as internal notes. Add role-scoped API and event delivery, settings audit, operational counts and diagnostics, and setup docs.
5. **Release validation.** Apply [quickstart](quickstart.md), test upgrades and supported databases, and regenerate Swagger. Before beta, verify restricted data stays out of public surfaces even with a public desk repository. Use staged mail and usability trials for the specified release criteria.

## Design References

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/service-desk.md)
- [Validation guide](quickstart.md)
