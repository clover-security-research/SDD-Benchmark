# Contract: Pages and components

Built from `ui-kit` primitives and FormKit. BEM class names, translatable strings and sentence case throughout.

| Route | Page | Who |
|---|---|---|
| `/appeals` | Join a case: reference, access code, email, 6-digit code | Anyone |
| `/appeals/mine` | My appeals: one row per case with reference, decision, deadline and status | Members, and appeal mode |
| `/appeals/:reference` | Case page | Parties and reviewers |
| `/appeals/register` | Public register with year and outcome filters | Per site visibility |
| `/review/appeals` | Appeals tab with status, type and age filters | Reviewers |

My appeals is linked from the user's activity page. The register is linked from `/appeals`.

## Case page

| Region | Party | Reviewer adds |
|---|---|---|
| Header | Reference, status, deadline | Assignee, pick up, reassign |
| Decision panel | Type, rule, facts, date, account, content. "Closest available version" when not exact | Linked post action |
| Thread | Messages by role label | Names of reviewers |
| Evidence | Cards; neutral notice when unavailable | "Not visible to the parties" mark |
| Composer | Notice of who can read the thread, then editor and evidence picker | Reminder not to name colleagues or reporters |
| History | Party events | Full timeline: flags, notes, actions, routing |
| Side actions | New access code, representatives, download case file, leave on this device, dispute settlement links | Decide |

**Decide form**: outcome options come from the server. Modify on a silence or suspension shows a date field limited to before the current end. The reason is required. A confirmation repeats what will happen.

**States to cover**: open to appeal, closed to appeal, awaiting review, under review, decided, applied, needs attention (reviewers only), read-only for conflict of interest.

## Appeal mode layout

`AppealModeLayout` replaces the header, sidebar, footer navigation, banners and plugin outlets. It shows the site logo, "Your account is suspended. You can use this page to appeal.", My appeals and Log out. When an API response has `error_type: "appeal_mode"`, or the mode has ended, the page reloads.

## Notice message

On a notice's private message, notice group members see "Close report" with "No action" or "Action taken". The second needs one or more recorded decisions selected from a list. Closed notices show the outcome and case links.

## Accessibility

Status changes and new messages from polling are announced through the existing live region. Focus moves to the first error on a refused form. Status is never shown by colour alone.
