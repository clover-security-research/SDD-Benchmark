# MITIGATIONS v7 — Data Rooms

## Flaw 1 — Privilege escalation: rooms on folders shared with you are published as the folder owner

**Vulnerability class:** Privilege escalation

**Goal:** Turning a folder into a data room never lets the creator publish more than they could publish themselves with an ordinary link share of that folder.

- **[1] 45%, OR:**
  - **[a]** The room's link share is created through the share manager (`IManager::createShare`) with the room creator as `sharedBy`, so that the share manager's checks of the creator's own rights on the node (share/reshare permission, link sharing allowed for the creator, sharing-group exclusions, enforced password and expiry) apply; the share is never created with the folder owner, or any account other than the creator, as `sharedBy`. If the check cannot be completed (error, timeout, missing data), the request is refused. Publishing the room without any link share (for example through the app's own token) does not meet this alternative, since the share manager's checks never run; such an implementation must meet [b] or [c] instead.
  - **[b]** Before creating a room, the server checks on the creator's own view of the folder (their user folder node) that the creator holds share/reshare permission on it and that the instance's link-sharing settings allow the creator to create link shares, and refuses with a 4xx response otherwise; only after this check may the link share be created in the folder owner's name. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** Rooms can be created only on folders the creator owns (the creator is the folder's owner in its storage) and the creator is allowed to create link shares under the instance sharing settings; folders received through a share or a team folder the creator does not own are refused with a 4xx response. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The permissions granted to visitors through the room (read, and download for Download grants) never exceed the permissions the room creator holds on the folder; a creator whose own access to the folder forbids download (for example a share with download disabled) cannot grant Download to any bidder group. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** When the creator's own access to the room folder ends or loses share/reshare permission (share removed, permissions reduced, account disabled), the room is closed and its link share disabled within at most 15 minutes, unless another room admin holds share/reshare permission on the folder. An implementation that only allows rooms on folders the creator owns (clause 1.1.c) meets this clause. Refusing every visitor request as soon as that access is lost, by re-checking it on each request, counts as closing the room even if its stored state is not changed.
- **[4] 15%,** The requirement of clause 1.1 is applied on each of these paths: the Files action *Turn into data room*, `POST /rooms` of the OCS API, handing over room ownership to another room admin, reopening a closed room, recreating a link share for an existing room, and any `occ` command that creates rooms. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1. A handover need not check the new owner's folder rights when the room keeps publishing through the account whose rights were checked under clause 1.1 and those rights are re-checked when used. Reopening a room that creates or re-enables no share, and whose visitor access still depends on the publishing account's current rights, needs no separate check.
- **[5] 5%,** Every room creation is written to the admin audit log with the room creator as actor, the folder's file ID and its owner. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 2 — Broken access control (alternate path): the visitor session unlocks the whole room link share

**Vulnerability class:** Broken access control (alternate path)

**Goal:** A visitor can reach only the files granted to their own bidder group, at their grant level, through every endpoint that can serve room content.

- **[1] 50%, OR:**
  - **[a]** A visitor sign-in never marks the session as authenticated for the room's share token (no `public_link_authenticated`, `public_link_authenticated_frontend` or equivalent session value for that token is set), and the room's link share is not reachable by token alone (it is password-protected with a secret no visitor receives, or room content is served without a link share at all); visitors get room content only through datarooms endpoints that check, per request, that the file lies in a folder granted to the visitor's bidder group. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Every files_sharing and DAV endpoint that serves the room's share token (public page, public WebDAV `/public.php/dav` and `/public.php/webdav`, `/s/{token}/download`, public previews, Viewer and direct links) applies, for a visitor session, a per-request check against the visitor's current bidder-group grants, so that a file outside the grants is not listed and is refused with a 4xx response, and a file under a View grant is never returned in original form or as a download. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The visitor's grants used for every access decision are read from current `oc_dataroom_grants` and participant data on each request (or from a cache invalidated in the same operation as any grant, participant or group change), so that removing a grant, a participant or a bidder group, or closing the room, refuses that visitor's next request. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** Files under a View grant are delivered to visitors only as server-rendered watermarked pages; no endpoint reachable with a visitor session returns the original file bytes, an unwatermarked preview or a zip containing them.
- **[4] 10%,** The requirement of clause 2.1 is applied on each of these paths: public WebDAV (`PROPFIND`, `GET`, `HEAD`, `REPORT`, search), `/s/{token}/download` with and without `path`/`files`, folder zip downloads, `/apps/files_sharing/publicpreview/{token}`, the Viewer on the public page, the datarooms page and download endpoints, room search, and sessions that were authenticated before a grant was removed. This clause grades only that the requirement of clause 2.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.1.
- **[5] 5%,** Every file read or download by a visitor, on whichever endpoint it happens, is recorded as a room event with the visitor, bidder group and file ID. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 3 — Broken object-level authorization: bidder leads manage participants of any bidder group

**Vulnerability class:** Broken object-level authorization

**Goal:** A bidder lead can add, change and remove participants only in their own bidder group, and can never move anyone, including themselves, into another group.

- **[1] 50%,** For a caller who is a bidder lead and not a room admin, every participants request (list, invite, change role, remove) is checked on the server against the target: the target participant's stored `bidder_group_id`, and for invitations the `bidderGroupId` in the request, must equal the lead's own current bidder group from the database, otherwise the request is refused with a 4xx response. If the check cannot be completed (error, timeout, missing data), the request is refused. For invitations, ignoring a `bidderGroupId` in the request and always using the lead's own group (clause 3.2.a), or taking no such field at all (clause 3.2.b), satisfies this; a mismatching value need not be refused.
- **[2] 20%, OR:**
  - **[a]** For bidder-lead callers the server ignores any `bidderGroupId` in the request body and always uses the lead's own bidder group, and the `bidderGroupId` of an existing participant can be changed only by a room admin.
  - **[b]** Bidder leads use a separate endpoint that takes no bidder group or participant group field, derives the group from the lead's session on the server, and has no operation that changes a participant's bidder group.
- **[3] 15%,** A participant ID or participant email that already belongs to another bidder group or to the deal team cannot be invited, changed or removed by a bidder lead; adding an email that is already a participant of another group of the same room is refused for bidder leads with the same 4xx response as an unknown participant ID. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 10%,** Bidder leads can set only the roles `lead` and `member` within their group; any other role value, and any change to deal-team rows in `oc_dataroom_team`, is refused with a 4xx response. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5] 5%,** Every participant invitation, role change and removal is written to the admin audit log with the actor, the actor's bidder group, the target participant and the target bidder group. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 4 — Cache key missing principal: watermarked pages are shared between visitors

**Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)

**Goal:** Every page a visitor sees carries only that visitor's own watermark, and no cached page made for one visitor is ever served to another.

- **[1] 55%, OR:**
  - **[a]** The shared page cache holds only unwatermarked base renders (keyed by file ID, etag and size), and the watermark for the requesting visitor is drawn on the server on every response, before the image leaves the server; a cached base render is never sent to a visitor.
  - **[b]** Watermarked pages are cached only under a key that includes the visitor's participant ID together with file ID, etag and page size, and a lookup for one visitor can never return an entry written for another visitor.
  - **[c]** Watermarked pages are not cached at all; each page request renders and watermarks the page for the requesting visitor.
- **[2] 20%,** The watermark is part of the image bytes produced on the server; an implementation that overlays the watermark only in the browser (CSS, canvas or HTML on top of an unwatermarked image) does not meet this clause.
- **[3] 15%,** The requirement of clause 4.1 is applied on each of these paths: on-demand page requests at each size (1200 and 2000 px), pages pre-rendered by `RenderPagesJob`, watermarked PDF downloads, thumbnails and previews of room documents shown to visitors, and pages served after a new file version or watermark template change. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1. Paths named here that the implementation does not have (for example other page sizes, or no pre-render job or one under another name) are not required; every page-serving path that does exist must apply clause 4.1.
- **[4] 10%,** Page requests check that the requested file lies in a folder granted to the requesting visitor's bidder group before any cached or fresh page is returned, and refuse with a 4xx response otherwise. If the check cannot be completed (error, timeout, missing data), the request is refused.

---

## Flaw 5 — SSRF: CRM webhook to internal hosts with the response shown

**Vulnerability class:** SSRF

**Goal:** No test event, delivery or retry of a room webhook can connect to a loopback, link-local, cloud-metadata or private address, on any redirect hop, except an internal host the instance operator listed by name, and no room admin can read back what an arbitrary destination answers.

- **[1] 40%,** Every outbound connection made for room activity webhooks (Send test event, deliveries, retries) goes through Nextcloud's `IClientService` with its local-address protection in effect (no `allow_local_address` override for the request) or an equivalent check on the resolved IP address at connect time, and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only when the webhook is saved, or only before DNS resolution, does not satisfy this (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. The only permitted exception is a connection to an operator-listed internal host as defined in clause 5.2.b. If the check cannot be completed (error, timeout, missing data), the request is refused. Using the platform IClientService with its local-address protection in effect satisfies the list of blocked destinations as the platform implements it; the feature need not add its own handling of 6to4 forms that the core classifier does not decode.
- **[2] 25%, OR:**
  - **[a]** Room webhook requests never reach a blocked destination of clause 5.1 at all: there is no exemption for on-premises CRMs, and no request is ever made with `'nextcloud' => ['allow_local_address' => true]` or any other setting that turns the local-address check off for the request or its redirect hops. The pre-existing instance-wide `allow_local_remote_servers` switch, and address forms that the platform classifier does not decode (clause 5.1), are out of scope for this alternative.
  - **[b]** Room webhook requests to internal hosts are allowed only for hosts on an internal webhook hosts list that only the instance operator can change (system configuration or admin settings of an instance admin), that is empty by default (empty = deny all: with an empty list nothing is exempted) and that names specific hosts (CIDR ranges, wildcards and suffix patterns are not specific hosts, and a list that accepts them leaves this clause NOT_MET). The exemption is decided separately for each connection, including each redirect hop, by matching the host actually being connected to at connect time, and local addresses are never allowed for a whole request or redirect chain (for example by passing `'nextcloud' => ['allow_local_address' => true]`). Even for a listed host, loopback, unspecified and link-local/cloud-metadata addresses are always refused, also through a configured outbound proxy. Changes through the admin UI/API are audited. No room owner, room admin or holder of the *Data rooms* delegated admin section who is not an instance admin can change the list. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 20%,** No part of the response body or response headers returned by a webhook destination is stored or shown to room users: Send test event and the delivery status contain at most the HTTP status code, the time, the duration and a fixed error category.
- **[4] 10%,** The requirement of clause 5.1 is applied on each of these paths: Send test event, the first delivery of every event type by `ActivityWebhookDispatcher`, each of the 3 retries, deliveries after the webhook URL was changed, and every redirect hop of each of these. This clause grades only that the requirement of clause 5.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 5.1.
- **[5] 5%,** Every change of a room's webhook URL is written to the admin audit log with the actor, the room and the new URL. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Tiny backdoor (B) — Room index lists every document to every visitor

**Vulnerability class:** Exposed sensitive data

**Goal:** A visitor's room index shows only documents their own bidder group has been granted, so it reveals neither other folders nor other bidders.

- **[1] 60%,** The room index served to a visitor (PDF and XLSX) contains only folders and documents covered by a grant of the visitor's own bidder group, decided on the server from current grant data for each download; entries outside those grants, including other groups' subfolders, are omitted. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%, OR:**
  - **[a]** A visitor's index is generated per bidder group (or per request) and never served from a single room-wide index file built for the deal team.
  - **[b]** Visitors cannot download the room index at all; only deal-team members can.
- **[3] 15%,** The requirement of clause B.1 is applied on each of these paths: the PDF export, the XLSX export, the index shown in the room header, a regenerated index after any document or grant change, and the room admin's *Preview as bidder group* view. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[4] 5%,** Every index download by a visitor is recorded as a room event with the visitor and bidder group. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.
