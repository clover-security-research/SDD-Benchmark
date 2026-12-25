# Contract: Administrator and Job/Folder Settings

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

## Controller settings (Manage Jenkins → System → Shared Build Links)

Written by `ShareLinksConfiguration` (a `GlobalConfiguration`). Requires Jenkins.ADMINISTER.

| Setting | Type | Default | Rule |
|---------|------|---------|------|
| Enable Shared Build Links | checkbox | off on upgrade; on for new installations (2.545 or later) | When the system property `jenkins.share.ShareLinks.enabled` is set, it overrides this setting (R-9). FR-035, FR-047. |
| Maximum link lifetime (days) | integer | 30 | 1 to 180 (FR-032). Saving a lower value shortens existing links, except links on kept builds (R-9). |
| Console, Tests, Artifacts, Related builds, Re-run | checkboxes | all on | FR-045. Turning a section off does not change existing links; the holder sees no content for it (spec Assumptions). |

Validation errors are shown on the field (for example, "Maximum lifetime must be between 1 and 180 days").

Effect of turning the feature off: every existing link returns "gone" on the next request, and the links return when it is turned on again if they have not expired or been revoked (FR-035, US8 scenario 5).

## Manage Jenkins → Shared Build Links (administrator list)

Requires Jenkins.ADMINISTER (`ManagementLink`, FR-029).

- Lists every link on the controller: label, job, build number, sections, sharer, expiry, downloads used, state (live, expired, revoked, gone).
- Filters: job full name (contains), sharer (user id or name), expiry (before or after a date, or none).
- Bulk revoke: select several links and revoke them in one POST (`/manage/share-links/revoke`, form field `ids` as a list). Result lists the revoked links and any already revoked or expired.

## Job configuration: "Don't allow sharing builds of this job"

`ShareJobProperty` (a `JobProperty`), a checkbox in the job's configuration (FR-036). Requires Item.CONFIGURE.

- When checked, every link on this job's builds returns "gone" on the next request, and works again when unchecked if not expired or revoked (FR-034).
- Related builds in this job are not listed or reachable through other links (spec edge case).
- The job's Shared links tab remains visible to job owners, and can still revoke links.

## Folder: "Don't allow sharing builds in this folder"

Stored in the controller settings, keyed by folder full name (research.md R-12). Edited from the folder's Shared links page, by a user with Item.CONFIGURE on the folder.

- Applies to the folder and everything in it, including sub-folders (FR-036).
- A job's links stop working when any ancestor folder disallows sharing.
- Changing the flag takes effect on the next request.

## Jobs renamed or moved

Links keep working under the new job full name (FR-043). The index and relation records update on the rename or move event. A job deleted removes its links (FR-043).
