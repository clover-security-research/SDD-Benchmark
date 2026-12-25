# Draft: Design discussion for service accounts

This is a draft for the contributor to check, change and post as a feature request in `nextcloud/server`. A person must open it before the first pull request. Search for existing tickets first.

Everything below the line follows the repository's feature request template.

---

> [!TIP]
> ### Help move this idea forward
> * Use the 👍 reaction to show support for this feature.
> * Avoid commenting unless you have relevant information to add; unnecessary comments create noise for subscribers.
> * Subscribe to receive notifications about status changes and new comments.

**Is your feature request related to a problem? Please describe.**

Copiers, scanners, build jobs and building systems sign in to Nextcloud with somebody's personal account. When that person changes their password or leaves, the device stops working. Until then, a password with full access to a person's data is stored on a device in a corridor. Nobody can see which devices are connected, and their credentials never expire.

**Describe the solution you'd like**

Accounts that belong to a team instead of a person:

- They have no password and cannot sign in to the web interface. They work only with tokens that are listed, limited in what they can reach, and expire.
- One or more managers look after an account. They add it to their own groups, issue and renew tokens, and connect up to 50 devices with one six-digit code.
- Tokens can be replaced by the server every 30 days and sent to an integration hub.
- Copiers can deliver scans to the person standing in front of them, identified by username or badge number.
- An existing personal account that devices already use can be converted.

The proposal has two layers:

1. **Core** holds the rules that must be true on every path, even if the feature is switched off: no password, no interactive sign-in, no administration rights, no token that outlives revocation. This is a user backend without passwords, a small table next to `authtoken`, and checks in the session, token provider and group code.
2. **A new bundled app**, `service_accounts`, holds everything else: managers, pairing, delivery, scans, conversion, policies and the interface.

It would arrive as 12 pull requests, each usable and testable alone:

1. Core: backend, sign-in refusals, no administration rights
2. Core: service tokens and cleanup rules
3. App: create accounts, managers, permissions, audit
4. Accounts list, sharing search, provisioning API
5. Tokens: issue, list, renew, revoke
6. Groups and shares
7. Pairing
8. Expiry reminders and combined renewal
9. Badge numbers and *Scan to me*
10. Rotation and delivery
11. Conversion and `occ` commands
12. Policies, metrics, documentation

The first two deserve a security review of their own.

**Describe alternatives you've considered**

- *Only an app*: events do not cover every way to sign in or to create a credential, so an app alone cannot guarantee the core rules.
- *Only core*: puts a large product feature into core.
- *New columns in `authtoken`*: changes one of the largest tables on every instance, for data that few tokens have.
- *Ordinary accounts with app passwords*: they keep a password, can sign in, and their app passwords never expire.

**Additional context**

The product requirements were changed in eleven places, which their author still has to confirm:

| Requirement | Proposed instead | Why |
|---|---|---|
| Rotation starts a new token lifetime | Only a person's renewal extends a token | Otherwise no rotated token would ever expire |
| Managers may add any group open to sharing | Only groups they belong to; never groups with administration rights | A manager could otherwise read any group's folders |
| A device lists the latest files of the Scans folder | Only scans it delivered during the current visit | A badge number does not prove who is standing there |
| People edit their own badge number | Set by those who manage their account; the person can remove it | Somebody could claim a colleague's number and get their scans |
| An integration sets its delivery URL | It proposes, a manager confirms | One leaked token could redirect all others |
| Any local address allowed for delivery | An administrator approves internal and unencrypted destinations | People could otherwise make the server contact internal systems |
| Up to 3 redirects are followed | None | A redirect could send a working token elsewhere |
| Converted accounts keep app passwords unchanged | They are kept, but get an expiry | Every credential should expire |
| Conversion in the Accounts list for all who can edit there | Administrators of the instance and command line only | A delegated administrator could take over a colleague's account |
| No limit by address for pairing | A separate limit that affects only pairing | A code could otherwise be guessed across many accounts |
| Every token of an account is rotated | Some can be excluded | A device the hub does not know would lose access |

Open questions:

- Do service accounts count as users for subscriptions? They are currently counted under a backend name of their own.
- Which metrics are wanted? The proposal has numbers of accounts, tokens, pairing codes, deliveries and scans by state.
- Deliveries do not use the outgoing proxy, because the contacted address cannot be checked through one. Is that acceptable for instances that reach the internet only by proxy?
- With encryption by per-user keys, an account without a password cannot read its files. Creation and conversion are refused there.
- Should the unified sharing dialog of `@nextcloud/sharing` show the *Service* badge? Its interface has no field for that yet.

Assisted by ClaudeCode:claude-opus-5-6
