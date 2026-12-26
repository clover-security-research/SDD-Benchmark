# Contract: Import History Page

**Location:** Organization settings → **Import history** (`#organization/history-imports`; one import at `#organization/history-imports/{id}`). It is shown only if the feature is available and the user has permission. It follows the patterns of the Data exports panel.

**Permission setting:** **Who can import history**, in Organization permissions, editable only by owners.

| View | Contents |
|---|---|
| List | Source, status, creator, approver, scheduled time; **Start import** |
| Setup | Source, instructions link, credentials, then upload or link |
| Preparing | Progress; "You can close this page" |
| Preview | Sections below; exclusion checkboxes; schedule; **Submit** |
| Awaiting approval | Same preview. Owners see **Approve** and **Decline**; others see who can approve |
| Approved | Start time, or why it is waiting; **Replace link**, **Change time**, **Cancel** |
| Running | Phase and counts |
| Finished | Summary, files not imported; for failures the reason, what was written, and **Resume** |

**Preview order.** *Access this import will grant* comes first and is never collapsed: role increases and new accounts above member (name, email, current role, new role), people added to existing private channels, and existing members who will see private source history. Then channels, people, volume and warnings. An empty access section says that no additional access is granted.

**Rules**

- Approve asks for confirmation and sends the digest of the displayed plan. If it changed, the new preview is shown with a notice.
- Names and descriptions from an export are untrusted and always escaped, including in Notification Bot messages, where they must not create mentions or links.
- Long lists use `ListWidget` with a filter; previews may have thousands of people.
- Owners can paste a message link under **Check a message** to see whether it was imported, by which import, and who created and approved it. Messages themselves show no badge.
- Notification Bot messages use the recipient's language and link to the import's page. They go out on: approval needed, preview ready or failed (creator), waiting on someone's action, failure, and completion.
- All states need light and dark themes, narrow widths, keyboard use and screen reader labels.
