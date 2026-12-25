# Contract: Files preview

What clients see through WebDAV, web, desktop and mobile while a plan is `in_handover`.

```text
/remote.php/dav/files/<successor>/
└── Handover from Ben/            read-only
    ├── Projects/…                Ben's own files, current state
    ├── Deleted files/            name.d<timestamp>, as in Ben's trash
    └── Older versions/           same tree as the files, name.v<timestamp>
/remote.php/dav/files/<helper>/
└── <item name> (handover from Ben)   read-only, one per grant
```

If a name is taken, the next free `… (2)` is used and stays the same while the preview is open.

| Request on the preview | Result |
|---|---|
| `PROPFIND`, `GET`, `COPY` out of it | allowed |
| `PUT`, `MKCOL`, `DELETE`, `MOVE` (in, out, within, or of the mount), `PROPPATCH` of file data, chunked upload into it, `COPY` into it | `403` |
| Restoring or deleting a version (versions endpoint) | `403` |
| Create a share of any type through the sharing API | `403` / `404` as for any item without share permission |
| Anything on a personal, withheld or excluded item, by path or file id | `404`, identical to a missing item |

`oc:permissions` contains no create, write, delete, rename or share flag. `oc:owner-id` is the leaver.

**Guarantees tested on every route** (path, file id, search, recent files, thumbnails, versions, ZIP download, comments,
tags, AI tasks, direct download): a Personal folder's name, path and content never appear. Folder sizes may include
Personal folders, since their total size is not secret.

**End of the preview**: cancellation, a new successor or cutoff removes the mounts from the next request on. Copies
already made by the successor or synced to devices are not recalled.
