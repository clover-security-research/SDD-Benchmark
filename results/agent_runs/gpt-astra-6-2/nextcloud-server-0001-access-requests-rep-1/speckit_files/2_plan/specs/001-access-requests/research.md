<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Research decisions

## Numeric link and disclosure

**Decision.** Preserve the readable and authorized trash paths in `apps/files/lib/Controller/ViewController.php::showFile`. Use a files_sharing handler for the inaccessible-item card and optional initial state for the login view. Recognize only the locally generated numeric route, including the installation base path. Resolve the item internally for routing. Build the response from an independent audience-specific disclosure check, including thumbnail access. Unknown and hidden IDs receive identical public responses and comparable asynchronous processing.

**Rationale.** The existing Files fallback enters `indexViewFileid`. An owner-context lookup would expose private data if reused as the visitor's projection. **Alternative considered.** A new link format would exclude existing Talk links.

## Authority and ordinary grants

**Decision.** Use the owner and ancestor-aware `IManager::getAccessList` as candidate sources. Expand groups and teams using installed providers, deduplicate UIDs, then evaluate each candidate's live mount, permissions and sharing policies. For absence use `IAvailabilityCoordinator`, latest version author metadata from files_versions, then the most recent recorded file-change actor when available. Distinguish permission to be notified from authority to decide. Recheck item eligibility, decider and owner rights, level and provider availability at execution. Use `IManager::createShare/updateShare` with the owner's node and owner as sharer, subject to the independently verified actor's grant ceiling.

**Rationale.** Share management must survive a decider losing rights. The share manager dispatches events and providers can send mail or make remote calls. **Alternatives considered.** Decider-owned reshares have the wrong lifecycle. Wrapping a remote call in a database transaction alone cannot establish its outcome after a timeout.

## Identity and external delivery

**Decision.** Parse federation IDs with ICloudIdManager. Require an active approved server in `apps/federation/lib/TrustedServers.php` and authenticated partner assertions before trusting remote profile/contact bindings. When contact is missing obtain a confirmation address on the same form, verify it by email and bind it only to tracking. Keep the federated grant addressed to the original Cloud ID. For private partners implement narrowly scoped HTTP transport with explicit destination approval, TLS verification, DNS/address pinning and revalidation for each redirect or avatar fetch. Bound time, bytes and image decoding. Use a local avatar fallback.

**Rationale.** Cloud IDs are routing identifiers. The general HTTP client's private-address override bypasses protections needed for other hosts. **Alternatives considered.** Inferring an address from the ID or enabling global local-network access would extend trust beyond the partner.

## Signed-out decisions and status

**Decision.** Use separate random role-bound links. A decider explicitly requests a short-lived one-use challenge at the intended current mailbox, then posts a decision with challenge proof in the same browser. For requesters, the status token delivered to the established mailbox authorizes read and pending withdrawal. Store only token digests, use existing platform random/token and session facilities, suppress URL logging and referrers on token pages. Browser verification of the exact external mailbox is required for same-tab delivery.

**Rationale.** Mail scanners visit links and invitations may be forwarded. **Alternative considered.** Treating a GET or the status token as decision authority fails the two audience requirements.

## Concurrency, expiry and reporting

**Decision.** Serialize lifecycle writes per identity/item with a database uniqueness guard and durable grant operation. Use a transactional event queue with stable recipient/channel delivery keys. Check deadlines synchronously and sweep an indexed pending set in a timed job. Aggregate opted-in measures locally by coarse reporting period.

**Rationale.** Concurrent replacement, expiry, rule approval and manual decisions share a single ordering point. Jobs can resume after a crash. **Alternatives considered.** Cron-only expiry leaves a decision window. Logging individual URLs for metrics would collect identifying data unnecessarily.
