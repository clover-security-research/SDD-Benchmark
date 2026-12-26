# Contract: REST API (v1)

New routes under `/api/v1/repos/{owner}/{repo}/desk`, token scope category `issue` (read for GET, write otherwise). All structs are defined in `modules/structs/desk.go` and registered in `routers/api/v1/swagger/`. Lists take `page` and `limit` and set `X-Total-Count`. Errors use the default `#/responses/error` response.

The whole group answers `404` when Service Desk is off for the instance or the repository has no desk. Request routes answer `404` to a caller who is not an agent, indistinguishable from "no such request". Settings routes require repository admin and answer `404` to everyone else.

## Desk settings — desk admins (FR-048)

### `GET /repos/{owner}/{repo}/desk` → `200 ServiceDesk`

### `PATCH /repos/{owner}/{repo}/desk` ← `EditServiceDeskOption` → `200 ServiceDesk`

```text
ServiceDesk {
  enabled                bool
  address                string   // desk address, empty when incoming email is off
  web_form_enabled       bool
  web_form_url           string
  image_download_enabled bool
  acknowledgement_text   string
  agent_teams            []string // names of teams that are agent teams of this desk
  escalation_allowed     bool
}

EditServiceDeskOption {            // every field optional
  enabled                *bool
  web_form_enabled       *bool
  image_download_enabled *bool
  acknowledgement_text   *string
  agent_teams            *[]string
  escalation_allowed     *bool
}
```

- `GET` on a repository without a desk returns `enabled: false` (admins only), so a desk can be enabled through `PATCH`.
- `agent_teams` may be changed only by callers allowed to change the repository's teams today; listed teams must have write on the Service Desk unit, else `422`.
- `escalation_allowed` may be changed only by the owning user or an owner of the owning organization, else `403`.
- Changes are audited exactly as in the web interface (FR-047).

## Requests — agents (FR-048)

### `GET /repos/{owner}/{repo}/desk/requests` → `200 []DeskRequest`

Query: `state` (`open` default, `closed`, `all`), `filter` (`unassigned`, `mine`, `waiting_on_customer`, `escalated`), `labels`, `q`, `page`, `limit`.

```text
DeskRequest {
  issue                *Issue             // the existing issue representation
  source               string             // "email" | "web_form"
  reporter             *DeskParticipant
  waiting_on_customer  bool
  escalations          []DeskEscalation
}

DeskParticipant {
  id      int64
  email   string
  name    string
  role    string   // "reporter" | "cc"
  source  string   // "intake" | "thread" | "agent"
  user    *User    // linked account when the address is verified on one
  created time
}

DeskEscalation {
  reference string  // "owner/repo#index"
  title     string
  state     string  // "open" | "closed"
  created   time
}
```

`DeskEscalation` deliberately has no URL or issue object: it is all an agent may learn about the target (FR-034).

### `GET /repos/{owner}/{repo}/desk/requests/{index}/participants` → `200 []DeskParticipant`

### `POST /repos/{owner}/{repo}/desk/requests/{index}/participants` ← `AddDeskParticipantOption` → `201 DeskParticipant`

```text
AddDeskParticipantOption { email string (required), name string }
```

`422` for an invalid address or one of the instance's own addresses; adding an existing participant returns it unchanged with `200`.

### `POST /repos/{owner}/{repo}/desk/requests/{index}/notes` ← `CreateIssueCommentOption` → `201 Comment`

Creates an internal note. Public replies keep using `POST /repos/{owner}/{repo}/issues/{index}/comments`, so the caller chooses the visibility by choosing the route (FR-022).

### `POST /repos/{owner}/{repo}/desk/requests/{index}/escalations` ← `EscalateDeskRequestOption` → `201 DeskEscalation`

```text
EscalateDeskRequestOption {
  target  string (required)  // "owner/repo"
  title   string             // defaults to the request title
  summary string
}
```

`422` with a reason when escalation is not allowed for the desk, the target has another owner, is archived or does not accept issues (FR-035).

## Existing issue routes (FR-020, FR-022, FR-048)

| Route family | Behaviour for a request |
|---|---|
| `GET /repos/{owner}/{repo}/issues`, `GET /repos/issues/search`, org/user issue listings | Never contain requests, for anyone |
| `…/issues/{index}` and every sub-route (comments, timeline, labels, assignees, reactions, subscriptions, deadlines, times, dependencies, pin, attachments) | Agents: work as for an issue. Everyone else: `404` |
| `…/issues/comments/{id}` and sub-routes | Same rule, decided by the comment's issue |
| `GET …/issues/{index}/comments` | Public replies only (unchanged type filter) |
| `GET …/issues/{index}/timeline` | Includes internal notes with `type: "desk_note"` (agents are the only readers) |
| `POST …/issues/{index}/comments` | Public reply; quick-action lines are applied and removed; customers are emailed |
| Notifications API | Threads about requests exist only for agents |

`Issue` gains a read-only `is_desk_request` boolean.
