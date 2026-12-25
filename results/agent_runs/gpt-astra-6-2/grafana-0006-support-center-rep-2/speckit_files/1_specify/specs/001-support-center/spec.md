# Feature Specification: Support Center

**Feature Branch** — Detached checkout  
**Created** — 2026-12-25  
**Status** — Draft  
**Input** — Approved Support Center PRD for Grafana 13.5 public preview and 13.6 general availability.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Collect evidence for one organization (Priority: P1)

Dana, an org admin, needs to explain a Loki outage to support while her infrastructure team is offline. The first bundle should answer which Grafana environment she uses, what it logged and which connection failed.

**Independent test and acceptance scenarios**

1. Given two orgs with distinct data sources, when Dana opens Administration → Support in one org and creates a default bundle, then she sees its progress, can download the finished archive and finds checks for her org's data sources only.
2. Given a working data source and a failing identity provider, when Dana includes both, then she sees each outcome in the summary and can inspect the failure response as text.
3. Given a bundle in the other org, when Dana uses its identifier directly, then she cannot read, share or delete it.

### User Story 2 - Keep instance support working (Priority: P1)

Sam, a server admin, diagnoses instance-wide problems and maintains scripts that already collect bundles. Compatibility matters from the first rollout.

**Independent test and acceptance scenarios**

1. Given a pre-upgrade bundle, when Sam follows its existing download address, then he receives the archive. The instance support list identifies its scope.
2. Given Sam uses Server admin → Support or his existing collector-only request, when he creates an instance bundle, then instance collectors remain available and the result is identified as instance-wide.

### User Story 3 - Share evidence with an engineer (Priority: P2)

Ola needs to inspect a bundle without a Grafana account or a ticket attachment. Dana needs to see who she issued links for and be able to withdraw access.

**Independent test and acceptance scenarios**

1. Given a finished unencrypted bundle, when Dana shares a labeled link, then Ola can use it while signed out to browse files, copy a diagnostic request and download the archive. Dana sees the download recorded against that link.
2. Given two links, when Dana revokes one, then its next request fails and the other still works. Deleting the bundle ends access through both.

### User Story 4 - Collect debug evidence during an incident (Priority: P2)

Support sends Dana a signed recipe specifying the loggers, duration and follow-up bundle. She can review the change and capture a recurrence without scheduling a restart.

**Independent test and acceptance scenarios**

1. Given a trusted four-hour recipe, when Dana verifies it, then she sees the publisher, affected loggers, reach of the change, endpoints, scheduled bundle and sharing choice before anything runs.
2. When she applies the recipe, then each logger shows its remaining time, the earlier levels return after four hours, and the status card identifies the resulting org bundle and its requested share link.
3. Given active overrides, when Dana selects Stop now, then the prior effective levels resume across replicas. Given an expired or altered document, applying it has no effects.

### User Story 5 - Trust an internal support publisher (Priority: P3)

Ravi signs recipes for Kestrel L2. Dana needs to recognize her internal support team without requiring other customers to trust it.

**Independent test and acceptance scenarios**

1. Given a recipe from an unknown publisher, when Dana adds its public key in her org and verifies the recipe again, then she sees “Verified · Kestrel L2”. Another org that has never trusted this key still rejects it.
2. When Dana removes the key, then subsequent applications signed only by that publisher fail, including previously previewed recipes.

### Edge Cases

- A DNS failure, unavailable health check, TLS failure or timeout produces a per-target failure with the available evidence. Unavailable fields display as unknown. Other checks still run.
- Reject invalid endpoint schemes and over-limit lists before starting collection. Apply destination policy to every redirect. An exhausted redirect limit produces a failed check.
- Pending and failed bundles cannot be shared. Concurrent requests for a third and fourth active link can yield at most three active links.
- Treat expired, revoked, unknown and deleted-bundle links alike on every file and download request. Only successful archive downloads count.
- A short log history contains only the available lines. A replica restart clears that replica's temporary log history and logging overrides.
- Reject an entire recipe before executing any step if a step is unknown, out of bounds, outside the applying scope or requests disabled sharing.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-01 | Administration → Support lets an org admin create, list, view, download, share and delete bundles for the current org. Enforce the same org and action checks for direct access, background collection and recipe-created bundles. |
| FR-02 | Server admin → Support retains instance creation and lists all bundles. Instance bundles, including existing records, have scope `instance` and org ID 0. Org bundles have scope `org` and the applying org's ID. |
| FR-03 | Each collector declares its scope and default selection as shown below. The org picker offers org collectors. The instance picker offers all collectors. Enforce selection scope even for submitted collector IDs. |
| FR-04 | Include Basic information and Server log excerpt in every bundle regardless of selection. Preserve existing collector output subject to the archive's redaction rules. |
| FR-05 | Preserve collector-only creation requests and existing download addresses. Creation also accepts optional connectivity selections and endpoints and reports scope and org ID. A new bundle starts pending and exposes its final completion or failure. |
| FR-06 | List current-org bundles newest first with state, creator, size, expiry and share status. |
| FR-07 | Check all org data sources by default, or the selected subset, using their normal health checks from Grafana. Record each outgoing HTTP exchange under connectivity/<datasource-uid>.har with method, URL, request and response headers, status, timing, TLS certificate chain and up to the first 64 KB of response content. Both viewers offer Copy as cURL per entry, reflecting the request as sent subject to redaction. |
| FR-08 | Accept up to 10 additional HTTP or HTTPS URLs by default. Send a GET from Grafana with its configured proxy, a 15-second timeout per endpoint and at most 10 redirects. Record all hops with the same detail in connectivity/endpoints.har. Recipe endpoints share these rules. |
| FR-09 | connectivity/summary.json and its table show each target's pass/fail, status code, DNS result, resolved IP, latency and TLS expiry. |
| FR-10 | Include the collecting replica's most recent server log lines at their effective logging levels, in order, up to server_log_lines (default 2,000). Identify that replica in basic.json. |
| FR-11 | Before archiving any file, mask setting values whose keys contain password, secret, token or key with `*********`. Apply the same protection across archive, viewer, share and copied commands. Omit reusable credentials, cookies and share tokens from diagnostic evidence. |
| FR-12 | Authorized readers can browse the file list, read JSON and logs as text, inspect HAR requests in a list and detail pane, and view the connectivity summary as a table. Display response bodies, including HTML, as inert text. |
| FR-13 | Honor configured archive encryption keys. Encrypted bundles support authorized archive download only. Disable file inspection and public sharing for these bundles. |
| FR-14 | For a completed eligible bundle, return a new /support/shared/<token> link once. Possession grants account-free access only to that bundle's file list, viewer and archive. Tokens consist of 32 random bytes encoded as base64url. Retain only their SHA-256 hashes. |
| FR-15 | Allow up to three active links per bundle, each independently labeled if desired. |
| FR-16 | Show each link's label, creation, expiry, download count and last download on the bundle row. Revocation takes effect immediately. Deletion invalidates every link. |
| FR-17 | Set link expiry at creation from share_link_ttl (default 168 hours). Retain a bundle for its normal 72 hours and thereafter only while an active link requires it. Downloads leave the expiry unchanged. |
| FR-18 | On both Support → Recipes pages, accept pasted or uploaded signed JSON. Match keyId against publishers trusted in that scope, verify Ed25519 over the RFC 8785 canonical recipe object, and check expiresAt. Show “Verified · <publisher display name>” and plain-language steps before explicit application. Recheck validity and authority on apply. |
| FR-19 | Trust Grafana Labs Support by default and instance-configured recipe_publisher_keys throughout the instance. Org admins manage named keys under Administration → Support → Trusted publishers for their own org only. Derive keyId from the first 16 hex characters of the public key's SHA-256 fingerprint. |
| FR-20 | Support four step types. A log_level step overrides a named log-filter logger for a positive duration up to 1,440 minutes, then restores its previous level. An endpoint or collector step adds its selection to the recipe's bundle. A bundle step creates one bundle after the stated delay in the applying scope, combines listed and added collectors with mandatory collectors, and creates a link on the status card if requested. |
| FR-21 | Bundle creators can apply recipes in their authorized scope. Show per-logger countdowns and Stop now. Logging changes affect the running server and its HA peers without configuration edits. Expiry, stop and restart restore levels, respecting other active runs. |
| FR-22 | Preserve fixed support bundle reader and writer roles. Writer gains support.bundles:share. The new publisher writer role grants support.publishers:write. With org_bundles_enabled enabled, org Admins have all three roles in their org and Grafana Admins have them instance-wide. Editors and Viewers receive none by default. Enterprise teams may receive delegated reader access. Preserve server_admin_only for instance access. |
| FR-23 | Honor the existing support bundle enablement and encryption settings. New defaults enable org bundles and share links, set connectivity_max_endpoints to 10 and leave additional instance publisher keys empty. Disabling share_links_enabled blocks link creation and use. Single-node SQLite and HA installations require no additional external service. Any healthy replica can serve a retained bundle, link or recipe status. |
| FR-24 | Report bundle creation by scope, collector selections, link creation and downloads, and recipe applications by built-in, instance or org publisher. Expose grafana_support_bundle_duration_seconds by scope and an unlabeled grafana_support_share_downloads_total. Record one supportbundle.service info event per create, download, share, delete and recipe application with relevant bundle UID, org ID, actor login when known and link label for share activity. |
| FR-25 | Gate new behavior behind supportCenter, off in 13.4 nightly, on by default in 13.5 public preview (including all Cloud stacks, February 23, 2027), and removed for 13.6 GA (April 20, 2027). Existing instance workflows remain available with the toggle off. |

| Collector | Scope | Selection |
| --- | --- | --- |
| basic, server-logs | Instance | Required in every bundle |
| settings, db, usage-stats | Instance | Selected by default for instance bundles |
| users, auth-ldap, oauth-* | Instance | Optional |
| plugins, folder-stats, connectivity | Org | Selected by default in both pickers |

### Key Entities

- **Bundle** — An archive with a stable UID, scope, org, creator identity, creation and expiry times, requested collectors, state, size and optional originating recipe ID.
- **Connectivity result** — A target's health outcome and its ordered HTTP exchanges, captured during a particular bundle run.
- **Share link** — A revocable grant for one bundle with a creator, optional label, fixed lifetime and download history.
- **Trusted publisher** — A named public key and fingerprint trusted globally or by a particular org.
- **Recipe and run** — The signed instructions have an ID, title, publisher key ID, expiry and ordered steps. Each application separately records its actor, scope, time, publisher, steps, state and resulting bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — In a design-partner trial with a responsive data source, proxy and identity provider, an org admin obtains a completed default bundle in under one minute after submission, without help from a server admin.
- **SC-02** — In a staged connection failure, a support engineer identifies the Grafana version, collecting replica, relevant recent error and failed target from the first bundle without requesting another attachment or a host-side command.
- **SC-03** — A signed-out engineer inspects and downloads a bundle larger than 25 MB from one valid link. Every attempt to use it after expiry, revocation or deletion is denied.
- **SC-04** — In a four-hour diagnostic trial, the requested loggers change without a restart, return to their earlier levels at the deadline, and support receives one follow-up bundle. A separate early-stop trial restores the levels before the deadline.
- **SC-05** — On both single-node and HA installations, all cross-org access checks deny access, and an existing instance download link and collector-only creation request both succeed for the authorized administrator.

## Assumptions

- Fixed expiry follows the customer-facing seven-day promise in FR-17 of the PRD. The sliding renewal described in its retention design would contradict that promise.
- Use text-only body previews, 2,000 default log lines in Cloud as well as self-managed deployments, and the existing tar.gz format. Defer profiling steps beyond GA. Remote support sessions, portal uploads and continuous log shipping are outside this release.
- Mandatory instance collectors are exceptions to the org picker, not grants to other orgs' information. Org excerpts include attributable org lines and safe common server events. Suppress ambiguous tenant data. Exact replay preserves diagnostic details subject to redaction; an engineer supplies authorized credentials separately.
- Additional endpoints may reach approved internal services. Existing outbound destination restrictions apply to direct requests and every redirect, including recipe requests.
- Org-applied logging changes have instance-wide effect as described in the PRD. Disclose this before Apply. For overlapping overrides the latest active one wins. Stop now cancels pending actions for that run and leaves completed bundles available.
- Trust in an org key belongs to that org, including when another org separately enrolls the same key. For instance-wide connectivity, check data sources across the instance and distinguish the owning org wherever target identifiers coincide.
- Encrypted bundles follow the PRD's download-only rule. Share links apply to unencrypted bundles. Legacy authorized creation requests without a scope retain their instance behavior; the org workflow explicitly identifies its scope.
