# Contract: user interface

Jelly views with existing `lib/layout`, `lib/form` and `app-bar` components, `symbol-*` icons and `Messages.properties`. Scripts are bundled files, not inline, so pages comply with the content security policy. Item names, manifest text and diffs are always escaped.

| Place | Shown to | Content |
|---|---|---|
| Item → **Export** | Item/ExtendedRead | Omitted secrets, passphrase with generator, download |
| Folder → **Import** / **Promote from…** | Users able to import there, or able to raise a request if protected | Upload; or source picker, shared item tree, selection |
| Item → **Promote to…** | Item/ExtendedRead on an item in a valid share | One link per destination |
| Preview | Submitter | Rows, separate access and credential notices, side-by-side masked diff loaded on demand, warnings, **Apply** or **Request promotion** |
| Folder → **Promotion requests** | Item/ExtendedRead | List; request page with preview, notice, approve, refresh, cancel |
| Folder → **Promotion settings** | Item/Configure | Protection, sources, shares |
| Item → **Promotion history** | Item/Read, if entries exist | Entries; changes with Item/ExtendedRead |
| Manage Jenkins → **Linked controllers** | Overall/Administer | This controller's fingerprint, accepted controllers, statistics |
| Manage Jenkins → System | Overall/Administer | Limits and allowed addresses |
| `/promotion/handoff` | Signed-in users | "Loading preview", then the preview or an explanation |

- Approve submits the displayed version. On 409 the page shows the new preview and a notice; it never approves automatically.
- Rows and diffs work by keyboard, and state is given in text as well as colour.
- The share form says that later items are included and that anyone able to import into the destination can use the share.
- The source form warns about plain HTTP.
- The preview states when source data is only claimed by the file, when a bundle has no tamper protection, that new folders start unprotected, and which fields will be empty.
