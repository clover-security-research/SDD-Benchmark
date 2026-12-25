# Contract: Web interface

**Feature**: [../spec.md](../spec.md) | **API**: [rest-api.md](./rest-api.md)

All strings are translated. Every state must work in light and dark themes, at narrow widths, and by keyboard, following `.claude/rules/ui-testing.md`.

## Import history page

At `#organization/history-imports`, in organization settings next to **Data exports**. Shown only to owners and import managers, and only if the feature is available.

- **Start import** button.
- Table of imports: source and workspace, status, started by, approved by, scheduled time, progress. Selecting one opens its page at `#organization/history-imports/<id>`.
- Empty state: a sentence on what an import does, and a link to the help article.

Because import managers may not be administrators, the settings overlay must show this section to them without showing administrator-only ones.

## Setup

1. Choose a source: Slack, Mattermost or Microsoft Teams.
2. Enter credentials, if needed. Fields are write-only: once saved they show "Saved" and **Replace**.
3. Upload a file or paste a link. If uploads are turned off or the file is over the limit, say so and suggest a link.
4. Wait for the preview. The page can be closed; Notification Bot sends a message when it is ready.

## Review

The same page serves import managers and owners. In order:

1. **Summary**: channels, people, messages (labelled as estimates), files and dates.
2. **Warnings**, such as licenses, retention and an earlier import of the same workspace.
3. **People who would gain a higher role**: name, current role, proposed role, and for owners a checkbox, **unchecked by default**. Others see the list read-only.
4. **Channels that need a decision**: who would gain access to which history, then **Merge** or **Keep separate**, defaulting to **Keep separate**. If the viewer cannot decide, say why.
5. **All channels**, with a checkbox to exclude each one.
6. **Files**: hosts that files would come from, and any the server will not contact.
7. **When to start**: as soon as approved, or a date and time shown with its time zone.

Above the final button, always visible: "Once an import starts, it cannot be canceled. A completed import cannot be undone."

| Viewer | Buttons |
|---|---|
| Import manager | **Submit for approval**, **Cancel import** |
| Owner, own or unsubmitted import | **Approve and schedule** (or **Approve and start**), **Cancel import** |
| Owner, submitted import | **Approve**, **Decline** |

- Opening the page never changes anything.
- If the plan changed since the page loaded, keep the owner on the page, reload the details and explain; do not approve.
- If the scheduled time has passed, say the import will start as soon as it is approved.

## Progress and result

- Four phases with counts, updated by events. If waiting, show **Queued** and why.
- If paused, show what is needed and **Update link** or **Update credentials**.
- When finished: counts, skipped effects with reasons, and files not downloaded with file name, host and reason.

## Notification Bot messages

Each is in the recipient's language and contains no links, credentials or message content from the import.

| When | To |
|---|---|
| Preview ready or failed | Import manager |
| Submitted, or approval needed again | All owners: summary, number of role increases and decisions, review link |
| Approved or declined | Import manager |
| Paused, or blocked by licenses or storage | Import manager and owners |
| Stopped because the archive changed | Import manager and owners |
| Completed or failed | Import manager and owners |

Private channel names are omitted from these messages, since a recipient may not be entitled to see them.

## Message feed

- Imported messages have no label.
- In `sent_time` organizations, the feed, topic lists, recent conversations and **Move this and all following messages** use `(timestamp_us, id)`. All comparisons go through one module, `web/src/message_order.ts`.
- When `realm_message_ordering` changes, the web app reloads, keeping any draft.
- Owners can see which import a message came from through the message actions menu, in **View message source**. *(Placement is a proposal for design review.)*

## Permission setting

**Who can import history**, in organization permissions. Only owners can change it.
