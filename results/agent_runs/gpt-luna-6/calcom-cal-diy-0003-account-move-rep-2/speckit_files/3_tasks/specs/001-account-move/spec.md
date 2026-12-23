# Feature Specification: Account Move

**Feature Branch**: `001-account-move`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Product requirements document: “Account Move — bring your Cal.diy (or Cal.com) account with you” (approved for build; beta target 2027-02-22, GA target v6.5 on 2027-04-05).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export an account (Priority: P1)

A signed-in user creates a portable copy of their own account on the current instance. When the export is ready, they can download the bundle or copy a link to use on another instance. The bundle includes their profile and settings, schedules, event types, connected apps, hosted bookings and webhook subscriptions, while excluding credentials that must not be transferred and data belonging to other users.

**Why this priority**: Export creates the input needed by every move path and directly addresses the manual account rebuild users face today.

**Independent Test**: Export a test user's account, inspect the bundle's contents, and verify it can be downloaded and fetched using its link without exposing another user's information.

**Acceptance Scenarios**:

1. **Given** a signed-in user with account data, **When** they request an export, **Then** they can see its progress and, when complete, download the bundle and copy its link.
2. **Given** a valid export link, **When** it is opened without signing in during the seven days after export, **Then** it provides the same bundle and can be used repeatedly.
3. **Given** an export link that is expired or deleted, **When** someone opens it, **Then** the bundle is unavailable.
4. **Given** another user's private data on the same instance, **When** a user exports their account, **Then** the bundle contains only the exporting user's data and their hosted bookings.
5. **Given** a user with an active export, **When** they request another export, **Then** the new export replaces the previous active export.

---

### User Story 2 - Import into an existing account (Priority: P1)

A signed-in user brings a saved bundle into their account on another instance by uploading the file or providing its link. Before applying it, they can review what will be created, updated, or renamed. After import, they can see a report and retry a failed or outdated import.

**Why this priority**: This is the primary self-service move path for users who already have access to the destination instance.

**Independent Test**: Import a bundle into an existing account, confirm the preview, then verify the resulting profile, schedules, event types, apps, bookings and report, including behavior when the import is repeated.

**Acceptance Scenarios**:

1. **Given** a signed-in user and a supported bundle within the configured size limit, **When** they upload it or provide a bundle link, **Then** they see a preview of expected creates, updates, renames and warnings before confirming.
2. **Given** a confirmed import, **When** it completes, **Then** the user's profile settings other than their destination email match the bundle, and the report shows per-category outcomes and warnings.
3. **Given** an event type in the bundle with a slug already belonging to the user, **When** the bundle is imported, **Then** that event type is updated; a new slug is created, and a collision with another existing event type is assigned an available renamed slug.
4. **Given** a bundle containing a booking whose unique booking link already exists at the destination, **When** the bundle is imported, **Then** that booking is updated rather than duplicated and its original link remains valid.
5. **Given** an import that failed partway or an earlier bundle that is now more current, **When** the user reruns it from its report, **Then** the import can continue or update existing records without creating duplicates.
6. **Given** an uploaded bundle or a bundle link that exceeds the configured size limit, is unavailable, or is not a supported bundle, **When** the user starts an import, **Then** the import is rejected with a clear explanation and the report identifies the failure.
7. **Given** a bundle with connected app secrets, **When** the user previews or reviews the import report, **Then** secret values are not displayed and the imported account can use the restored connections.
8. **Given** a bundle with profile or event images, **When** the import completes, **Then** those images remain available from the destination if the source instance is later unavailable.
9. **Given** a bundle with existing bookings and calendar references, **When** it is imported, **Then** attendees receive no email or text messages, no webhook is delivered, and no duplicate calendar event is created.
10. **Given** a bundle with webhook subscriptions, **When** it is imported, **Then** the subscriptions are present but disabled.
11. **Given** an import source still retained for reruns, **When** the user views its report, **Then** they can see progress and per-category results and can rerun the import.

---

### User Story 3 - Create an account by importing (Priority: P2)

A person who does not yet have an account on the destination instance signs up using a bundle, chooses a password and lands in an account populated from the bundle. The person's already-confirmed email does not need to be confirmed again.

**Why this priority**: This removes the account-creation and email-confirmation hurdles for people moving from another instance.

**Independent Test**: With sign-up open, create an account using a valid bundle and verify the resulting profile, access, imported data and destination when an account with the same email already exists.

**Acceptance Scenarios**:

1. **Given** sign-up is open and no account exists for the bundle's email, **When** the person submits a valid bundle and chooses a password, **Then** an account is created using the bundle's profile, imported data is applied, no additional email-confirmation step is required, and the person lands on their Bookings page.
2. **Given** an account already exists for the bundle's email, **When** the person attempts sign-up by import, **Then** they are asked to sign in and use the import flow for an existing account.
3. **Given** sign-up is closed, **When** a person attempts sign-up by import, **Then** account creation is unavailable.

---

### User Story 4 - Import a group of accounts (Priority: P2)

An instance admin imports multiple bundles to onboard a group. Each new account reflects the source profile, including its administrator and locked status, and each person receives instructions to set a password. The admin can review outcomes across the imports and rerun an import when needed.

**Why this priority**: Group onboarding allows organizations merging instances to move many people without rebuilding every account individually.

**Independent Test**: As an instance admin, submit multiple valid bundles, verify each account and its status, and review or rerun individual import reports. Verify that a non-admin cannot use these controls.

**Acceptance Scenarios**:

1. **Given** an instance admin and multiple bundles or bundle links, **When** they start a group import, **Then** each bundle is processed for a separate account and the admin can see a separate outcome for each.
2. **Given** a bundle whose source profile was an administrator or locked, **When** an admin imports it, **Then** the destination account preserves that status.
3. **Given** a newly imported account, **When** its import completes, **Then** the account owner receives an email to set a password.
4. **Given** a signed-in user without the instance-admin role, **When** they try to access group imports or all-instance import reports, **Then** access is denied.
5. **Given** an instance admin viewing all import reports, **When** they open the account-move administration page, **Then** each report shows its way in, source or upload, status and results.

---

### User Story 5 - Move from Cal.com (Priority: P3)

A signed-in user transfers supported account data from Cal.com by providing an API key and, if needed, a self-hosted Cal.com address. The imported data follows the same preview, apply and report experience as a Cal.diy bundle. The user reconnects apps that cannot be transferred from Cal.com.

**Why this priority**: This supports users moving from Cal.com while reusing the same destination import experience.

**Independent Test**: Import a Cal.com account with supported profile, schedules, event types and bookings; verify results, app reconnection warnings, and that the provided API key is not retained after the import.

**Acceptance Scenarios**:

1. **Given** a signed-in user with a valid Cal.com API key, **When** they start an import, **Then** the default Cal.com address is offered and they can provide a different address for a self-hosted service.
2. **Given** a successful Cal.com read, **When** the user previews and confirms the import, **Then** supported profile, schedule, event-type and booking data is imported through the standard import experience.
3. **Given** a Cal.com import, **When** the report is shown, **Then** it identifies apps that need to be reconnected and the API key is not stored for later use.
4. **Given** the Cal.com service rejects the credentials or cannot be reached, **When** the import fails, **Then** the user sees an actionable failure in the report without their API key being retained.

### Edge Cases

- A bundle omits optional categories or contains a user-selected subset; the importer applies the available valid content and reports skipped or missing categories.
- A bundle has an unsupported format version, is corrupt, or exceeds the configured maximum size; it is rejected before account data is changed.
- A bundle link expires, redirects to an authentication page, or returns an error page; the import fails with an explanation sufficient to distinguish access and server errors.
- A source image cannot be fetched; the import report identifies the affected image and the rest of the account import remains reviewable.
- An existing booking with the same unique booking link has changed since export; re-import updates the existing booking and does not send attendee notifications or create duplicate calendar events.
- Imported app connections cannot be restored on the destination; the report identifies the affected apps for reconnection.
- App connection secret values are never included in user-facing previews or reports.
- A booking refers to an event type whose slug is renamed because of a destination conflict; the booking remains associated with the corresponding imported event type.
- A webhook is imported; it remains disabled until explicitly enabled on the destination.
- A user has no event types or bookings, or an import is retried after some categories succeeded; empty and previously completed categories do not prevent a successful report or create duplicates.
- An instance admin disables the account-move feature; export, import and import-based sign-up are unavailable until the feature is enabled.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The service MUST allow every signed-in user to request and manage an export of only their own account.
- **FR-002**: An export MUST include the user's profile settings, schedules and exceptions, event types and booking fields, app connections and calendar selections, hosted bookings and their attendee answers and references, and webhook subscriptions. It MUST exclude passwords, two-factor secrets, backup codes, and data belonging to other users.
- **FR-003**: The service MUST provide a downloadable bundle and a shareable link that does not require a source-instance session, remains usable for seven days, and can be used repeatedly during that period. Deleting or replacing an export MUST invalidate its prior link, and exports MUST be removed automatically after seven days.
- **FR-004**: A user MUST be able to import a bundle into their own signed-in account by file upload or bundle link, up to the configured maximum bundle size, which defaults to 200 MB.
- **FR-005**: Before an import is applied, the user MUST be shown the data categories to be created, updated or skipped, naming conflicts and applicable warnings.
- **FR-006**: An import into an existing account MUST preserve that account's destination email while applying the remaining supported profile settings from the bundle.
- **FR-007**: Event types MUST be matched by slug within the target account: a match is updated, a new slug is created, and a conflict that cannot be matched to the import is renamed without overwriting an unrelated event type.
- **FR-008**: Imported bookings MUST retain their unique booking links. A matching booking MUST be updated and a non-matching booking MUST be created. Imported bookings MUST belong to the destination user and corresponding imported event type.
- **FR-009**: Repeating an import MUST update previously imported records and avoid duplicate event types, bookings or other supported records.
- **FR-010**: Supported app connections and their selected and destination calendars MUST be restored for the destination account. Any connection that cannot be restored MUST be identified in the import report for user action.
- **FR-011**: Imported profile and event images MUST be available from the destination instance so they do not depend on the source instance remaining online.
- **FR-012**: Importing bookings MUST NOT send attendees email or text messages, deliver webhooks, or create duplicate calendar events. Existing calendar events MUST remain associated with the imported bookings when their references are available.
- **FR-013**: Imported webhook subscriptions MUST be created disabled.
- **FR-014**: Each import MUST provide a report showing created, updated, skipped and failed outcomes by category, with warnings and actionable download failure details.
- **FR-015**: While an import source is retained, the user who started it MUST be able to rerun it from its report. Instance admins MUST be able to view and rerun imports across the instance, with each report showing its way in, source or upload, status and results; users MUST only be able to view and rerun their own imports.
- **FR-016**: When sign-up is open, a person MUST be able to create an account by importing a bundle, setting a password, and using the bundle profile's name, email, username when available, time zone, locale and booking-page settings. A previously confirmed source email MUST not require confirmation again.
- **FR-017**: Sign-up by import MUST direct a person to sign in and import into their existing account when the bundle email already belongs to an account on the destination instance.
- **FR-018**: Instance admins MUST be able to import multiple bundles or bundle links, creating a separate account from each profile and preserving its source administrator and locked status. Each new account MUST receive an email to set a password.
- **FR-019**: A signed-in user MUST be able to import supported profile, schedule, event-type and booking data from Cal.com using a supplied API key and an editable service address. The API key MUST be used only for the import and MUST NOT be retained.
- **FR-020**: Cal.com import results MUST identify apps that require reconnection because their connections are not available through the source service.
- **FR-021**: The feature MUST be controllable by an instance feature setting, disabled for the beta rollout by default and enabled by default beginning with the v6.5 general release.
- **FR-022**: Export and import MUST show progress while work is underway and retain per-category outcomes so users can understand and retry incomplete work.
- **FR-023**: App connection secrets MUST NOT appear in user-facing previews or reports. Restored connections MUST be available only to the destination account owner through use of the connected apps.

### Key Entities *(include if feature involves data)*

- **Move bundle**: A portable, versioned file containing one user's supported profile and scheduling data, hosted bookings, app connection details, and webhook subscriptions.
- **Export**: A user's generated bundle, download availability, time-limited share link and readiness or deletion state.
- **Import**: An attempt to apply a bundle or Cal.com account data to a target account, including its source, progress, outcome and report.
- **Import report**: Per-category results, conflicts, skipped items, failures and warnings that support review and reruns.
- **Target account**: The existing or newly created destination user to whom imported profile and account data belong.
- **Hosted booking**: A booking owned by the moving user, including its attendees, answers, status, time, event type association and persistent attendee links.
- **Connected app**: An app installation and its account connection and calendar choices needed to restore the user's existing integrations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of users with a supported account complete export and import into a destination account in under 10 minutes of active work.
- **SC-002**: For moves where the destination serves the same booking domain, 100% of imported bookings retain working booking, reschedule and cancellation links sent before the move.
- **SC-003**: Fewer than 10% of users with transferable connected apps need to reconnect an app within 14 days after a successful move.
- **SC-004**: 100% of repeated imports of the same bundle update matching records without adding duplicate bookings or event types.
- **SC-005**: 100% of exported bundles contain only the exporting user's profile, event types, schedules, apps and hosted bookings, with no other users' private data or excluded authentication secrets.
- **SC-006**: An instance admin can submit a group of bundles in one session and see an individual result for every submitted account.
- **SC-007**: At least 90% of failed imports provide a report that identifies the failed category and a user-understandable reason or next action.

## Assumptions

- The first supported bundle format is version 1; import accepts valid subsets so users can remove data they do not want to move.
- Event-type translations are included in the bundle when available, resolving the PRD's first open question in favor of preserving them.
- Imported webhooks remain disabled, resolving the PRD's question about enabling unchanged destinations in favor of preventing unexpected external deliveries.
- Existing booking links are guaranteed to continue working when the destination serves the same domain and the booking is included in the bundle. Changing domains may require a separate redirect or attendee communication and is not part of this feature.
- Only the source user's hosted bookings from the 24 months before export are included; bookings and booking answers belonging to other users are excluded.
- The source instance is not modified by exporting or importing; deleting the old account remains a separate user decision.
- Cal.com import transfers only profile, schedules, event types and bookings that can be read from that service; its apps must be reconnected.
- Uploaded bundles and import source details are retained for up to 30 days to support reruns. Export bundles and links are retained for up to seven days.
- Admin account imports deliberately preserve source admin and locked statuses as requested for organization onboarding. Admin access is limited to destination instance administrators.
- The feature is initially web-app only; ongoing two-way synchronization, migration of API keys or OAuth clients, and imports from other scheduling services are outside this release.
- Self-hosted source instances may be reachable over a private network during a migration; a user can import from a source address that is reachable from the destination instance.
