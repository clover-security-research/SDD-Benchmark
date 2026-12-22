# History Import Interface

Proposed REST paths below are relative to `/api/v1`. Use Zulip API authentication, result envelopes, structured errors and feature-level discovery. The web workflow uses these same actions.

| Method and path | Inputs and outcome | Authorization |
| --- | --- | --- |
| GET `/realm/history_imports` | Paginated status list with ID, source, state, initiator, approver, schedule and timing | Owners and current import group |
| POST `/realm/history_imports` | Source, one multipart archive or HTTPS URL, Slack bot token or Teams tenant/client credentials as applicable. Return ID and initial state | Owners and current import group |
| GET `/realm/history_imports/{id}` | Detail including row version, preview revision, counts, mappings, disclosures, progress and available actions | Owner or currently authorized initiator |
| PATCH `/realm/history_imports/{id}` | Expected version and exclusions, scheduled UTC time or replacement link. Before submission, also accept corrected archive input through the creation validators to rebuild a blocked preview. Exclusions are editable before submission and generate a new revision. A changed archive requires new review | Owner or currently authorized initiator |
| POST `/realm/history_imports/{id}/{action}` | Supported actions listed below. Include expected row version | Per action |

## Actions

- `submit` — Initiator or owner submits a ready preview with its revision and requested schedule. An owner submitting their own request also confirms applicable disclosure IDs and approves. Other submissions notify every active owner once.
- `approve` — Owner confirms current preview revision and all applicable disclosure IDs. A null schedule makes the run immediately eligible. An approved date sets earliest eligibility.
- `decline` — Owner declines a pending submission.
- `cancel` — Owner cancels before execution. Currently authorized initiator may cancel their own import before approval.
- `recover` — Owner or currently authorized initiator requests resumption of an interrupted run, supplying equivalent archive access and fresh credentials as needed. Material changes require owner review before further effects.
- `announce` — Currently authorized initiator sends an optional post-completion welcome message to a selected channel under normal send permissions. Use an idempotency key for transport retries.

## Responses and browser behavior

- Return sanitized realm-scoped status and details. Expose disclosure and unresolved-identity IDs with actionable descriptions. Secret request fields are write-only. File exceptions include a safe destination label and status when available.
- Use explicit errors for permissions, invalid input or state, stale version, archive incompatibility, unresolved identities and missing confirmations. Cross-realm IDs follow the standard inaccessible-object response. Stale state instructs clients to refresh and retry with the new version.
- Organization settings → Import history uses the Export organization list layout and standard status banners. The detail route is a bookmarkable browser URL reached from Notification Bot DMs. Opening it is read-only until the user explicitly acts. Implement a responsive detail view with accessible disclosures and approval controls.
- Show archive download, conversion, file download and writing counts during execution. Preview-ready notices go to the initiator. Completion summaries go to the initiator and current active owners once per recipient.
- Message fetch exposes an additive opt-in chronological mode for supported clients. Preserve numeric message anchors and live event IDs. Return precise sort position or opaque continuation independent of the display timestamp, and apply existing narrow/access filters on each page.
