# Creation and management contract

## Creation

The build sidebar and overflow menu open the same dialog. Show the always-included Summary, one-line descriptions and unchecked optional selections. Explain unavailable choices and enable artifact cap and delivery controls when applicable.

Use authenticated `POST <build URL>/share/create` with JSON, the same operation from the UI, `create-share-link` from the CLI, and a proposed `createShareLink` Pipeline step supplied through the Pipeline adapter. REST and CLI select a build explicitly. Pipeline uses its current build. The same service checks the authenticated actor, Run/Share, policy and build applicability. Pipeline must resolve an authorized actor explicitly and reject executions without one. Authenticated HTTP forms use normal Jenkins crumb handling.

| Input | Meaning |
| --- | --- |
| `label` | Required nonblank display label |
| `sections` | Optional list of `console`, `tests`, `artifacts`, `related`, `rerun`. Summary is implicit |
| `days` or `expiresAt` | Exactly one of the allowed preset durations (1, 7, 14, 30 days) or a future ISO 8601 instant within the maximum |
| `artifactLimit` | Optional integer from 1, 3, 5 or 10. Omission means unlimited |
| `delivery` | Optional email recipient list and/or typed chat destinations, with immediate or on-completion timing |

Return HTTP 201 and the created link’s record ID, usable URL, label, sections including Summary, creator, creation and expiry times, cap, counters and safe delivery status. CLI returns equivalent JSON and Pipeline equivalent fields, without automatically writing the bearer URL into the console. Return HTTP 400 for invalid options, 403 for denied creation, and 404 for missing or undiscoverable builds. CLI and Pipeline report equivalent failures with actionable messages.

## Management

- Build inventory requires Run/Share. Job inventory and job-wide revocation require Job/Configure. Creators with Run/Share may extend or revoke their live links. The controller inventory requires Overall/Administer and includes retained expired and revoked records.
- Inventory rows expose the audit-safe ID, build, label, sections, creator, expiry, views, completed downloads and safe delivery status. Controller filters apply to job, creator and expiry and return a paginated list. Bulk revocation submits explicit selected record IDs. Report already inactive, missing and affected rows without reviving any record.
- Mutation operations are POST and recheck current permissions. Share again returns the creation response for a new link. Extension and revocation return updated metadata.
- Webhook tests use the authenticated share context and current egress rules. Return HTTP result and bounded redacted diagnostics as inert text. Recent destinations are private to the current creator. Mask stored credentials in responses and controls.
- Audit creation, extension, revocation and delivery at INFO and through typed listener events. Count and log authorized main-page or main-JSON views and completed downloads at FINE. Never emit bearer URLs, raw destination values or build parameters in audit or usage data.
