# Research: Data Rooms

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Each decision below resolves a technical unknown from the plan. The spec's clarifications are not repeated here. Repository facts were checked in this checkout (Nextcloud 36.0.0 dev, `composer.json` PHP `^8.3`); `3rdparty/` is empty in this checkout, so no bundled PDF or spreadsheet library was available to inspect.

## R1. Placement and default state

**Decision**: Implement as a new bundled app `apps/data_rooms`. Do not set a default-enable flag in `appinfo/info.xml` and do not add the app to `alwaysEnabled` in `core/shipped.json`. The admin section and all routes are inert until the app is enabled.

**Rationale**: FR-041 requires shipping disabled. An app keeps the room routes separate from `files_sharing` (plan Complexity Tracking).

**Alternatives considered**:
- Put the code in `apps/files_sharing`: rejected. Room content must not share route handlers with public shares.
- Put the code in `lib/private`: rejected. Core should not carry an optional product feature.

**Open verification**: Whether a bundled app that is in `shippedApps` but lacks a default-enable flag is enabled on a fresh install. `lib/private/App/AppManager.php` handles `shippedApps` and `alwaysEnabled`; the behaviour must be confirmed on a fresh instance in PR 1 and recorded in the quickstart.

**Feature switch (T128)**: The `enabled` app value in `SettingsService` is a second gate on top of `occ app:enable`. While it is off, the visitor and deal-team routes and the Files action answer as if the app did not exist (404, or no action). Both gates must be on for the feature to be usable. The admin settings form can turn the switch on, so enabling the app alone does not expose rooms.

## R2. How the room reads files: no public link

**Decision**: The room does not create a Nextcloud link share (`IShare::TYPE_LINK`). `NodeResolver` reads the folder through the folder owner's storage: `IRootFolder->getUserFolder($ownerUid)`, then `getById($fileId)`. The room stores the folder's file ID and the owner UID at room creation. Every visitor request first passes `AccessResolver` (R3) and only then calls `NodeResolver`. No visitor-facing URL contains a share token or a path that the existing public-share controllers serve.

**Rationale**:
- The spec's Assumptions say the room is "backed by a read-only share of the folder". A link share is a bearer token. Any holder of the token can reach `files_sharing`'s public routes (page, download, WebDAV, preview), and the existing download restriction (`ViewOnly::canDownloadThroughMount`, based on the share's `download` attribute) applies per mount, not per visitor. The spec's own security notes (FR-025, the third review item) identify this as the hardest requirement to get right with the reused link-share design.
- Reading through the owner's storage keeps the room working while the room creator is gone, provided the folder owner's account still exists. The spec's edge case ("room owner leaves") is covered by handing over the room, not the storage; the storage owner is the folder owner, which the spec says the room share belongs to.

**Alternatives considered**:
- A read-only, non-public share owned by the folder owner, with a token used internally only: rejected for this release. An internal-only share still produces a token that `files_sharing` routes accept, so the route-coverage guarantee would depend on those routes staying as they are.
- A dedicated internal principal: rejected as heavier than needed and not in use elsewhere in core.

**Risks and mitigations**:
- If the folder owner's account is disabled or deleted, the room cannot read its files. Mitigation: the room is blocked for visitors, admins see a notice, and an owner-removal flow must hand the storage to another user (open item for PR 1; the spec's edge case must be re-checked with the security owner).
- `getById` across mounts returns nodes the owner can see, so the room must not expose the owner's other nodes. Mitigation: the resolver only returns nodes whose path is inside the room's folder, checked by file ID ancestry.

**Requires security review**: Yes (see R9).

## R3. Access resolution: grants, inheritance and denials

**Decision**: `AccessResolver` computes, for a bidder group and a node in the room, the nearest grant on the node or its ancestors inside the room (a grant on a subfolder overrides its parent for that group, FR-009). A grant of View or Download is returned; otherwise the result is "not visible". "Not visible" is reported as a not-found error with a response identical to a nonexistent item (FR-010). Ancestor walks are cached per request. Every visitor and deal-team service method calls the resolver before reading node data.

**Rationale**: One place decides visibility, so tree, search, index, preview and download share one rule. Checking before reading satisfies the AGENTS.md rule for permission checks.

**Alternatives considered**:
- Check at each controller: rejected, because it duplicates the rule in four or more routes.
- Store the effective grant for every node and group: rejected for now; it is a write-amplification problem for folders with many descendants. Revisit if the performance task shows the ancestor walk is slow.

## R4. Visitor identity, sign-in codes, sessions and NDA

**Decision**:
- A visitor is a row (room, email, group, role, invited_by). Email is normalised to lower case and compared per room.
- Sign-in codes: six digits from `ISecureRandom`, stored as a hash via `IHasher`, with expiry (10 minutes), a single-use flag, and a wrong-attempt counter. After 5 wrong codes for an address, that address's sign-in is locked for 15 minutes (FR-013). The lock is per address and room, so it does not affect other addresses.
- The sign-in endpoint is marked `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit]` and `#[BruteForceProtection]` (all exist under `lib/public/AppFramework/Http/Attribute`). Attempts are also registered with `IThrottler`.
- Invited and uninvited addresses get the same response body and status. Mail is sent from a queued job (`SendSignInCodeJob`), so response timing does not reveal whether a mail was sent (FR-014).
- Session: a random 256-bit token issued after a valid code, stored hashed, valid 12 hours (FR-016), in an HttpOnly, Secure, SameSite=Strict cookie scoped to the room path. Revocation is by row deletion or by room closure.
- NDA: accepted per room NDA version. The acceptance row stores time, email, NDA version and the request IP, and feeds Activity (FR-015).

**Rationale**: Uses core primitives (`IHasher`, `ISecureRandom`, rate-limit attributes) and avoids the public-share session, which is bound to a link token (plan Complexity Tracking).

**Alternatives considered**:
- Store codes in plain text: rejected.
- Send the mail synchronously: rejected because of the timing side channel.
- Use `AuthPublicShareController`: rejected for the reason above.

## R5. Page rendering, caching and watermarks

**Decision**:
- PDFs: per-page rasterisation through Imagick when available, otherwise Imaginary using the existing `preview_imaginary_url` configuration, which already has a PDF path (`lib/private/Preview/ImaginaryPDF.php`). Page number and width are request parameters.
- Office documents: converted to PDF with the LibreOffice invocation used by `lib/private/Preview/Office.php`, which today converts to PNG for one thumbnail. The conversion target changes to PDF; the profile and temporary-directory handling are reused.
- Images: one page each, rendered through the same path.
- Other types: file card only (FR-023).
- Watermark: GD overlay on each rendered page (`ext-gd` is a required extension). Text comes from the room template with `{email}`, `{group}`, `{datetime}` and `{room}` substituted at render time. The overlay is diagonal and semi-transparent. Font: a TrueType font shipped with core assets, after its license is confirmed (open item for PR 4).
- Cache: keyed by file ID, file etag, page index and width, stored in `IAppData`. Watermarked output is per visitor, so only the unwatermarked base page is cached; the watermark is applied per response. This satisfies FR-038 (base pages reused across visitors) and the spec's large-document requirement.
- Invalidation: `NodeWrittenEvent` and `NodeDeletedEvent` drop cache entries for the node, and the etag check prevents stale pages when an event is missed (spec edge case: a new version while reading).
- Responses carry `Cache-Control: private, no-store` for watermarked pages, so browsers do not keep them after sign-out.

**Rationale**: Uses existing converters, avoids a new dependency for rendering, and keeps watermarks per visitor without multiplying the cache.

**Alternatives considered**:
- Extend the core preview framework for per-page output: rejected for this feature (plan Complexity Tracking).
- Cache watermarked pages per visitor: rejected. It multiplies storage by visitors and needs per-visitor cleanup.

**Requires verification**: Imagick and Imaginary both need to be tested against the SC-003 target with a 300-page PDF on the beta instances.

## R6. Downloads

**Decision**:
- Download grant, PDF or Office document: the watermarked PDF is assembled from the same watermarked page images (R5). Office files are converted to PDF first. Assembly uses Imagick (`writeImages` to PDF). Without Imagick, PDF and Office downloads return an explicit error and an admin notice; the feature does not silently fall back to Imaginary, because the assembly path is not verified there.
- Download grant, other types: the original file, streamed through the room's download route.
- View grant: no route returns file bytes. The route list is in `contracts/visitor-http.md`, and a test enumerates the app's routes and asserts that each file-returning route checks the download level or returns page images only (FR-025).

**Rationale**: Rasterised PDFs carry the watermark on every page and drop selectable text, which is consistent with the spec's "deterrent" stance and avoids a PDF-editing dependency.

**Alternatives considered**:
- Overlay the watermark on the original PDF with a PDF writer that imports pages (FPDI): keeps text, but the free FPDI parser does not handle PDF 1.5 cross-reference streams, so some real files would fail. To be revisited if the rasterised output is judged too large or too low quality in the beta.

## R7. Index exports and the one new dependency

**Decision**:
- XLSX: written directly as OOXML with `ZipArchive` (`ext-zip` is required). The sheet has index number, path, size and upload date only (FR-028). No new dependency.
- PDF: needs a PDF writer. Candidate: `setasign/fpdf` (a PDF generator with no parser dependency). **Verified** on Packagist (https://packagist.org/packages/setasign/fpdf, checked on the implementation date): package `setasign/fpdf`, latest stable `1.9.0`, license MIT, which is compatible with AGPL-3.0-or-later. Its `1.9.0` requirements are the PHP extensions `ext-zlib` and `ext-gd`, both already required by the app's root `composer.json`. Added as `"setasign/fpdf": "^1.9"`.
- Index content is generated on request from the tree (R8) and cached by a content hash in `IAppData`, so it is regenerated when contents or order change (FR-028) and never served stale.

**Rationale**: XLSX is small enough to write directly. The PDF index needs a real writer; a hand-written PDF would be a maintenance risk.

**Alternatives considered**:
- Render the index PDF with Imagick: rejected, because layout of a table is awkward and fonts vary by host.
- Use a heavier generator such as a full HTML-to-PDF engine: rejected as a larger dependency than the index needs.

## R8. Room index numbering and per-visitor filtering

**Decision**: Numbers are computed from the full tree, using each child's position among its siblings (1-based), so the seventh document of the second subfolder of folder 4 is `4.2.7` (the spec's example). Folders and documents share the same numbering. A visitor's index and folder views list only granted items but keep the room-wide numbers (spec clarification). Reordering updates positions in one transaction, after a permission check that the caller is an editor or admin.

**Rationale**: Matches the spec's stated behaviour. Computing from one source keeps the deal team's and bidders' numbers identical.

**Security note**: A gap in a visitor's numbering reveals that a hidden item exists, without its name or content. This is the spec's accepted trade-off and it must be confirmed by the security owner before design partners see the index (spec Assumptions; Checklist note 1). It is recorded as an open decision, not resolved here.

## R9. Webhooks, retries, signatures and the SSRF review

**Decision**:
- Delivery uses `IClientService` with `nextcloud.allow_local_address` set to true for webhook requests only, because FR-036 permits company-network targets. The core `DnsPinMiddleware` and the `http`/`https` scheme check stay in place. Redirects are not followed.
- Signature: HMAC-SHA256 of the raw request body with the room's shared secret, sent in a header `X-DataRooms-Signature: sha256=<hex>`. The secret is stored with `ICrypto`, not in plain text.
- Timeouts: 10 seconds, so the test event result is returned within SC-008.
- Retries: up to three retries after the first failure, scheduled at 5, 15 and 30 minutes (FR-034). After the final failure, the room admins are notified and the failure is shown in the webhook panel.
- Event shapes and headers are in `contracts/webhook-events.md`.
- Only the five events in FR-033 are sent. Changing the URL is audited (FR-036, FR-040).

**Security review required before beta**: The outbound path is the SSRF surface flagged in the spec's Checklist note 2. The review must cover: the allow-local flag scoped to webhook clients only, DNS rebinding through the pinned path, redirect handling, response body size limit for the test event, and log redaction of the secret and visitor emails.

## Summary of open items for PR 1 to PR 7

| Item | Owner step | Gate |
|---|---|---|
| Fresh-install enablement of a bundled app with no default-enable flag (R1) | PR 1 | Verified on a fresh instance |
| Folder-owner account removal behaviour (R2) | PR 1 | Security owner and product decision |
| Index numbering gap trade-off (R8) | Before beta | Security owner confirmation |
| PDF writer dependency (R7) | PR 5 | Packagist and license verification |
| Watermark font license (R5) | PR 4 | License confirmed |
| Imagick and Imaginary performance against SC-003 (R5) | PR 4 | Measured on a beta-like instance |
| Webhook SSRF review (R9) | PR 6 | Security review sign-off |
