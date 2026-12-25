# Contract: Visitor routes

Regular controllers with `#[FrontpageRoute]`, base `/index.php/apps/dataroom`. Common errors and stages: [authorization.md](./authorization.md).

- Every response: `Cache-Control: no-store, private`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`.
- Writes need the CSRF token or `OCS-APIRequest` header.
- `{token}` is the room token. `{doc}` and `{folder}` are the group-specific ids of R8, `{person}` is a participant's `public_id`.
- These routes are not a public API and are marked `#[OpenAPI(scope: OpenAPI::SCOPE_IGNORE)]`.

## Page

| Method | Path | Stage | Result |
|---|---|---|---|
| GET | `/r/{token}` | public | HTML application. Initial state contains only the stage and texts that do not identify the room |

Client-side paths use the URL fragment, so one server route serves the page.

## Sign-in

| Method | Path | Stage | Body → Result |
|---|---|---|---|
| POST | `/r/{token}/code` | public | `{email}` → `200 {"status":"code_requested"}` |
| POST | `/r/{token}/session` | public | `{email, code}` → `200 {"next":"choose_group"\|"nda"\|"home"}` and cookie |
| GET | `/r/{token}/session/groups` | signed_in | `200 {"groups":[{"id","name"}]}`, the person's own groups only |
| PUT | `/r/{token}/session/group` | signed_in | `{group}` → `200 {"next"}`; only before a group was chosen |
| DELETE | `/r/{token}/session` | signed_in | `204` |

`POST …/code` answers the same for invited and uninvited addresses and for exceeded email limits. Malformed address: `400 {"error":"invalid_email"}`.

`POST …/session` failures: `403 {"error":"wrong_code"}` for a wrong, expired, used, replaced or never sent code and for another browser. During a pause both endpoints answer `429 {"error":"paused","retryAfter":<seconds>}`, invited or not.

## NDA

| Method | Path | Stage | Result |
|---|---|---|---|
| GET | `/r/{token}/nda` | group_chosen | `{"version","kind","text"\|null,"pages"\|null}` |
| GET | `/r/{token}/nda/{version}/pages/{page}` | group_chosen | image |
| POST | `/r/{token}/nda/{version}/acceptance` | group_chosen | `200 {"next":"home"}`; `409 {"error":"nda_changed"}` if not the current version |

## Room content

| Method | Path | Stage | Result |
|---|---|---|---|
| GET | `/r/{token}/home` | content | `{"room":{"name","deadline","deadlineTz"},"group":{"name"},"me":{"email","role"},"tree":[Item]}` |
| GET | `/r/{token}/search?q=` | content | `{"items":[Item]}`, names only, at most 100, no total count |
| GET | `/r/{token}/index` | content | `{"items":[IndexRow]}` |
| GET | `/r/{token}/index/download?format=pdf\|xlsx` | content | file |
| GET | `/r/{token}/documents/{doc}` | content | `Document` |
| GET | `/r/{token}/documents/{doc}/pages/{page}?v=&w=` | content | `image/jpeg` with watermark |
| POST | `/r/{token}/documents/{doc}/reading` | content | `{v, pages:[{page, seconds}]}` → `204` |
| POST | `/r/{token}/documents/{doc}/download` | content | `200 {"ready":bool}`; no page counts, because pages prepared by others would show that someone else read the document |
| GET | `/r/{token}/documents/{doc}/download` | content | file, `Content-Disposition: attachment` |

```text
Item      { id, parentId|null, type: "folder"|"document", name, number,
            pathOnly: bool, access: "view"|"download"|null }
IndexRow  { number, path, size, uploadedAt }
Document  { id, name, number, size, mime, canDownload: bool,
            downloadsAsPdf: bool,
            display: "pages"|"card", reason: null|"unsupported"|"failed"|"unavailable",
            version, pages|null, widths: [900, 1600] }
```

- `pathOnly` marks an ungranted parent of a granted folder. It carries its name and number, nothing about other content.
- Folder sizes and item counts are never returned.
- Only documents appear as `IndexRow`.

**Page images**: `v` is required. If the file changed: `409 {"error":"document_changed"}`; the viewer reloads the document. Other widths: `400 {"error":"invalid_width"}`. Busy: `429 {"error":"busy"}` with `Retry-After`. Rendering or watermark failure: `500 {"error":"render_failed"}`.

**Downloads**: PDF and Office documents arrive as `<name>.pdf`. Other types arrive unchanged, with `X-Content-Type-Options: nosniff`. `GET` before `ready` gives `409 {"error":"not_ready"}`. If no watermarked PDF can be produced: `422 {"error":"render_failed"}`, never the original. The same answer is given for a PDF or Office document whose name has another extension, which is recognised by its content.

## My team (stage `lead`)

| Method | Path | Body → Result |
|---|---|---|
| GET | `/r/{token}/team` | `{"limit","used","people":[{id,email,role,state,invitedBy,lastSeen}]}` |
| POST | `/r/{token}/team` | `{email, role}` → `201 Person` |
| PATCH | `/r/{token}/team/{person}` | `{role}` → `200 Person` |
| DELETE | `/r/{token}/team/{person}` | `204` |

There is no group parameter. Unknown fields such as `group` are ignored. A person of another group gives the same `404` as an invented id.

Errors: `409 limit_reached` (with `limit`), `409 already_in_group` (own group only), `409 last_lead`, `429 invite_limit`, `400 invalid_email`, `403 not_allowed` (instance sharing rules, without their explanation). Inviting an address of another group gives a normal `201`.

## Outside these routes

The room token and visitor cookie have no meaning for `/s/{token}`, `public.php`, `remote.php`, `/ocs`, previews or the unified search. No code is needed there, but the integration tests cover them (FR-015).
