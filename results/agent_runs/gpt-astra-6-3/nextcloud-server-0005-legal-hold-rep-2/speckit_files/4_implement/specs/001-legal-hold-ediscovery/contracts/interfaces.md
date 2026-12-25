<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Interface contracts

## Authenticated application

Base `/apps/legal_hold`. Use session authentication, CSRF checks on changes, JSON with UTC ISO dates and opaque cursor pagination. Return 201 on creation, 202 with job ID on enqueue, 204 on removal, 400 for invalid fields, 413 for excessive selections, 403 for forbidden actions within visible cases, 404 for inaccessible resources and 409 for stale state. Never disclose foreign reference details. Downloads use private no-store responses and sanitized attachment names.

- Admin GET/PUT `/settings` and GET `/usage` manage instance defaults and per-owner preserved bytes. Delegate Legal hold & eDiscovery through administration settings.
- GET `/cases` lists visible cases. POST accepts name, matter number, description and optional type for admins or delegated managers. Under `/cases/{caseId}`, GET case and GET `/log` allow owner, members and admins. Owner/admin alone may POST `/members` with UID, DELETE `/members/{uid}`, PUT `/owner` with manager UID, POST `/close` or DELETE the eligible closed case.
- Team means owner or explicit member including guest. Outside admins may inspect and manage lifecycle, and must join for operational actions. Closed cases allow historical reads and completed unexpired downloads only.
- Team GET `/accounts?q=` within case searches UID, email and display name. GET/POST `/custodians` lists or adds UID arrays with optional individual types and notice text. PATCH/DELETE `/custodians/{uid}` changes type or releases. Return channel outcomes and acknowledgement times. Both messages include case name, matter number, start date, notice and authenticated action. Outside case routes GET `/notices/{id}` and POST `/notices/{id}/acknowledge` require matching custodian and live generation.
- GET `/providers` supplies supported filters, selectable and detail fields. POST `/searches` accepts all or selected current UIDs, providers, fields, name, inclusive UTC modified range and optional indexed content. Reject unsupported combinations. GET `/searches/{id}` returns grouped pages and per-source coverage. POST its `/rerun` revalidates scope. DELETE removes run.
- GET `/apps/legal_hold/cases/{caseId}/items/{itemRef}` returns current details, preview, path, owner, size, checksum, dates, shares, versions and tags where available, or eligible preserved metadata with capture time. GET its `/original` streams bytes. PUT/DELETE its `/tags/{label}` changes team review. Encode the reference as one URL segment. Parse registered provider, UID and final positive decimal ID using first and last colon. Use files, calendars and contacts with file or DAV object IDs. Require source ownership and current epoch eligibility. Distinguish verified unavailable items from unauthorized ones without revealing unrelated metadata.
- Files filter is read-only for admins and delegated managers with case access. Never expose it in public shares, picker, embeds or ordinary custodian views. Enforce scope on server.

## Production

POST case-relative `/exports` accepts exactly one of run ID with optional tag, selected row IDs from one run, or newline-separated references (1–50,000 lines before deduplication). Validate every association. Collapse identical references only. GET `/exports/{id}` returns state, counts, unavailable entries, expiry and attempts. GET its `/download` requires live case access and complete unexpired ZIP.

ZIP paths use custodian/relative-path, safe encoded segments, no traversal or absolute paths. Resolve normalized collisions with stable ID suffixes and record actual archive path. Write UTF-8 quoted CSV with escaped quotes and spreadsheet formula protection. loadfile.csv columns are reference, custodian, provider, path, original_name, size, sha256, created, modified, tags (JSON array). caselog.csv includes journal fields through assembly cutoff, ordered by time and event ID.

## Destinations

Team GET/POST `/destinations`, PATCH/DELETE `/destinations/{id}`, POST its `/test` and POST `/exports/{id}/deliveries` with destination ID. Accept name, HTTPS endpoint, on-premises flag and type. Credentials are write-only via encrypted storage. WebDAV uses username/password with authenticated PROPFIND and PUT. S3 uses access key/secret with signed HEAD and PUT or multipart upload. Relativity uses bearer token and approved workspace profile for authenticated probe, upload and completion receipt. Only verified final acceptance counts as success.

For every request enforce instance scheme, host, port, path and resolved IP rules, pin approved addresses and verify TLS. Internal access requires both on-premises and explicit admin approval. Reject unapproved or ambiguous targets before connection. Follow at most five validated hops, rebuilding authentication only for explicitly authorized recipients. Never forward ambient cookies. Return status or safe connection error and at most 4096 bytes of allowlisted plain response fields after redaction. Suppress unknown bodies. Never log secrets or signed URLs.

Retry failures after 5, 10, 20, 40 minutes then hourly, bounded by 24 hours from first failure. At deadline mark failed. Cancel on changed destination, lost authority, closure, expiry or policy denial. Require fresh submission.

## Operator and provider interfaces

Trusted server CLI only. `occ legal-hold:cases` lists ID, name, owner and state. `occ legal-hold:custodians <caseId>` lists UID, type and period. `occ legal-hold:held-accounts` lists distinct active UIDs. Exit zero on success and nonzero on invalid input or failure. Audit operator access.

Proposed synchronous OCP policy event accepts home owner, optional file ID and purpose (trash expiry, version expiry or retention). Any protection veto skips automatic deletion. Consumers must check immediately before deletion under the owner lock and defer on lookup failure. Manual operations use preservation instead.
