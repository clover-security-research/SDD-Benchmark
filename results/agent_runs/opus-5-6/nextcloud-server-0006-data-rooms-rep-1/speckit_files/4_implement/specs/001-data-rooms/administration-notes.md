# Draft: Administration Notes for Data Rooms

Draft for the administration manual in `nextcloud/documentation`. Check it before submitting it there.

## Enabling the app

Data Rooms is shipped with the server but not enabled:

```bash
occ app:enable data_rooms
```

Rooms are reached through their own links. Visitors are refused while sharing or sharing by link is turned off for the instance.

## What the server needs

| Need | For |
|---|---|
| Outgoing email | Invitations and sign-in codes. Without it, nobody can sign in |
| PHP `imagick` with PDF support, and Ghostscript | PDF and Office documents. Some distributions forbid reading PDF in the ImageMagick `policy.xml` |
| PHP `gd` with FreeType | Watermarks |
| LibreOffice, or a document conversion app | Office documents. A LibreOffice outside the search path is set with `preview_libreoffice_path` |
| A distributed cache, such as Redis | Optional; speeds up rooms with many folders |

The setup checks in the administration overview report what is missing for showing documents.

## Background jobs

Background jobs send invitations, prepare documents, deliver webhook events and open rooms on their opening date. Use system cron, and preferably a permanently running worker, so that visitors do not wait for the next cron run:

```bash
occ background-job:worker
```

The deadline of a room does not depend on background jobs. It is checked on every request.

## Folders that can become rooms

- **Team folders** are read with the rights of a room admin. At least one admin of the room must therefore keep access with permission to share.
- **External storage and end-to-end encrypted folders** cannot become rooms. Folders on external storage inside a room are not shown.
- **Server-side encryption with keys per user** rules out rooms, since visitors have no password to unlock the files.
- If the account that owns the folder is disabled, the room becomes unavailable, following the setting `files_sharing/hide_disabled_user_shares` as for ordinary links.

A team folder has no owning account. An instance administrator can end its room, and allow it again:

```bash
occ data_rooms:list
occ data_rooms:end <uid>
occ data_rooms:end <uid> --release
```

## What carries a watermark

| File | View | Download |
|---|---|---|
| PDF and Office documents | Marked pages | PDF of marked page images, without searchable text |
| Images | Marked page | **Original without a watermark** |
| All other files | Name, type and size only | **Original without a watermark** |

Grant *Download* on folders with images or other files only if the originals may leave the room.

## Stored data

Rendered pages are kept in the app data directory without a watermark, and removed with the room or after 30 days without use. They are encrypted if server-side encryption is on. Allow disk space for them.

## Webhooks

Room admins can send events to an address of their choice. Internal addresses are refused, whatever `allow_local_remote_servers` says. An instance administrator can approve single hosts, as `host` or `host:port`, in the administration settings. Delegated administrators cannot.

## Audit log

With `admin_audit` enabled, changes to rooms, groups, access, participants, NDAs, webhooks and settings are logged with the acting person. Codes, secrets and session tokens are never logged.
