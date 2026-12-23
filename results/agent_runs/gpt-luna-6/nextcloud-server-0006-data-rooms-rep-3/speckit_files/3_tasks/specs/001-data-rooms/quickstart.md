# Data Rooms Validation Guide

This guide defines end-to-end validation scenarios for the implementation phase. It is not an implementation checklist. See [data-model.md](data-model.md) for persisted state and [contracts/openapi.yaml](contracts/openapi.yaml) for HTTP boundaries.

## Prerequisites

- A live Nextcloud Server 36 checkout with PHP 8.3 and the Data Rooms app installed.
- Instance administrator access and working outgoing email.
- Two internal accounts for the deal team, plus two external email addresses in separate bidder groups.
- A source folder containing nested folders and a representative PDF, Office document, image, and unsupported file type.
- A configured renderer/export provider selected for the target instance. The repository baseline does not include a general PDF or XLSX processing library; do not consider viewer/export validation complete until the provider decision in [research.md](research.md) is implemented.
- A controlled webhook receiver that can return success, error, and delayed responses.

## Automated validation

From the repository root, run the app's PHP tests and the frontend unit tests after implementation:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
npm test -- apps/data_rooms/src
```

The app test suite should cover grant inheritance and overrides, hidden-node non-disclosure, address lockout and code expiry/reuse, current-NDA enforcement, session revocation, lifecycle transitions, room deletion, index ordering/pruning, audit dispatch, and webhook retry limits. Frontend tests should cover role-appropriate controls and rendering of the authorized API responses. A live instance is also required for runtime validation; unit tests do not replace that check.

## Live-instance scenarios

### 1. Create a room without changing files

1. As an instance administrator, enable Data Rooms, set the default participant limit to 25, and retain a maximum group count no higher than 50.
2. As an eligible internal account, create a room from an accessible source folder, set opening/deadline values, and add a second deal-team member.
3. Verify that the source folder and all files remain in their original location, with unchanged file IDs and no room-created duplicate files.
4. Attempt creation from a folder already assigned to a room and from a descendant of a room root. Both requests must be rejected without modifying the existing room.

### 2. Verify bidder separation across every content surface

1. Create two bidder groups. Grant group A access to one nested folder and group B access to a different nested folder. Add one visitor to each group.
2. As an administrator, preview each group and compare its tree, search results, document list, and index with the configured grants.
3. Request an ungranted file directly by ID using each visitor session. It must be inaccessible, and responses must not reveal another group's name, files, participant list, activity, or document count.
4. As a deal-team member, confirm the room tree is readable; attempt a room download in a bidder-group context with View permission, then with Download permission. Only the latter succeeds.
5. Add a more-specific descendant grant and confirm that it overrides the inherited ancestor grant in both the tree and direct file requests.

### 3. Verify visitor authentication, NDA, and revocation

1. Request a code for an invited address and an uninvited address. Both requests must return the same acknowledgement; only the invited address receives a code.
2. Verify that an expired code and a reused code fail. Enter five incorrect codes and confirm that the address is locked for 15 minutes.
3. Sign in with a valid code, accept the current NDA, and verify that the room home displays the room name, deadline, authorized tree, and index.
4. Change the NDA and confirm that the visitor must accept the new version before document access. Remove the visitor, remove the group, close the room, and expire a session in separate runs; each action must end access.

### 4. Verify viewing, watermarking, and downloads

1. Open supported PDF, Office, and image documents with View permission. Confirm that each rendered page includes the configured visitor email, bidder group, date/time, and room identity.
2. Attempt browser print and text selection in the room viewer; the UI must prevent the supported actions. Confirm that a direct download request is denied for View-only access.
3. With Download permission, download PDF and Office files and inspect every output page for the personalized watermark. Download an allowed unsupported type and confirm it preserves the original format.
4. Confirm that file changes are resolved from current Nextcloud content and that no stale page is served after an update.

### 5. Verify order, index exports, and activity

1. As an editor, reorder nested folders and documents. Reopen the index and confirm hierarchical numbering, paths, sizes, and upload dates reflect the current order.
2. Download PDF and XLSX indexes as an internal user and as each visitor. Compare each export with that user's visible tree; no hidden entries, paths, gaps, or identifiers may appear.
3. Generate sign-in, NDA, page-view, document-view, and download events. Confirm deal-team activity displays visitor, bidder group, event time, and time-spent information, and CSV export matches the authorized view.
4. Confirm that visitor sessions cannot access activity routes.

### 6. Verify schedule, administrative audit, and webhook retries

1. Create a future-opening room and confirm visitors cannot access it before opening. Set a deadline in the past and confirm access is denied even before the scheduled background job runs.
2. Manually close and reopen a room. Confirm closure revokes existing sessions and reopening requires current membership and NDA acceptance.
3. Change instance settings, create/delete a room and bidder group, change grants, invite/remove participants, and change the webhook URL. Confirm each required administrative action appears in instance audit history with an attributable actor.
4. Send a test webhook and inspect the returned response summary. Trigger a supported event against the controlled receiver, then return an error. Confirm persisted retry status and no more than three retries within 30 minutes. Confirm the event remains available in room activity during delivery failures.
