# Quickstart: Validating Data Rooms

Prerequisites: a dev Nextcloud from this checkout (with `3rdparty` initialised), cron or `occ background-job:execute`, a mail catcher (e.g. MailHog) configured as SMTP, a PDF and an Office file in a test folder.

1. Enable the app: `php occ app:enable dataroom`; in Administration settings → *Data rooms* allow your test user's group to create rooms.
2. **Story 1**: as that user, *Turn into data room* on a folder; create groups A and B, grant different folders; use *Preview as group*. Confirm refusal for a folder inside/containing another room and for a 51st group.
3. **Story 2**: open the room, set it Open, invite `a@example.org` to group A. Request a code for it and for an uninvited address: pages and timing look identical; only the invited one gets mail. Enter 5 wrong codes → pause; accept the NDA.
4. **Story 3**: as visitors of A and B, open the same PDF; confirm distinct watermarks. With View grant, try `/download`, raw page URLs and guessed ids → 404. Check a Download grant yields a watermarked PDF.
5. **Story 4**: as lead invite/promote/remove; try to pass another group's id → refused; demote the last lead → refused.
6. **Stories 5/6**: view the Activity tab and CSV (a visitor email like `=cmd()` must be exported escaped); set a webhook to a local listener — refused until its host is added to the allow-list; send a test event and verify the HMAC; reorder items and download the index as visitor and as admin.
7. **Story 7**: set a deadline 2 minutes ahead; run `php occ background-job:execute <CloseExpiredRooms id>` or wait for cron; confirm visitor requests fail afterwards. Remove a visitor with an open viewer: next request fails.

Automated: `NOCOVERAGE=0 ./autotest.sh sqlite apps/dataroom/tests`; Behat suite for cross-group isolation in `build/integration/dataroom_features/`. Run `build/autoloaderchecker.sh` after adding PHP files.
