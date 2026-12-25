<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Research decisions

### Scheduling and authority

**Decision.** Use one SQL claim per open leaver, revision-checked updates, and a time-sensitive five-minute TimedJob. Reuse the target checks in `apps/provisioning_api/lib/Controller/UsersController.php::setEnabled` for group leads. Require account-management delegation for delegated user admins and the specific Offboarding settings grant for offboarding admins. Resolve rights at request time. Snapshot the initiating authority for audit and re-evaluate role assignment authority before making grants.

**Rationale.** A person may lose group authority between opening Accounts and saving. Portable uniqueness plus a revision check also covers HR and cron races on different web nodes.

**Alternatives considered.** UI hiding, a prior SELECT followed by an unlocked insert, and one long transaction spanning storage and mail all leave observable gaps.

### Live Files access and history

**Decision.** Follow the mount-provider pattern in `lib/public/Files/Config/IMountProvider.php` and `apps/files_sharing/lib/MountProvider.php`. Expose a virtual successor mount backed by the leaver’s owned home nodes. Synthetic read-only collections expose eligible trash and versions to DAV clients. Resolve virtual nodes through the same visibility check on directory enumeration, direct reads by ID, search, thumbnails, notes, ZIP and shares. Bind colleague grants to plan generation, recipient and source node. On successor replacement or cancellation reject old grants immediately. At transfer reconcile approved grants to the destination with the same read mask. Maintain independent pre-existing access.

**Rationale.** A server mount serves Files, sync clients and DAV through one permission boundary. `apps/files_trashbin/lib/Trash/ITrashBackend.php` and `apps/files_versions/lib/Versions/IVersionBackend.php` separate listing/reading from mutation. Track stable source storage/node identity and ancestor IDs at delete/move time. For older trash reconcile backend original-location metadata with known folder history. Hide ambiguous ancestry and fail preflight before irreversible work when safe selective purge cannot be established. Never expose raw history backend routes via the grant.

**Alternatives considered.** A Vue-only filter misses DAV and cached share links. An ordinary read-only share of the home exposes excluded descendants. Wholesale trash clearing would destroy unrelated history.

### Transfer and reconciliation

**Decision.** Factor reusable behavior from `apps/files/lib/Service/OwnershipTransferService.php` behind explicit step boundaries. Capture eligible outgoing provider IDs, source identities, destination mapping and incoming sharer group overlap before moving nodes. After transfer update outgoing provider shares in place, preserving token, recipients, restrictions and password hashes. Reconcile per-item effects against the recorded destination before retrying. For incoming grants recheck owner policy and permissions before transfer or one-click sharer approval. Keep legacy command and personal-settings behavior through the original service entry point.

**Rationale.** Existing transfer() interleaves collection, movement, incoming-share processing and outgoing-share restoration. Its incoming merge behavior and best-effort skips cannot certify ordered, reportable offboarding completion. Preserve its encryption/storage preflight checks, and establish destination quota, provider capabilities and selective history purge support before disabling the leaver.

**Alternatives considered.** Calling the existing command as one step cannot checkpoint share outcomes or gate incoming access. Recreating outgoing shares loses stable public URLs.

### HR identity and delivery

**Decision.** Combine candidate lookups for primary_email and email and verify each effective primary using the semantics of `lib/private/User/User.php::getEMailAddress`. Deduplicate UIDs before testing uniqueness. Store the connector signing key with ICrypto. Verify the signed envelope before mapping. Commit deduplicated input and callback intents alongside the plan.

**Rationale.** The lookup in `lib/private/User/Manager.php::getByEmail` alone can miss an effective primary address. HTTP retries and outages must be independent of account state. Follow typed OCS management patterns from `apps/webhook_listeners/lib/Controller/WebhooksController.php` and restrict destination handling in the HTTP client per request.

**Alternatives considered.** First-match identity lookup can disable a different account. Synchronous callback acknowledgement makes HR downtime block cutoff.

### Cutoff dependencies and delivery

**Decision.** Use core's device wipe handshake, explicit per-item reconciliation and DAV's existing absence service with indefinite-end support. Render PDF on the server from the same immutable snapshot as the report, using the app-bundled dompdf package with remote resources disabled. Details and registry reference are in [the worker contract](contracts/cutoff.md).

**Rationale.** Offline devices need to retain their wipe handshake. Existing absence consumers expect finite dates. The report needs a downloadable artifact even after the participant closes the browser.

**Alternatives considered.** Deleting every token before requesting wipe loses the device handshake. Printing an HTML view leaves report generation dependent on the viewer. A blind SMTP retry can duplicate delivery after a lost acknowledgement.

### Operational defaults

**Decision.** Resolve daylight-saving transitions and same-day scheduling as described in [the data model](data-model.md). Limit report access to its named recipients. Use an aggregate-only survey export when the instance has opted in.

**Rationale.** Keeping the chosen instant and local calendar date together preserves the agreed cutoff across worker restarts. Participant and administrator plan access is broader than report distribution.

**Alternatives considered.** Computing cutoff anew on every scan makes already-scheduled plans sensitive to later configuration changes. Exporting per-user metrics discloses more than the monthly measures require.
