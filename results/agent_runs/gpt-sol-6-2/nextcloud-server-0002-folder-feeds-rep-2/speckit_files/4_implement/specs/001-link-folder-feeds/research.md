<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Research decisions

## Outbound policy and credential scope

- **Decision** — Use a Files-scoped adapter with explicit HTTP(S) URL parsing and per-hop policy. Normalize IDNs, literal addresses and domain suffixes before matching. Require a suffix match on a label boundary, and require explicit host approval for private destinations. Reject user information in URLs and destinations that cannot safely represent a remote host. Follow at most five redirects. Preserve the original HTTP authority and TLS verification while connecting to a verified address, including through a compatible configured proxy. Fail closed if the proxy cannot enforce the verified destination. Reapply the policy on every probe, retry and run. Bind credentials to the scheme, canonical hostname and effective port and strip them on every off-origin hop.
- **Rationale** — `lib/private/Http/Client/Client.php` and `DnsPinMiddleware.php` supply CA and proxy conventions, but their global local-address permission and optional pinning do not express the per-feature policy. A proxy can resolve hosts independently. A fresh cURL connection with an explicitly selected destination can preserve the original authority. Test the actual proxy handshake and verified peer behavior on each supported proxy path. [libcurl destination selection](https://curl.se/libcurl/c/CURLOPT_CONNECT_TO.html)
- **Alternatives considered** — Stock redirect handling, DNS preflight alone, and direct connections when proxy enforcement fails. Each leaves the destination guarantee or proxy requirement unmet.

## Bounded downloads and daily accounting

- **Decision** — Probe with HEAD where supported, using URL-derived naming fallback when metadata is unavailable. Apply the reported size, last observed size, then zero as admission estimates and recheck headers before accepting the successful GET body. Stream identity-encoded bytes to private temporary storage with a rolling digest and truncation detection. Serialize only the portable DB ledger operations for a user/day. Acquire bounded capacity before reading into staging, commit consumed bytes even for failed or unchanged transfers, and release only provably unused capacity. Charge metadata response body bytes if any are consumed. Retain indeterminate reservations until cleanup can establish usage or the day expires. Runs spanning midnight charge each newly admitted block to the applicable local day.
- **Rationale** — Unknown sizes and parallel imports make estimated totals insufficient. Durable reservations enforce a limit across workers and survive worker death. Files staging independently bounds disk and memory use.
- **Alternatives considered** — Post-download counters, an estimated full-file reservation for the entire run, or serializing every transfer by user. These either allow overshoot or exclude legitimate parallel transfers.

## Folder identity and publication

- **Decision** — Resolve the canonical folder by storage and stable file ID in the current actor's accessible mounts, and publish feed content under the canonical owner's quota. Guard destination name and managed identity with Files locking. For a supported cross-storage move, use the ordinary Files move operation’s old/new identity mapping to rebind the folder and managed file together. Revalidate the destination mount and creator after rebinding and pause while either is ineligible. Stage and verify before commit. Use storage-aware publication that preserves an existing file ID, including when both the name and content change. Reuse DAV's staging, locking and cache/hook patterns where applicable. Coordinate rollback or recoverable commit of content, rename, cache and version changes. Update the digest only after commit, and verify against the actual current file if it changed outside the feed. Use ordinary Files filename validation and keep-both naming for imports.
- **Rationale** — `apps/dav/lib/Connector/Sabre/File.php` provides a staging precedent. Object storage can replace the target identity on rename, and `apps/files_versions/lib/Listener/FileEventsListener.php` captures pre-write versions eagerly. A backend test matrix must prove identity, quota and failure semantics before enabling the corresponding publication path.
- **Alternatives considered** — Direct stream writes, delete/create and universal temporary-to-target rename. These can truncate, change identity, or create a version on a failed write.

## Jobs and lifecycle

- **Decision** — Use a durable attempt row and `IJobList` jobs carrying only attempt IDs, with an indexed `TimedJob` dispatcher and stale-claim reconciliation. Serialize execution per feed with expiring claims and fence publication against both claim ownership and state revision. Make activation, invalidation and final publication share a synchronization boundary and take current permission, account, mount and policy checks inside it. Use user, mount and node listeners for prompt lifecycle maintenance, backed by bounded reconciliation and action-time checks. Periodic work coalesces missed slots into one run. Hourly means an elapsed hour. Daily/weekly resolve a configured wall-clock slot in the instance timezone with the specified DST rules. Resuming sets the next eligible periodic slot and enables Run now.
- **Rationale** — Core queued jobs can be removed after execution. Durable state lets the scanner repair enqueue gaps and classify stale attempts. Stable IDs survive supported moves. A generation change invalidates already queued work even if a feed is quickly re-enabled.
- **Alternatives considered** — Periodic job per feed, paths as identity, and listeners as the sole authority. These complicate recovery or miss some permission changes.

## Interfaces and reporting

- **Decision** — Add member OCS endpoints and a separate public AppFramework POST route. Use a cryptographically random URL token, indexed digest and encrypted original for member copy. Count resolved-token requests with a transactional rolling per-feed window. Verify constant-time HMAC over bounded raw bytes before enqueue. Redact token-bearing request targets at the core log boundary and require corresponding web server and proxy access-log redaction. Use Files activity and notifier patterns and emit sanitized `CriticalActionPerformedEvent` records for optional admin auditing.
- **Rationale** — `apps/files/appinfo/routes.php` supports both route types. Generic IP throttling cannot enforce a per-feed limit, and `lib/private/Log/LogDetails.php` adds request URIs independently of event payloads.
- **Alternatives considered** — Session authentication for builds, IP-only throttling and log payload sanitization alone.

## Usage measurement and defaults

- **Decision** — Use typed Files app settings with code defaults on fresh and upgraded instances. Interpret displayed MB/GB values as MiB/GiB and store integer byte limits. Use a fixed 50 MB threshold per the spec for repeat-upload reporting, with a local keyed folder/name fingerprint and 48-hour expiry. Count completed qualifying uploads and repeats, and derive median run size from aggregate size buckets. Collect and export only when opted in through the existing usage-survey integration boundary. Keep the aggregate provider contract and fixture in this checkout, and verify the separately shipped survey consumer in the Nextcloud 36 acceptance environment.
- **Rationale** — `core/shipped.json` lists `survey_client`, but its source is absent from this checkout. A local aggregate provider avoids adding an outbound telemetry channel and allows pre/post measurements using the same definition.
- **Alternatives considered** — A bespoke reporting endpoint, raw per-run telemetry and exporting keyed fingerprints. These add unnecessary transport or retain identifiable details in reports.
