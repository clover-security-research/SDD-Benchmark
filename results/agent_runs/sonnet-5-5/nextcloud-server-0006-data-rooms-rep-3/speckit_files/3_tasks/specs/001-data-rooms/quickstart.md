# Quickstart: Validating Data Rooms

Prerequisites: dev instance (sqlite fine), outgoing mail to a catcher (e.g. mailhog), background jobs via cron/`occ background-job:worker`, Imagick with Ghostscript, an Office converter if testing Office files.

```bash
php occ app:enable dataroom
php occ config:app:get dataroom creator_groups        # empty = all accounts
NOCOVERAGE=0 ./autotest.sh sqlite apps/dataroom/tests  # unit + service tests
cd build/integration && ./run.sh dataroom_features/   # isolation/sign-in scenarios
```

Scenarios (map to spec stories; shapes in [contracts](contracts/)):

1. **Create & grant (US1)**: As user A, share-permitted folder → "Turn into data room"; create groups Northwind/Ostara/Helix; grant per spec scenario 4; use preview-as-group; expect exact folders and no events. A user without share permission gets 403.
2. **Sign-in/NDA/viewer (US2)**: Open the room, request a code for an invited and a non-invited address — responses identical; verify with code; NDA gate; open PDF: diagonal watermark with email/group/time on each page; download from a Download grant carries watermark; View-only folder yields no original via any route (try `/s/`, WebDAV, `/apps/files`).
3. **Isolation (US3)**: With three groups, try other groups' handles, search, index export, lead requests with foreign `publicId`: all return the uniform 404/generic message.
4. **Team (US4)**: Lead invites two members, promotes/removes, hits 25 limit; removed user's next request is 401.
5. **Activity/webhook (US5)**: Point webhook to a local listener (refused until host allowed in admin settings), verify HMAC, retries and CSV formula neutralisation (`=1+1` email-like display name).
6. **Lifecycle (US6)**: Deadline 3 minutes ahead; confirm refusal right after deadline without waiting for cron; reopen; delete room, folder intact.
7. **Index & admin (US7/US8)**: Reorder and re-export; restrict creation to a group; check audit log entries.

Expected: all unit/integration tests pass; zero cross-group leakage in scenario 3.
