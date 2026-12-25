# Contract: User interface

All text uses `t()` in US English. Controls have labels, work with the keyboard, and fit mobile.

| Place | Who | Content |
|---|---|---|
| Document menu: **Request acknowledgement** | `createAcknowledgementRequest` | Opens the request dialog. Hidden while a request is open |
| Request dialog | Same | People, groups, Everyone, due date, message, typed name, nested documents. Shows `preview` as the audience changes |
| Banner above the document | People who can open it | See below |
| Sidebar: **To confirm** | Recipients | Open requests still to confirm. Hidden when empty |
| Tab: **Report** at `/doc/:slug/report` | `readReport`, if a request exists | See below |
| **Record in person** dialog | `recordInPerson` | Pick people, or upload a CSV and see skipped rows |
| Settings: **Acknowledgements** | Admins | All requests in the workspace, each opening the same report by request id |
| Settings: **Security** | Admins | Turn the feature on or off |

## Banner

| Situation | Shows |
|---|---|
| Outstanding | Requester, due date, message, progress, typed name if required, **I've read and understood** |
| Confirmed | "You confirmed this on 12 Jan", with the method or "recorded by Ana Ruiz", and progress |
| Pack | "3 of 13 documents confirmed" and a link to the next one |
| Not a recipient | A single line with progress |
| Closed, withdrawn, paused or feature off | No banner |

- If two requests cover the document, both are shown.
- After a version or round error, a dialog shows the server's copy of the text, and the person confirms there.
- The banner is not shown on revisions, public shares or in presentation mode.

## Report

- Progress, due date, and actions: edit, ask everyone again, nudge, close, withdraw, export.
- A paginated table with filters for status, group and method. For packs, a row opens to show each document.
- Collapsed sections for earlier rounds, earlier requests and withdrawn requests.
- A notice when people were left out because of the limit.
- For in-person records, the device is labelled as the recorder's.
- Withdraw and ask again need confirmation, and say what will happen.

## Client data

- `AcknowledgementRequestsStore` and `AcknowledgementRecipientsStore`. Neither is saved to IndexedDB, so nothing stays on the device after rights are lost.
- Requests per document are read through a map keyed by document id, so a change does not re-render every open document or sidebar row.
- Fetches use `KeyedCoalescedFetch`. A websocket update during a fetch causes one more fetch.
- If the server refuses the report, its rows are removed from the store.
