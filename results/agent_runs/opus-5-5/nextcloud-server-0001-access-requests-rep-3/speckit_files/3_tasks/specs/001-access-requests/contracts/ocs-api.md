# Contract: OCS API (authenticated)

Base: `/ocs/v2.php/apps/files_sharing/api/v1/access-requests` — controller `OCA\Files_Sharing\Controller\AccessRequestApiController` (`OCSController`, `#[ApiRoute]` attributes, `#[NoAdminRequired]`). All responses use the OCS envelope; types are added to `apps/files_sharing/lib/ResponseDefinitions.php` and `apps/files_sharing/openapi.json` is regenerated (`composer run openapi`, checked by `build/openapi-checker.sh`).

Where existence must not leak, endpoints answer for items or requests the caller may not see exactly as for unknown IDs (`404`, or the `none` card). The only intentional disclosures to logged-in users are those the spec allows: `gone`, `out_of_scope` and the owner name (R-05, R-06). When the feature is disabled every endpoint returns `404` "Access requests are disabled".

## Types

```text
FilesSharingAccessLevel = "view" | "edit" | "edit_share"
FilesSharingAccessRequestStatus = "pending" | "processing" | "approved" | "declined" | "withdrawn" | "expired" | "replaced"

FilesSharingAccessRequestCard {            // what a requester sees
  state: "none" | "pending" | "gone" | "out_of_scope" | "has_access"
  itemType: "file" | "folder" | null      // null for unknown IDs
  ownerDisplayName: string | null         // R-06 enumeration rules
  ownerUid: string | null                 // only when ownerDisplayName is set (avatar)
  currentLevel: FilesSharingAccessLevel | null   // only when state = has_access
  request: { id: int, level: FilesSharingAccessLevel, createdAt: int } | null
  allowedLevels: FilesSharingAccessLevel[]
}

FilesSharingAccessRequest {                // what a decider sees
  id: int
  fileId: int
  requesterType: "local" | "email" | "federated"
  requesterId: string                      // uid / email / cloud id
  requesterDisplayName: string             // plain text
  hasAvatar: bool
  requestedLevel: FilesSharingAccessLevel
  message: string                          // plain text
  isUpgrade: bool
  status: FilesSharingAccessRequestStatus
  createdAt: int
  expiresAt: int
  decidedBy: { uid: string, displayName: string } | null
  decidedLevel: FilesSharingAccessLevel | null
  autoRule: { id: int, creatorDisplayName: string } | null
  maxApprovableLevel: FilesSharingAccessLevel   // caller's ceiling (FR-016)
}

FilesSharingAccessRule {
  id: int, folderId: int, kind: "group" | "domain", value: string,
  displayValue: string, creator: { uid: string, displayName: string }, createdAt: int
}
```

## Requester endpoints

| Method & path | Purpose | Body / query | Responses |
|---|---|---|---|
| `GET /card/{fileId}` | Card state for the current user (FR-001–FR-004, US1-AS2) | — | `200 FilesSharingAccessRequestCard` (identical shape for unknown IDs: `state=none`, `itemType=null`) |
| `POST /` | Create (or replace) a request; `#[UserRateLimit(20, 3600)]` | `fileId:int, level:FilesSharingAccessLevel, message?:string(≤1000), upgradeShareId?:int` | `201 {id}`; `400` invalid level/message; `409` already has requested level / decision in progress; `403` `out_of_scope` ("Ask the folder administrator"); `429` rate limit |
| `DELETE /{id}` | Withdraw own pending request (FR-025) | — | `200`; `404` not own/unknown; `409` not pending |

`POST /` for an unknown `fileId` returns `201` and stores an `item_state=unknown` row (R-05).

## Decider endpoints

The caller must pass the decision-time decider check (FR-013) for the request's `fileId`; otherwise `404` (indistinguishable from unknown request).

| Method & path | Purpose | Body | Responses |
|---|---|---|---|
| `GET /file/{fileId}` | Pending requests for an item (sidebar) | — | `200 FilesSharingAccessRequest[]` |
| `POST /{id}/approve` | Approve (notification action / sidebar) | `level?: FilesSharingAccessLevel` (default requested), `source?: "notification"\|"sidebar"` | `200 {request: FilesSharingAccessRequest, shareId: int\|null}`; `400` level above requested; `403` level above ceiling (FR-016); `409` `{answeredBy: string}` "Already answered by {name}" (FR-017); `422` `{message}` sharing policy refused (FR-019, request stays pending); `410` item gone (request now expired) |
| `POST /{id}/approve-view` | Notification action "Approve as View only" | — | as above |
| `POST /{id}/decline` | Decline | `note?: string(≤1000)` | `200`; `409` already answered |

Notification actions call `approve`, `approve-view`, `decline` with `source=notification`.

## Rule endpoints (folders only; feature `auto_approve` must be on — else `403`)

| Method & path | Purpose | Body | Responses |
|---|---|---|---|
| `GET /rules/{folderId}` | List rules on a folder (decider only) | — | `200 FilesSharingAccessRule[]` |
| `POST /rules/{folderId}` | Add rule | `kind: "group"\|"domain", value: string` | `201 FilesSharingAccessRule`; `400` invalid domain/not a folder; `403` not member of group (US6-AS2) / not decider; `409` duplicate |
| `DELETE /rules/{folderId}/{ruleId}` | Remove any rule (any decider, FR-028) | — | `200`; `404` |

## Capabilities

`files_sharing` capabilities gain `access_requests: { enabled: bool, levels: ["view","edit","edit_share"] }` so clients (desktop/mobile) can detect support.
