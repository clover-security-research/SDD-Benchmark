# Contract: "Attachments" Booking-Form Field and UI Surfaces

## Field definition (stored in `EventType.bookingFields`)

```json
{
  "name": "resume",
  "type": "attachments",
  "label": "Upload your resume",
  "required": true,
  "maxFiles": 3,
  "allowLinks": true,
  "editable": "user",
  "sources": [{ "label": "User", "id": "user", "type": "user" }]
}
```

- `maxFiles`: an integer from 1 to 5, default 3. `allowLinks`: default `true`.
- The form-builder dialog (`FormBuilder.tsx`) shows a number input for `maxFiles` and a toggle for `allowLinks` when `type === "attachments"`.
- The field type is listed only when the `booking-attachments` flag is on. When the flag is off, existing fields of this type are filtered out of the Booker's fields, and submissions that include the field are refused.

## Booker behaviour (`apps/web/modules/form-builder/components/` new `AttachmentsInput`)

- **File picker**: the `accept` attribute is `.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.png,.jpg,.jpeg,.gif,.webp,.heic,.svg,.zip`. Each selection is checked on the client for extension, size > 0 and ≤ the limit, and the remaining count. Rejections show the rule in the message (FR-002).
- **Upload on select**: each valid file is uploaded right away with `POST /api/booking-attachments/stage`. The UI shows per-file progress and a cancel button. The form value holds `{ kind: "staged", token, name, size }` once the upload succeeds.
- **Submit gating**: the submit button is disabled while an upload is in flight or has failed. A failed upload shows Retry and Remove (edge case "storage backend unavailable").
- **Links**: "Add from a link" (shown only if `allowLinks`) adds `{ kind: "link", url }` after client-side URL validation.
- **Count limit**: the Add control is disabled at `maxFiles`, with the message `attachments_limit_reached` ("You can attach up to {{count}} files").

## Host surfaces

- **Bookings list** (`apps/web/components/booking/BookingListItem.tsx`): a paperclip icon with `attachmentCount` when the count is > 0.
- **Booking details sheet** (`BookingDetailsSheet.tsx`): a "Files" section showing number, name, size, uploader name and email, and status, with Open (new tab; only when `inline`), Download (`?download=1`) and Remove (with confirmation) actions. On seated bookings the files are grouped by uploader.

## Attendee surface: the booking page (`bookings-single-view.tsx`)

- A **Files card**, rendered when the booking has any visible file or the event type has an attachments field. It shows the same columns plus Add, Replace, Remove and "Reuse a file from an earlier booking" (where the viewer pastes an earlier Open link), following the `canAdd`, `canReplace` and `canRemove` flags from the API. FAILED link entries show "Couldn't fetch · {{status}} · {{reason}}" and a "Try another link" input.
- The card never shows Add, Replace or Remove when the API says not to. The server enforces the same rules.

## Event type: the "Resources" tab

- A new tab `resources` is added to the tab whitelists in `EventTypeWebWrapper.tsx` and `EventType.tsx`. It is shown when the flag is on, or when resources already exist (read-only in that case).
- It contains a list of resources with an upload button (limit 5), Replace and Remove for owners, and a read-only list for other hosts.

## Admin: the "Storage" section in the admin user editor

- Added to `users-edit-view.tsx`. It shows the total size (human-readable) and the file count, and a table of number, name, size and booking date with a Delete action. There are **no** Open or Download controls.

## i18n keys (in `packages/i18n/locales/en/common.json`)

`attachments`, `attachments_field_label`, `attachments_max_files`, `attachments_allow_links`,
`attachments_add_from_link`, `attachments_limit_reached`, `attachments_unsupported_type`,
`attachments_file_too_large`, `attachments_empty_file`, `attachments_upload_failed_retry`,
`attachments_still_importing`, `attachments_couldnt_fetch`,
`attachment_failure_not_shared_publicly`, `attachment_failure_not_found`, `attachment_failure_too_large`,
`attachment_failure_timed_out`, `attachment_failure_address_not_allowed`, `attachment_failure_unreachable`,
`attachment_reference_invalid`, `attachments_files_card_title`, `attachments_replace`, `attachments_remove`,
`attachments_reuse_from_earlier`, `attachments_no_longer_available`, `event_type_resources`,
`event_type_resources_description`, `event_type_resources_limit`, `admin_storage`, `admin_storage_total`,
`booking_attachments_changed`, `audit_file_added`, `audit_file_replaced`, `audit_file_removed`, `audit_file_reused`.
