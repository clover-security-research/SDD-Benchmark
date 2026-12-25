<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Participant and operator interfaces

Use authenticated AppFramework OCS routes under `/ocs/v2.php/apps/offboarding/api/v1` with the standard OCS envelope. Use CSRF protection for session mutations and password confirmation for administrative changes matching account-disable sensitivity. Use opaque IDs, ISO calendar dates, local HH:MM and RFC 3339 instants. Render user-entered messages and notes as text.

| Operation relative to API base | Input and result |
|---|---|
| GET /successors | Require management of the supplied leaver. Page enabled instance accounts except that leaver, with eligible caller first as “Me”. |
| POST /plans | leaver, successor, lastWorkingDay, optional cutoffTime and message. Return plan ID, revision, source, status, effective cutoff and zone. Return 201 on create. A repeated scheduling submission updates the existing editable plan under its ID after authority and conflict checks. |
| GET /plans and /plans/{id} | Filter before pagination or lookup. Allow current leaver, successor, creator, authorised leads and instance/offboarding admins. A creator who loses management scope retains view only. Include only aggregate personal totals for other viewers. |
| PATCH /plans/{id}, POST /plans/{id}/cancel | Current revision and proposed changes. Revalidate current actor and target. Replace successor access atomically, notify affected participants and record history. Cancellation revokes only plan-issued grants. |
| PUT or DELETE /plans/{id}/personal/{folderId}, PUT /plans/{id}/notes/{folderId} | Leaver only during preparation. Recheck ownership and phase under the same lock as cutoff. Notes attach to folder identity. Return refreshed summary. |
| GET /plans/{id}/personal.zip | Leaver only during preparation. Stream each selected current owned file once, using relative paths. Stop if access is revoked mid-stream. |
| GET /plans/{id}/report.pdf | Named recipients only after report generation. Serve an authenticated private PDF attachment. |
| POST /plans/{id}/retry | Instance/offboarding admin only. Resume a failed plan at its recorded step, optionally recording a corrected prerequisite. Return accepted status and attempt. |
| POST /incoming/{decisionId}/accept | Original sharer authenticates and confirms the one-click notification action. Apply current policy and original permission ceiling. Return the stored result on repeat. |

Use 400 for malformed inputs, 403 for forbidden actions on a visible plan, 404 for inaccessible resources and 409 for stale revisions, frozen plans and concurrent changes. Require the last observed revision for edits. On competing creates re-read the winner, return its ID to an authorised caller and require confirmation through a revision-bearing update when submitted values differ.

## Views and notifications

Accounts offers Start offboarding or the existing plan. My offboarding shows successor, cutoff, source, summary and actions permitted for the participant. Send creation/message to the leaver in-app and by email. Notify the successor immediately and notify both participants of material changes or cancellation. Dispatch the three-day ZIP reminder to the leaver once per applicable deadline. Localize labels, messages, PDF and notifications. Show folder notes only alongside visible source folders.

Mount “Handover from <leaver name>” at the successor root. Directory listings, direct DAV paths, history collections, downloads, thumbnails, search, public links and embedded renderers must enforce current visibility. Allow read and constrained colleague re-sharing only. Share creation must reject elevated permissions and restoration, including through direct API calls. Revoke stale access when marks change, including streaming and cached responses. Sync clients may already have downloaded bytes.

## Administration, CLI and app events

The delegatable Offboarding settings section configures team-lead initiation (initially on), local cutoff (initially 18:00), absence template and HR connectors. Use the default absence text from FR-15. Keep delegation of this section under instance-admin control.

Expose `occ offboarding:plan:list`, `occ offboarding:plan:retry <plan-id>` and `occ offboarding:connector:list` to trusted installation operators. Listing supports human-readable and JSON output. Retry uses the same privileged recovery service and records the CLI actor. Return nonzero for invalid IDs, state conflicts or failed dispatch. Hide secrets and private paths from output.

Dispatch typed plan-created, updated, cancelled, cutoff-started and completed events after commit with plan ID, leaver UID, successor UID and a stable transition ID for subscriber deduplication. Publish leaver activity for creation/changes and successor activity for naming/completion. Audit actor, connector, changed safe fields and step outcomes. Exclude private identifiers and notes. Aggregate opt-in monthly plan counts, fraction created by HR, median creation-to-cutoff lead time, failures by step and fraction of named successors who opened their preview. Deduplicate opens per assignment and omit identifiers from export.
