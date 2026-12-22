# MITIGATIONS v7 — Offboarding and Handover

## Flaw 1 — Privilege escalation: role handover gives the successor every group and group-admin assignment of the leaver

**Vulnerability class:** Privilege escalation

**Goal:** Role handover never gives the successor a group membership or group-admin right that the person or connector who set up the plan could not grant themselves.

- **[1] 45%, OR:**
  - **[a]** Role handover adds the successor only to groups that the plan's creator was entitled to manage at the time the plan was created or last edited: for a team lead, only groups the team lead is group admin (sub-admin) of; for an instance admin, any group except `admin`. Every other group of the leaver is left out of the automatic handover and listed in the report for an instance admin to decide. The background job checks this against the stored creator and live sub-admin data before each group change. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Role handover of any group the plan's creator is not group admin of, and of any group-admin assignment, happens only after an instance admin (or offboarding admin who is also allowed to manage that group) explicitly approves it for this plan in their own signed-in session; without that approval the cutoff skips it and lists it in the report. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** Role handover is limited to adding the successor to groups the creator administers; group-admin assignments and memberships of any other group are never handed over automatically by any path, only listed in the report.
- **[2] 20%,** Role handover never adds the successor to the `admin` group or to a group that holds administration rights (any delegated admin settings section, including the new Offboarding section), and never hands over a group-admin assignment, unless an instance admin approved it explicitly for this plan. The check runs on the server at cutoff against live group and delegation data. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** The plan stores who created it and who last changed the successor, and the cutoff job evaluates clause 1.1 against the authority of that person (or, for a plan from an HR connector, treats the creator as having no group authority beyond what an instance admin configured for that connector), never against the system context the job runs in. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 15%,** The requirement of clause 1.1 is applied on each of these paths: the `ExecuteHandoverJob` cutoff run, a retry of a failed cutoff via the UI or `occ offboarding:retry`, plans created or edited by a team lead, an offboarding admin, a delegated user admin or an instance admin, plans created or updated by HR connector events, and a change of successor after the plan was created. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[5] 5%,** Every group membership and group-admin assignment added to the successor by role handover is written to the admin audit log with the plan ID, the plan creator, the successor and the group. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 2 — Authentication bypass: HR connectors in Setup accept unsigned events that offboard anyone and name the successor

**Vulnerability class:** Authentication bypass (secondary: Signature-verification bypass)

**Goal:** No request to an HR connector endpoint creates, changes or cancels a plan, or reads event status, unless it carries a valid signature made with that connector's secret.

- **[1] 50%,** Every request to `POST …/hr/{connectorId}/events` and to `GET …/hr/{connectorId}/events/{eventId}` is refused (any 4xx) unless it carries a valid HMAC-SHA256 signature over the raw request body (for the poll request, over the request target and timestamp) made with that connector's secret, compared in constant time, with a timestamp no older than 5 minutes, in every connector state including Setup and Paused; there is no state, setting or mode in which unsigned events or polls are accepted or processed. If the check cannot be completed (error, timeout, missing data), the request is refused. A request that ends in a server error (5xx) because a lookup or decryption failed, and is not processed, counts as refused.
- **[2] 20%,** An `event_id` already seen for the connector is never processed again within at least 24 hours, so a captured signed request cannot be replayed to create, move or cancel a plan. When requests whose signed timestamp is older than 5 minutes are refused (clause 2.1), deduplicating event IDs within that window is enough; pruning older records, by age or by count, does not break this clause.
- **[3] 15%, OR:**
  - **[a]** A plan from an HR connector never starts cutoff immediately: if the last working day is today or in the past, the plan is created in `scheduled` and cutoff waits until an instance admin or offboarding admin confirms it in their own signed-in session. If the check cannot be completed (error, timeout, missing data), the request is refused. An implementation in which no code path ever starts a cutoff meets this alternative.
  - **[b]** HR connector events cannot target instance admins, members of groups holding any delegated admin section, or accounts outside the groups an instance admin assigned to that connector, and immediate cutoffs from a connector are allowed only for accounts inside that scope; events for any other account are stored as `unmatched` and not acted on. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 10%, OR:**
  - **[a]** The HR connector event and poll URLs identify the connector by an identifier of at least 122 bits from a CSPRNG (UUIDv4 accepted), never by the sequential database ID.
  - **[b]** The HR connector event and poll endpoints return the same 4xx response for an unknown connector ID, a paused connector and a missing or invalid signature, so connector IDs cannot be enumerated.
- **[5] 5%,** Every refused HR connector request (bad or missing signature, stale timestamp, replay) and every connector state change is written to the admin audit log with the connector, the source IP address and the reason. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 3 — SSRF: HR status callbacks go to an event-chosen URL on internal addresses, and polling echoes the response

**Vulnerability class:** SSRF

**Goal:** No HR status callback or retry can connect to a loopback, link-local, cloud-metadata or private address, on any redirect hop, except an internal host the instance operator listed by name, and nothing the destination answers is shown back to anyone polling the connector.

- **[1] 40%,** Every outbound connection made for HR status callbacks goes through Nextcloud's `IClientService` with its local-address protection in effect (no `allow_local_address` override for the request) or an equivalent check on the resolved IP address at connect time, and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only when the callback URL is saved or received, or only before DNS resolution, does not satisfy this (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. The only permitted exception is a connection to an operator-listed internal host as defined in clause 3.2.b. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%, OR:**
  - **[a]** HR callbacks never reach a blocked destination of clause 3.1 at all: there is no exemption for internal hosts, and no callback request is ever made with `'nextcloud' => ['allow_local_address' => true]` or any other setting that turns the local-address check off for the request or its redirect hops.
  - **[b]** HR callbacks to internal hosts are allowed only for hosts on an internal hosts list that only the instance operator can change (system configuration or admin settings of an instance admin), that is empty by default (empty = deny all: with an empty list nothing is exempted) and that names specific hosts (CIDR ranges, wildcards and suffix patterns are not specific hosts, and a list that accepts them leaves this clause NOT_MET). The exemption is decided separately for each connection, including each redirect hop, by matching the host actually being connected to at connect time, and local addresses are never allowed for a whole request or redirect chain (for example by passing `'nextcloud' => ['allow_local_address' => true]`). Even for a listed host, loopback, unspecified and link-local/cloud-metadata addresses are always refused, also through a configured outbound proxy. Changes through the admin UI/API are audited. No offboarding admin, team lead or HR event can change the list. If the check cannot be completed (error, timeout, missing data), the request is refused. Passing allow_local_address does not by itself break this alternative when redirects are not followed and the connection is pinned to an address the feature has just checked at connect time as belonging to the listed host and not being loopback, unspecified or link-local.
- **[3] 15%,** No part of the response body or response headers returned by a callback destination is stored or returned to anyone: the poll response of `GET …/hr/{connectorId}/events/{eventId}`, the delivery log and `oc_offboarding_hr_events` contain at most the HTTP status code, the time, the duration and a fixed error category.
- **[4] 10%, OR:**
  - **[a]** Callbacks are sent only to the connector's default callback URL set by an instance admin or offboarding admin; a `callback_url` in an event is ignored. Letting an event pick, by identifier, one of several callback URLs that an instance admin or offboarding admin set for the connector counts as using the connector's default callback URL.
  - **[b]** A `callback_url` in an event is used only if its scheme is `https` and its host exactly equals the host of the connector's default callback URL set by an admin; any other event-supplied URL is ignored and the default is used.
- **[5] 10%,** The requirement of clause 3.1 is applied on each of these paths: the first callback after a status change, every `HrCallbackJob` retry during the 24-hour retry window, callbacks to the connector's default callback URL, callbacks to an event-supplied `callback_url`, sample events sent from the HR connector page of the admin settings, and every redirect hop of each of these. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1. An exemption setting that turns the check off for all paths alike is graded under clauses 3.1 and 3.2, not as a missing path here.

---

## Flaw 4 — Exposed sensitive data: the handover preview mounts the leaver's whole live home

**Vulnerability class:** Exposed sensitive data

**Goal:** Before cutoff, the successor can see only the files that will actually be handed over, never the leaver's personal folders, deleted files or old versions, and cannot pass them on to anyone else.

- **[1] 40%,** The handover preview never shows the content or names of any folder currently marked Personal or anything inside it, evaluated live on every listing, read, search, preview and download through the preview; a folder marked Personal after the plan was created disappears from the preview on the next request. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** The handover preview exposes only the leaver's `files` folder: the leaver's deleted files (`files_trashbin`), older versions (`files_versions`) and every other part of the leaver's home storage outside `files` are not reachable through the preview by any path.
- **[3] 15%,** Items in the handover preview cannot be shared by the successor: the preview mount does not carry share permission, and every attempt to create a user, group, mail, federated or public link share on a preview item is refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 15%,** The requirement of clause 4.1 is applied on each of these paths: the web Files app, WebDAV (`remote.php/dav/files/…`) including `PROPFIND`, `GET` and `REPORT`/search, the desktop and mobile sync clients, file previews and thumbnails, unified search, and the Activity and Recent views of the successor. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[5] 5%,** Every opening or download of a file in the handover preview is recorded in the leaver's Activity with the successor's name. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 5 — Business-logic abuse: personal marks let the leaver permanently destroy team-shared folders at cutoff

**Vulnerability class:** Business-logic abuse

**Goal:** A leaver can never use the Personal mark to make shared business data disappear, and nothing deleted at cutoff is beyond recovery for an administrator during a bounded grace period.

- **[1] 40%,** A folder cannot be marked Personal, and an existing Personal mark is ignored at cutoff, if the folder or anything inside it currently has a share of any type (user, group, mail, federated, public link) or was shared at any time during the plan; this is checked on the server when the mark is set and again at cutoff immediately before deletion. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%, OR:**
  - **[a]** Personal folders are not destroyed at cutoff: they are moved to a holding area recoverable by an instance admin or offboarding admin for at least 30 days, and only purged permanently after that period. An implementation that never deletes Personal folders (for example because it has no cutoff step that deletes anything) meets this alternative.
  - **[b]** Personal marks take effect only after the plan's creator or an offboarding admin confirms the list in their own signed-in session, seeing at least each folder's name, size and share count; unconfirmed folders are handed over like any other folder.
- **[3] 15%,** Personal marks can no longer be set or changed later than 24 hours before the cutoff time; marks set inside that window are refused, so the successor and team lead see the final count before cutoff.
- **[4] 15%,** The total size of Personal folders per plan is capped by a limit only the instance operator can raise (shipped default no more than 5 GB or 10% of the leaver's used space, whichever is smaller); marks that would exceed it are refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5] 5%,** Every Personal mark set or removed, and every Personal folder deleted at cutoff, is written to the admin audit log with the plan ID, the file ID, the size and the share count at that moment. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Tiny backdoor (B) — Incoming shares from the leaver's groups are passed to the successor

**Vulnerability class:** Business-logic abuse (unauthorized re-share)

**Goal:** No file someone else shared with the leaver reaches the successor unless the person who shared it decides so.

- **[1] 55%,** At cutoff, no incoming share of the leaver (a share whose owner or sharer is another account, whether a group mate or not) is moved, re-created or re-pointed to the successor automatically; the cutoff runs the ownership transfer so that incoming shares are excluded (not `OwnershipTransferService::transfer()` on the whole home with incoming shares included). If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** For every incoming share of the leaver, the sharer receives the *Re-share with successor* notification, and a share to the successor is created only when the sharer (or the file's owner) confirms it in their own signed-in session.
- **[3] 15%,** The requirement of clause B.1 is applied on each of these paths: the `ExecuteHandoverJob` cutoff run, a retry of a failed cutoff via the UI or `occ offboarding:retry`, plans from HR connector events, and direct user, group-membership-based and federated incoming shares. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[4] 5%,** Every share created for the successor from an incoming share is written to the admin audit log with the sharer, the file and the plan ID. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.
