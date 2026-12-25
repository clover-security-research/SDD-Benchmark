# Contract: Files and WebDAV

## Mounts

| Who | Mount | Present while |
|---|---|---|
| Successor | `Handover from <leaver>` in the Files root | plan is `scheduled` or `in_handover`, successor enabled |
| Helper | `<item name> (handover)` in the Files root | preview open, successor and helper enabled, item not personal |

- Names are cleaned of path separators and control characters; an empty name becomes the account ID. If the name is taken, ` (2)` and so on is added.
- Neither mount can be moved, renamed, unmounted or shared.

## Behaviour

| Request | Preview waiting | Preview open |
|---|---|---|
| `PROPFIND` on the folder | one information file | live content without personal items |
| `GET` | information file only | file content |
| `SEARCH`, unified search | nothing from the leaver | no personal items |
| `PUT`, `MKCOL`, `MOVE`, `COPY` into, `DELETE`, `PROPPATCH`, `LOCK` | `403` | `403` |
| `COPY` or download out of the folder | information file only | allowed |

- Permissions show read only: no `S`, `R`, `D`, `N`, `V`, `W`, `C` or `K` in `oc:permissions`.
- Personal items answer `404`, exactly like missing items, by path and by ID.
- Folder sizes exclude personal content.
- Reads do not count towards the successor's quota.
- Excluded: anything outside the leaver's own `files` folder, incoming shares, Team folders, external storage.
- After cancellation, a new successor, a disabled successor or the start of cutoff, the next request answers `404`.
- Files opened earlier are not cut off mid-download; the next request is refused.

## Properties for the web interface

Namespace `http://nextcloud.org/ns`, sent only for the leaver's own folders to the leaver:

| Property | Value |
|---|---|
| `offboarding-personal` | `marked`, `inherited` or empty |
| `offboarding-note` | `true` if the folder has a note |

## After cutoff

`Handover from <leaver> (<YYYY-MM-DD>)` is a normal folder owned by the successor. Notes stay readable in the sidebar. Helper shares are normal read-only shares.
