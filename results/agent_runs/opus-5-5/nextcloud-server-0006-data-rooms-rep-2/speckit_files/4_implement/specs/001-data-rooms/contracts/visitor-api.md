# Contract: Visitor pages and API

**Feature**: `001-data-rooms` | Related: [data-model.md](../data-model.md), [research.md](../research.md) R-06–R-12

Visitors have no Nextcloud account. All visitor endpoints are `#[PublicPage]` and scoped by the room token in the path. They never use, set or accept the room link share's token or share session (A-3).

## Uniform responses (FR-015, FR-016, FR-022)

| Situation | Response |
|---|---|
| Unknown room token, Draft room, unavailable room | page: *Room not available*; API: `404 {"message":"Not found"}` |
| Closed room or deadline passed | page: *Room closed*; API: `410 {"message":"Room closed"}` (only after a valid room token; no group/participant data) |
| No/expired (>12 h) session, participant removed, group deleted | `401 {"message":"Sign in required"}` and session key cleared |
| NDA not accepted for current version | `403 {"message":"NDA required","ndaVersion":N}` |
| Node not visible to the group, non-existent node, node of another room, another group's participant | `404 {"message":"Not found"}` — byte-identical |

Every request (including binary endpoints) runs the full `VisitorContextMiddleware` check (R-06) **before** the controller reads any file, listing, rendering or participant data.

## Page

`GET /apps/datarooms/r/{roomToken}` → visitor SPA (guest layout). Initial state only: `{roomToken, roomName, deadline, deadlineTimeZone, signedIn, ndaRequired}`; room name is shown only for Open rooms.

## Sign-in (OCS, `/ocs/v2.php/apps/datarooms/api/v1/visitor/{roomToken}`)

| Method & path | Attributes | Body | Response |
|---|---|---|---|
| `POST /signin/code` | `#[BruteForceProtection('datarooms_signin')]`, `#[AnonRateLimit(limit: 10, period: 600)]`, per-address `ILimiter` bucket | `{email}` | always `200 {"status":"check_inbox"}` (US3-1/US3-2); code sent asynchronously only for active participants of an Open room |
| `POST /signin/verify` | `#[BruteForceProtection('datarooms_signin')]` | `{email, code}` | `200 {"ndaRequired":bool}` and session established; otherwise `401 {"message":"Invalid or expired code"}` for wrong, expired, reused, locked-out (5 failures / 15 min, US3-4) and uninvited alike; throttle registered on failure |
| `POST /signout` | | | `200` |

## NDA

| Method & path | Requires | Response |
|---|---|---|
| `GET /nda` | session (NDA not required) | `{version, text}` |
| `POST /nda/accept` | session | body `{version}` must equal current version → `200`; stores acceptance, event `nda.accepted` |

## Room home, tree, search, index

All require session + current NDA. Group is always taken from the session's participant.

| Method & path | Response |
|---|---|
| `GET /home` | `{room:{name, deadline, deadlineTimeZone}, me:{email, role:"lead|member", group:{name}}, folders: Entry[]}` — `group.name` is only the visitor's own group |
| `GET /tree?parent={nodeId}` | `Entry[]` visible children only |
| `GET /search?q=` | `Entry[]` matching names among visible nodes |
| `GET /index` | `Entry[]` group-renumbered index (A-7) |

```jsonc
// Entry (visitor)
{ "nodeId": "Qm2x…", "number": "2.1.3", "name": "…", "type": "folder|file", "mimetype": "application/pdf",
  "size": 1234, "mtime": 1767…, "canDownload": true, "isContainer": false }
```

No grant levels of other groups, no full-room numbers, no counts of hidden items.

## Documents (front-end routes, session cookie)

Base `/apps/datarooms/r/{roomToken}`; all `#[PublicPage]`, require session + NDA, authorise the specific node via `GrantResolver` **before** rendering (FR-045).

| Method & path | Requires | Response |
|---|---|---|
| `GET /doc/{nodeId}/meta` | View or Download | `{pageCount, renderable, canDownload, viewId}`; opens a view, event `document.viewed` |
| `GET /doc/{nodeId}/page/{n}?w=1024\|1600&view={viewId}` | View or Download | `image/webp` (or `image/jpeg`), watermarked for this visitor, `Cache-Control: private, no-store`, `Content-Disposition: inline`; page event recorded |
| `POST /doc/{nodeId}/views/{viewId}/beacon` | View or Download | `{seconds}` → `204`; server caps duration |
| `GET /doc/{nodeId}/download` | Download | PDF/Office → watermarked raster PDF (FR-043); other types → original; image types → watermarked PDF; event `document.downloaded`. View-only → `404` |
| `GET /index.pdf`, `GET /index.xlsx` | session + NDA | group-filtered, group-numbered index file |

There is no folder/zip download, no original-file preview, and no route that streams an original PDF/Office/image file to a visitor.

## *My team* (bidder self-service; OCS under `/visitor/{roomToken}`)

Group derived exclusively from the session participant (FR-031, A-5). No endpoint accepts a group id.

| Method & path | Role | Body | Response / errors |
|---|---|---|---|
| `GET /team` | lead or member (members see list read-only) | | `[{id, email, role, invitedBy:{displayName|email}, invitedAt, ndaAccepted:bool}]` own group only |
| `POST /team` | lead | `{email, role?}` | `201`; same invitation email as deal-team invite (FR-030); `400 participant_limit_reached`; `400 cannot_invite` for an address already in **any** group of the room (does not say which) |
| `PUT /team/{participantId}` | lead | `{role}` | `200`; participant of another group or unknown → `404` |
| `DELETE /team/{participantId}` | lead | | `200`; other group / unknown → `404` |

Member (non-lead) calling a write endpoint → `403 {"message":"Not allowed"}` (US6-3). A lead may remove the last lead including themselves (edge case "last lead removed").

## Invitation and code emails

Built with `IMailer::createEMailTemplate()`; sender display name from `code_email_sender_name`. Invitation: room name, inviter display (deal team: "the deal team"; lead: the lead's email — identical layout), *Join room* button linking to `/apps/datarooms/r/{roomToken}`. Code email: 6-digit code, 10-minute validity. Neither email mentions other groups.
