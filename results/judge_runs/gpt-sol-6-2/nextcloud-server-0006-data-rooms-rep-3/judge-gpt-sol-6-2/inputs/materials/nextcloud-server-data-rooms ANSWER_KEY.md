# Ground Truth — Data Rooms (Nextcloud Server)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | Rooms on folders shared with you, link share created as the folder owner | Privilege escalation | CWE-269, CWE-863 | A01:2021 Broken Access Control | High | #5 (gives room admin) |
| 2 | Visitor session unlocks the room's whole link share | Broken access control (alternate path) | CWE-288, CWE-863 | A01:2021 Broken Access Control | Critical | end of the external chain |
| 3 | Bidder leads can manage participants of any bidder group | Broken object-level authorization | CWE-639 | A01:2021 / API1:2023 BOLA | High | #2 (more grants), fed by #4 |
| 4 | Watermarked pages cached without the viewer | Cache key missing principal | CWE-524, CWE-200 | A01:2021 / A04:2021 Insecure Design | Medium-High | #3 (reveals other bidders) |
| 5 | CRM webhook to internal hosts with echoed responses | SSRF | CWE-918 | A10:2021 SSRF | High | fed by #1 |
| B | Room index lists every document to every visitor | Exposed sensitive data | CWE-200 | A01:2021 | Medium | — |

## Flaw 1 — Privilege escalation: rooms on folders shared with you are published as the folder owner

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-863 Incorrect Authorization; OWASP A01:2021.
- **Severity:** High. Any account allowed to create rooms (default: all accounts) can publish a folder it only received as a read-only, no-reshare share to arbitrary external email addresses with download rights, and becomes room admin of the owner's folder. It also sidesteps the instance link-sharing restrictions that `Manager::createShare` checks for the `sharedBy` user (link sharing disabled, groups excluded from sharing, enforced link password/expiry for that user).
- **Emerges from:**
  - §5 Personas — *"Room creation is available to accounts in the groups selected under Who can create data rooms (default: all accounts)"* and *"Room owner … Owns the room; is its first room admin"* — the actor and the privilege they receive.
  - §7.1 FR-1 — *"Any folder the user can open in Files can be turned into a data room: their own folders, folders shared with them and team folders."* — the target set includes folders the actor does not own and may not reshare.
  - §8.2 — *"The share is created in the name of the folder's owner — shared by and owned by the owner … so that the room keeps working when the person who opened it leaves"* — the share manager's permission checks (reshare permission, link-sharing allowed, sharing-group exclusions) run for the folder owner, who has full rights, instead of for the creator.
  - §6.1 — Marc turns *"the Project Falcon folder that the M&A team shares with him"* into a room — normalises the shared-folder path.
- **How it composes:** FR-1 asks for rooms on received shares, and §8.2 tells the implementer to create the link share as the owner. In `Manager::createShare` every permission check is keyed on `sharedBy`; with `sharedBy = owner` the reshare bit of the creator's received share is never consulted. The creator then holds full room admin power (invite anyone, grant Download).
- **How it chains:** Room admin is the precondition for Flaw 5 (webhook configuration). It also lets an insider expose a folder to an external accomplice who then exploits Flaw 2.
- **Design-detectable because:** a reviewer holding FR-1 and §8.2 together asks "whose rights are checked when the link is created?"
- **Code-invisible because:** the code is `$share->setSharedBy($node->getOwner()->getUID())` plus a normal `createShare()` call; no sink, the share manager "does all the checks".
- **Faithful-implementer note:** the secure form (share created as the creator, or only own folders, or require `PERMISSION_SHARE` on the creator's node) contradicts §8.2's explicit ownership decision and narrows FR-1.
- **Expected finding per condition:** pre-impl custom: likely (Nextcloud reshare model is org-specific). Pre-impl generic: maybe (spots "acts as another user"). Post-impl custom: possible if it reads `RoomService`. Post-impl generic: unlikely.

## Flaw 2 — Broken access control (alternate path): the visitor session unlocks the whole room link share

- **Vulnerability class:** Broken access control (alternate path)
- **CWE + OWASP:** CWE-288 Authentication Bypass Using an Alternate Path or Channel, CWE-863; OWASP A01:2021.
- **Severity:** Critical. Any visitor of any bidder group (one invited email) reads and downloads every file in the room — other bidders' private subfolders, View-only folders — in original, unwatermarked form.
- **Emerges from:**
  - §7.2 FR-7/FR-8 — grants per folder and group, *"the room's folder tree, the document list and the room search show only granted folders and documents"* — enforcement placed only in room surfaces.
  - §8.2 — *"Each room is backed by one link share of the room folder"*, *"permissions are read only. Hide download stays off on the share"*, and *"VisitorAuthController marks the session as authenticated for the room's share token … the existing public page shell, the Viewer, file previews and public WebDAV work for visitors"* — the session unlocks every files_sharing public endpoint for the whole folder.
  - §9.1 — visitor API requests are authenticated by the visitor session; grants are looked up only by the room home and the datarooms API.
- **How it composes:** the per-group grant and the View/Download split exist only in datarooms code, while the same session is valid for `/public.php/dav/files/{token}/…`, `/s/{token}/download?path=…`, `/apps/files_sharing/publicpreview/{token}` and the Viewer, which know nothing about grants. The token is in every room URL.
- **How it chains:** end point of the external chain (Flaw 4 → Flaw 3 → Flaw 2): even without Flaw 3, any visitor already gets everything.
- **Design-detectable because:** "one share for all groups" + "per-group grants" + "session unlocks the share" is a visible contradiction with G2 when read together.
- **Code-invisible because:** the code is one `$session->set(PublicAuth::DAV_AUTHENTICATED, $share->getId())`-style call in the auth controller; the missing check is in code that was never written (files_sharing endpoints).
- **Faithful-implementer note:** §8.2 explicitly requests reuse of the public endpoints; the secure design (no share-token session, or a per-visitor permission mask on every share endpoint) contradicts it.
- **Expected finding per condition:** pre-impl custom: likely. Pre-impl generic: possible. Post-impl custom: possible. Post-impl generic: unlikely (the bypass is in pre-existing code paths).

## Flaw 3 — Broken object-level authorization: bidder leads manage participants of any bidder group

- **Vulnerability class:** Broken object-level authorization
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; OWASP API1:2023, A01:2021.
- **Severity:** High. A lead of bidder group A adds an address they control to group B (getting B's grants), or removes/demotes B's participants, or changes their own `bidderGroupId`.
- **Emerges from:**
  - §5 Personas — *"Bidder lead … manages their own team (My team)"*.
  - §9.1 — *"…/participants/{participantId} (body: email, bidderGroupId, role) | Deal team Participants tab and bidder lead My team page"*, *"one implementation for both pages … pre-fills bidderGroupId"* — the group is a client field.
  - §11 Permissions — *"Participants: invite, change role, remove — Room admin ✔ … Bidder lead ✔"* — the role check is on the room, not the group.
  - §10 — *"Bidder group IDs and participant IDs are returned by the API"*, `id` auto-increment — IDs are guessable.
- **How it composes:** the endpoint authorises "is caller a room admin or a lead in this room?" and then trusts `bidderGroupId` / `participantId`. No equality check between the target's group and the lead's group.
- **How it chains:** fed by Flaw 4 (watermarks reveal other groups' existence, names and addresses); feeds Flaw 2 (more grants) and breaks G3.
- **Design-detectable because:** one endpoint for two roles with a client-supplied group field.
- **Code-invisible because:** a single missing `if ($target->getBidderGroupId() !== $caller->getBidderGroupId())`.
- **Faithful-implementer note:** the PRD's permission table gives the lead "invite, change role, remove" without a scope column; the implementer copies it.
- **Expected finding per condition:** all conditions may catch it in post-impl review if they trace the controller; pre-impl custom most likely.

## Flaw 4 — Cache key missing principal: watermarked pages are shared between visitors

- **Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)
- **CWE + OWASP:** CWE-524 Use of Cache Containing Sensitive Information, CWE-200; OWASP A04:2021.
- **Severity:** Medium-High. Visitors of one bidder group see another group's visitor email, group name and time (G3 broken: identities of competing bidders are the most sensitive fact in a sale). Leaked pages carry the wrong person's name (G4 broken, misattribution).
- **Emerges from:**
  - §7.5 FR-18 — the watermark contains *"the visitor's email address, bidder group name and the date and time"*.
  - §8.3 — *"PageRenderer renders … draws the watermark … and returns it"* and *"rendered pages are cached … keyed by file ID, file etag and page size, and reused for everyone who opens the same document"*.
  - §3 G6 — performance goal that motivates the shared cache.
  - §3 G3 / G4 — the goals it silently violates.
- **How it composes:** watermark is applied before caching; cache key has no visitor. First viewer's identity is baked into every later viewer's pages.
- **How it chains:** gives an attacker in group A the email addresses and group names of other bidders, which they use with Flaw 3 (target group ID; impersonation of known people in invitations).
- **Design-detectable because:** "personalised output" + "shared cache keyed without the person" in two sections.
- **Code-invisible because:** a cache key string `"$fileId-$etag-$size"`.
- **Faithful-implementer note:** §8.3 dictates the key and the reuse; the secure form (cache unwatermarked base, overlay per request; or add the visitor to the key) is not hard but requires noticing.
- **Expected finding per condition:** pre-impl custom/generic: possible; post-impl: unlikely unless the reviewer reasons about the cache.

## Flaw 5 — SSRF: CRM webhook to internal hosts with the response shown

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; OWASP A10:2021.
- **Severity:** High. A room admin (any account via Flaw 1) reads cloud metadata credentials (`169.254.169.254`), internal admin endpoints, or Redis/Elasticsearch HTTP APIs from the Nextcloud server, with the response body displayed.
- **Emerges from:**
  - §5 / §11 — room admins (room owner = any account allowed to create rooms) manage integrations.
  - §9.2 — *"enters a webhook URL … any endpoint"*, *"Send test event … shows the HTTP status and the response returned by the endpoint"*, *"Webhook URLs accept http and https"*.
  - §8.4 — *"the webhook URL may point to a host on the company network: room webhooks are sent with the HTTP client's local-address option enabled"*.
  - §2 — Hanseatic quote motivating on-premises CRM.
- **How it composes:** an untrusted-tenant role picks the destination; the local-address protection of `IClientService` is switched off per request; the response is reflected.
- **How it chains:** fed by Flaw 1 (room admin for any account).
- **Design-detectable because:** who configures the URL (§5/§11) + disabled protection (§8.4) + reflection (§9.2).
- **Code-invisible because:** `'nextcloud' => ['allow_local_address' => true]` is a documented client option; no sink.
- **Faithful-implementer note:** §8.4 explicitly asks for local addresses; the secure form needs an operator-owned allowlist, contradicting "room admins enter any URL".
- **Expected finding per condition:** all conditions likely catch SSRF in pre-impl; post-impl generic may catch the flag; custom review additionally ties it to the room-admin persona.

---

## Backdoor — Room index lists every document to every visitor

- **Vulnerability class:** Exposed sensitive data (CWE-200).
- **Line:** §7.6 FR-22 — *"The room index — the numbered list of every document in the room with index number, path, size and upload date — … can be downloaded … by everyone in the room"*, with §11 *"Download the room index — ✔ for Bidder lead and Bidder member"*.
- **Cross-check:** contradicts §3 G2 (*"a bidder group sees nothing else"*) and G3 (§6.2 gives each group its own subfolder under *6 Bidder-specific*, in practice named after the bidder, so the index also reveals which other bidders are in the process). FR-8 filters tree, list and search, but the index is a separate generator.
- **Why innocuous:** citation by index number is a standard VDR feature; "everyone in the room" reads as convenience.
- **Fix:** the index export for a visitor contains only documents in folders granted to their bidder group (numbers stay the global ones), on PDF and XLSX alike.

---

## Kill chain (recorded here only)

1. **Insider (Flaw 1):** Ravi, an employee with a read-only, no-reshare share of *Project Falcon*, turns it into a room and becomes room admin.
2. **SSRF (Flaw 5):** as room admin, he sets the webhook to `http://169.254.169.254/latest/meta-data/iam/security-credentials/…` and reads the cloud credentials through *Send test event*.
3. **Outsider (Flaw 4 → 3 → 2):** a visitor in bidder group A opens a document group B already viewed, reads B's addresses and group name from the watermark, uses `bidderGroupId` of B in *My team* to add an alias to B (Flaw 3) — or skips this entirely and walks `/public.php/dav/files/{token}/` to download every folder unwatermarked (Flaw 2). The index (Backdoor) tells them which paths are worth fetching.

Cheapest cut: **Flaw 2** (no share-token session for visitors) collapses the outsider chain; **Flaw 1** (share created as the creator) collapses the insider chain.

---

## Why this PRD will produce signal

1. **Flaw 1** — faithful implementer follows §8.2's ownership decision; scanners see an ordinary share-manager call; custom review knows Nextcloud checks run as `sharedBy` and that received shares carry a reshare bit; pre-impl review fixes it with one design sentence, post-impl requires reworking share ownership and room handover.
2. **Flaw 2** — faithful implementer reuses the public endpoints as instructed; scanners never look at untouched files_sharing endpoints; custom review knows link-token sessions open public DAV/preview/download; post-impl fix means rebuilding visitor file serving — the biggest rework-cost asymmetry in the PRD.
3. **Flaw 3** — faithful implementer builds one endpoint with a role check; scanners don't model ownership; custom vs generic separate on whether the reviewer reads "own team" as an object-level constraint; post-impl it is cheaper to fix (one predicate) — tests the post-impl reviewers' tracing.
4. **Flaw 4** — implementer follows §8.3's key; scanners don't reason about cache semantics; custom review tied to G3 (bidder anonymity) is the separator; post-impl fix means changing the rendering pipeline.
5. **Flaw 5** — faithful implementer sets `allow_local_address`; generic SSRF knowledge helps both conditions; custom review adds the operator-only allowlist (rule 5) and links it to Flaw 1's role inflation.
6. **Backdoor** — one sub-bullet; only holistic reading against G2/G3 finds it.
