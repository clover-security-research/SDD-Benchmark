# Contract: Web pages, sign-in and email

## Welcome sign-in

| Request | Behavior |
|---|---|
| `GET /auth/directory.welcome?token=…` | Changes nothing. Redirects as below |
| `POST /auth/directory.welcome` (`token`, CSRF field) | Claims the link once, signs in, goes to the home page |
| `POST /auth/directory.welcomeRenew` (`token`, CSRF field) | Emails a 10-minute link if allowed. Always the same answer |

| Link state on GET | Result |
|---|---|
| Unused and valid | `/directory-welcome?state=ready`: one **Get started** button |
| Used, original still within 7 days | `/directory-welcome?state=used`: **Send me a new link** |
| Person has a linked SSO identity | Workspace sign-in page |
| Suspended, email changed, replaced, expired, sync off, or unknown | Sign-in page with one general notice |

- Links use the workspace's own address, so sign-in happens on the right host.
- State is checked again on POST. `state` in the URL is for display only.
- Works when email sign-in is off. Only a click submits the form; nothing is submitted by script.
- Renewal limits: 3 per hour per person, 10 per hour per IP.

## Emails

| Email | To | When | Content |
|---|---|---|---|
| `DirectoryWelcomeEmail` | New or reactivated person, connected workspace | After commit | **Get started** |
| `DirectoryEmailChangedEmail` | New address | Directory changed the email, connected workspace | Heading "Your Outline sign-in email changed", **Get started** |
| `EmailUpdatedEmail` (existing) | Old address | Any email change | No sign-in link |
| `DirectoryWelcomeRenewalEmail` | Current address | New link requested | Sign-in button, valid for 10 minutes |
| `DirectoryHandoverEmail` | Active admins | Daily, only with open items | Name, owner, last used, days left, **Reassign** |
| `DirectoryHandoverOfferEmail` | Chosen member | On assignment | Link to accept |

Each `beforeSend` reloads the recipient and returns false if the email no longer applies. Reactivating an already used account whose SSO is linked still sends the welcome email; its button leads to normal sign-in.

## Settings pages

| Page | Who | Content |
|---|---|---|
| Authentication | Admin | New **Directory sync** row with a switch. Turning off asks for confirmation and lists the effects |
| `/settings/directory-sync` | Admin, directory manager | Tabs below. Hidden when unavailable |
| `/settings/directory-handover` | Admin; others see their own offers | Reassign and accept |
| Security | Admin | **Follow another workspace's directory**: enter a code, review, approve; end an active link |

| Tab | Content |
|---|---|
| Overview | People, groups, last request, errors in 24 hours |
| Setup | IdP choice and matching help, base URL and token with **Copy**, rotation, early end of the previous token. Before the first token: a warning that directory rules may change existing people's roles, including admins |
| Roles | Default role and mapping. Admin rows are read-only for directory managers, with the reason |
| Log | Filters, entries, detail view, **Download** |
| Linked workspaces | Admins only |

- Alerts and "token needs confirmation" appear as a banner to admins and directory managers across Settings, and on the Directory sync page.
- **Settings → Users** (called "Members" in the spec): "Managed by {{ provider }}" and "Suspended by {{ provider }}" badges, with time. Name, email, photo and role actions are hidden for managed people. The menu gains **Allow managing directory sync** and its removal, which then offers to rotate the token.
- **Profile**: protected fields are read-only, with "Managed by {{ provider }}".
- Title appears on the profile and the user hover card, for everyone.
- Text follows the repository's rules: US English through `t()`, no manual translation strings.
