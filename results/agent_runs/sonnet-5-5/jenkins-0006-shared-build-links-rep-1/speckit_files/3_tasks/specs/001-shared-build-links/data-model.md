# Data Model: Shared Build Links

## SharedLink (persisted, `<buildDir>/shared-links.xml`)
| Field | Type | Notes |
|---|---|---|
| idHash | String (hex SHA-256) | The only stored form of the secret. Unique across the controller. |
| label | String | Required, trimmed, 1–200 characters, escaped on output. |
| sections | EnumSet<Section> | Summary is implicit. Validated against applicability, rights and controller settings. |
| sharer | String (user id) | Authenticated, non-anonymous. Used for the cause text and audit only, never for access. |
| createdAt, expiresAt | Instant | `expiresAt ≤ (createdAt or lastExtendedAt) + maxLifetime`. |
| lastExtendedAt | Instant? | Reference point for the maximum-lifetime clamp. |
| downloadLimit | Integer? | null, or one of 1, 3, 5, 10. |
| downloadsUsed | int | Persisted at each completed download. |
| byteCoverage | Map<path, IntervalSet> | In-progress coverage for the current download cycle, plus reserved bytes. |
| views | long | Counted per holder page load. |
| revokedAt, revokedBy | Instant?, String? | Revoked when set. |
| visibleJobs | Set<String> (job full names/ids) | Jobs the sharer could see at creation, for Related builds. Updated on job rename and move. |
| rerunState | pendingRunId?, dailyCount, dayStart | Abuse limits. |
| deliveries | List<DeliveryRecord> | |

**Rules**: State is Live (not revoked, not expired), Revoked or Expired. Only Live can be extended, and extending never moves a link past the maximum counted from today. There is no un-revoke. The job-level switch and the controller switch are evaluated live and do not change link state. Share again creates a new link (new id, new label) with the same build and the sharer's current rights.

## Section (enum)
CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN. Applicability: TESTS needs a test result action; ARTIFACTS needs archived artifacts; RERUN needs a buildable job; RELATED needs an upstream or downstream build.

## DeliveryRecord
`type` (EMAIL | SLACK | TEAMS | MATTERMOST | GCHAT), `destinationDisplay` (masked), `destinationSecret` (`Secret`, null for email), `status` (PENDING, SENT, FAILED, WAITING_FOR_BUILD), `attempts`, `nextAttemptAt`, `lastFailure` (sanitised, no URL), `sendWhenFinished`.

## SharedLinkIndex (`$JENKINS_HOME/shared-build-links/index.xml`)
Map idHash → (jobFullName, buildId). It is rebuildable by scanning build directories, and is updated on create, revoke, delete and on job rename or move.

## SharedLinkSettings (GlobalConfiguration, `settings.xml`)
`enabled` (default per R12), `maxLifetimeDays` (1–180, default 30), `enabledSections` (set), `readImpliesShare` (default true), `permittedWebhookHosts` (list), `rerunPerDay` (default 10), `emailRecipientLimit` (default 10).

## Job/folder property
`SharedLinkProperty.denySharing` (boolean). The check walks the item and all ancestors.

## RecentDestinations (UserProperty)
At most 5 entries: type, display value (masked), encrypted URL, last used. The oldest is dropped.

## SharedLinkCause
`label`, `sharer`. Description: "Started through shared link '<label>' (created by <sharer>)". It is serialised in the build's `build.xml` as a normal cause.

## Related-build result (computed, never stored)
`(jobFullName, number, displayName, result)`, bounded to depth 10 and 100 nodes, cycle-safe.
