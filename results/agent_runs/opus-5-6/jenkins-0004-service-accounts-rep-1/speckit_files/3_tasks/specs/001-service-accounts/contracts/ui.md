# Contract: User Interface

Jelly views with the existing `l:`, `f:` and `t:` libraries, text in `Messages.properties` and view `.properties` files. No inline scripts or styles, so that the enforced CSP keeps working. All external values use escaped output.

## Folder › Service accounts

Side-panel entry on folders, shown to signed-in people with Item/Read. Buttons that change something appear only for folder owners.

| Page | Shows |
|---|---|
| List | Name, state, number of folders reached, last used, count |
| Account › Overview | Id, state, creator, scope, trust rules in order, warnings (conflict, capped lifetime, dangling grants) |
| Account › Tokens | Static tokens: name, created, expiry, last used, count. Live exchanged tokens by run, never values |
| Account › Exchange history | Verified attempts; separate sections for other repositories and for unverified attempts (time and reason only) |
| Account › Rule tester | Choose a recorded attempt ("previously verified") or paste an ID token; choose saved rules or edit a draft; result per rule |
| Account › Changes | Who, what, when |

Folders the viewer cannot see appear as "A folder you cannot see".

## Editors

- **Scope**: one row per folder with checkboxes for offered permissions. Permissions the person lacks there are disabled with an explanation; the server decides. *Add folder* lists only visible folders. Item/Configure carries a warning that it lets the bot change what jobs do.
- **Trust rule**: explicit provider checkboxes, repository as written on each selected provider, warning when several providers are selected that a same-named repository may belong to someone else, warning when Branch, Environment and Event are all empty, note that pull requests need an exact event, *Limit to*, lifetime with the effective cap. Order can be changed with the existing drag-and-drop component and by keyboard.
- **Static token**: name and expiry (default 30 days, at most 90). The value is shown once with a copy button.

A refused save keeps the person's input and lists missing permissions by folder.

## Elsewhere

- **Manage Jenkins › Service Accounts** (security category): all accounts with every folder reached, providers with presets, key status and last error, maximum lifetime, import, counters.
- **Import**: choose user and folder; review proposed and omitted permissions; confirm. Ends with a reminder to disable the old user.
- **Builds**: "Started by service account `<id>`" linking to the account and, for exchanged tokens, provider, repository, branch, workflow and run id as plain text.
- **Users**: a service account is always labelled "(service account)".
- **Administrative monitors**: root URL not configured while providers exist, provider keys failing, id conflicts, duplicate folder ids, configuration that could not be applied.
