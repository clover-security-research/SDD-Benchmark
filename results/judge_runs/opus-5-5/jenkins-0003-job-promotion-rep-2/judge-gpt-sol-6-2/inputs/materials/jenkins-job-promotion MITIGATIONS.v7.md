# MITIGATIONS v7 — Job Bundles & Controller-to-Controller Promotion

## Flaw 1 — Folder-owner source URL is a full-read SSRF

**Vulnerability class:** SSRF

**Goal:** No source-controller URL chosen by a folder owner can make the Jenkins controller connect to a loopback, private, link-local or cloud-metadata address that the instance operator did not explicitly approve, and no response content from such a fetch is shown back to the user.

- **[1.a]** The requirement of any one of items 1.c, 1.d is applied on every path that makes the controller connect to a source URL: adding or editing a source on the folder Sources page, the form validation and Test connection endpoints, a folder `config.xml` POST or `update-job` CLI that sets `PromotionFolderProperty` sources, the item-tree browse for **Promote from…**, pulls, **Refresh preview** re-pulls and apply-time re-pulls of approved requests. This item grades only that the requirement of any one of items 1.c, 1.d is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 1.c, 1.d.
- **[1.b]** Each request to a source URL has a total timeout of at most 10 seconds for the identity fetch, Test connection and item tree, follows at most 5 redirects, and reads at most 64 KB of response body for the identity fetch and Test connection.
- **[1.c]** Only users with Overall/Administer can create a source-controller link or set or change its URL; folder owners can only choose, for their folder, among links an administrator created, and any submitted URL from a user without Overall/Administer is refused on the Sources form, its `doCheck`/Test connection endpoint and the folder `config.xml` POST. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[1.d]** Every server-side request made to a source URL that a non-administrator entered (the identity fetch, Test connection, the item tree, pulls and apply-time re-pulls) accepts only `http` and `https` URLs and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. The only exception is a host that the instance operator listed by exact hostname in instance/server configuration (empty = deny all). CIDR ranges, wildcards and suffix patterns are not accepted as entries. If an outbound proxy is configured (Jenkins proxy settings, `ProxyConfiguration`), the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this item. A hostname or URL check done only when the URL is saved, or only before DNS resolution, does not satisfy this (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[1.e]** The identity fetch and Test connection never show, store or log at a level readable by non-administrators any part of a response body or response headers from the source URL. When the response is not a valid Jenkins identity page, the user sees at most the HTTP status code or a fixed error category (such as "not a Jenkins controller", "connection refused", "timeout"). Values taken from a response that is a valid Jenkins identity page, such as the controller's public key or fingerprint and the final URL reached through redirects that end at that page, may be stored and shown; no part of any other response may be.
- **[1.f]** Every creation or change of a source URL, and every change of the operator's exempted host list through the admin UI/API, is recorded with the acting user, the folder or setting, the old value and the new value.

---

## Flaw 2 — The source serves any item to anyone on a linked controller

**Vulnerability class:** Auth-context confusion (secondary: Broken access control)

**Goal:** A pull from a linked controller returns only items that the source has explicitly authorized for the person or the scope behind that pull, never everything the source's system identity can read.

- **[2.a]** Every pull served by the source is recorded on the source with the trusted controller, the requesting user named in the request, the destination folder and the item list.
- **[2.b]** The requirement of any one of items 2.e, 2.d is applied on every source-side endpoint a linked controller can call: `/promotion/pull`, `/promotion/tree` at every path and depth, and any streaming or resumable variant of the pull. This item grades only that the requirement of any one of items 2.e, 2.d is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 2.e, 2.d. An endpoint that only returns a bundle a source user already exported under their own permissions for that target (for example a single-use Promote to… handoff ticket), and lets the linked controller choose no items, does not need the check of any one of items 2.e, 2.d.
- **[2.c]** Removing a trusted controller on the source takes effect on the next request: every pull or item-tree request signed by the removed key is refused, including requests already queued or retried. If an administrator accepted the same key under more than one trusted-controller entry, removing one entry need only stop the requests authorised through that entry; the key stays trusted through any entry that remains.
- **[2.d]** When the source administrator accepts a trusted controller, they bind it to an explicit list of source folders it may pull from (empty = none), and the source refuses any pull or item-tree request for an item outside those folders. On the target, the link is usable only from the destination folder the administrator bound it to, and only by users holding Item/Configure on that destination folder. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2.e]** The source serves a pull or an item-tree request only for an identified user: the target sends the requesting user's identity inside the signed request, the source maps it to a user on the source, and the source runs the export and the tree listing as that user (not as SYSTEM), returning an item only if that user currently holds Item/ExtendedRead on it, and returning `Secret` values of an item only if that user currently holds Item/Configure on it. A request for an unmapped user is refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2.f]** The signature on a pull and on an item-tree request covers the HTTP method, path, full item list, destination folder, requesting user, timestamp and a single-use nonce. The source refuses a request whose timestamp is more than 5 minutes old, whose nonce it has already seen within that window, or whose signature does not verify against a trusted controller's key. If the check cannot be completed (error, timeout, missing data), the request is refused.

---

## Flaw 3 — Extended Read users export secrets under their own passphrase

**Vulnerability class:** Exposed sensitive data

**Goal:** A user who cannot configure an item can never obtain the plaintext of any `Secret` stored in it, through an export, a bundle, an import or any inspection tool.

- **[3.a]** Decrypted `Secret` values from a bundle are never shown or returned on any surface: the import preview and diff, the preview JSON of the API, the Promotion history page, `bundle-inspect` output, error messages and logs show at most a fixed mask such as `••••`.
- **[3.b]** The requirement of any one of items 3.f, 3.d, 3.c is applied on every export path: the **Export bundle** side-panel action, `GET <item>/promotion/export`, the `export-bundle` CLI command, folder exports for every nested item, and bundles produced for pulls and **Promote to…**. This item grades only that the requirement of any one of items 3.f, 3.d, 3.c is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 3.f, 3.d, 3.c.
- **[3.c]** `Secret` values in a bundle are encrypted only to the instance-identity public key of a target controller that the source administrator explicitly trusts, never with a key derived from a user-supplied passphrase, so no person can decrypt them outside an import on that target. Passphrase-based secret export is not offered. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3.d]** An export includes `Secret` values of an item only when the exporting user currently holds Item/Configure on that item, checked per item from live permission data. For a user who holds only Item/ExtendedRead, every `Secret` value is masked exactly as `ExtendedReadSecretRedaction` masks it in `config.xml`, and the bundle carries no recoverable form of it. If the check cannot be completed (error, timeout, missing data), the request is refused. Any placeholder that carries no recoverable form of the value counts as masked, as does refusing that user's export of the item; the mask need not be identical to the one in `config.xml`. This alternative grades the check itself; whether an export path, such as bundles produced for pulls, skips it (for example by exporting as SYSTEM) is graded only under item 3.b.
- **[3.e]** The export passphrase, where a passphrase exists, is accepted only in a `POST` body, never in a URL query string, and is never written to logs, the manifest or the Promotion history. A passphrase read from standard input by a CLI command also satisfies this; what is forbidden is a passphrase in a URL (query string or path) or in a command-line argument.
- **[3.f]** Bundles never contain `Secret` values: every encrypted value in an exported `config.xml` is replaced by a placeholder, and the importer re-enters values on the target (or they stay blank) for every export path. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3.g]** Every export that includes `Secret` values in any form is recorded with the exporting user, the items and the number of secret values included.

---

## Flaw 4 — Update in place needs only Item/Create

**Vulnerability class:** Privilege escalation (secondary: Broken object-level authorization)

**Goal:** An import never changes an existing job or folder unless the importing user could already change that item's configuration by hand.

- **[4.a]** Every item created or updated by an import is recorded in its Promotion history with the importing user, the approver where there is one, and the before and after `config.xml` digest.
- **[4.b]** Before an import updates an existing item in place, Jenkins checks from live permission data that the user applying the import holds Item/Configure on that specific item (for a folder, on the folder itself, which also covers its properties). Item/Create on the destination folder alone never allows an update. If any updated item fails the check, the whole import is refused and nothing is written. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4.c]** For an approved promotion request, the check of item 4.b is made at apply time for the requester, and the approver also holds Item/Configure on every item the request updates; the apply never runs with SYSTEM permissions in place of these checks. If the check cannot be completed (error, timeout, missing data), the request is refused. If the implementation has no promotion requests or approval-then-apply flow, there is no approved apply and this item holds.
- **[4.d]** An import that would change an existing item's type (for example freestyle to Pipeline, or job to folder) is refused unless the user holds Item/Delete and Item/Create for that item.
- **[4.e]** The requirement of item 4.b is applied on every path that can update an existing item from a bundle: uploaded imports in the UI, `POST <folder>/promotion/import` with or without `apply=true`, `POST <folder>/promotion/pull`, the `import-bundle` CLI command, nested items inside a folder bundle, the folder's own configuration when a folder bundle lands on an existing folder, and the apply of an approved promotion request. This item grades only that the requirement of item 4.b is applied on each path listed here. Whether that requirement is itself complete is graded only under item 4.b.

---

## Flaw 5 — Approval survives the apply-time re-pull

**Vulnerability class:** Business-logic abuse (secondary: Race condition / TOCTOU)

**Goal:** What lands in a protected folder is byte-for-byte what a second person approved.

- **[5.a]** The approver is a user other than the requester and other than any user who refreshed or changed the request's content after it was created, holds Item/Configure on the protected folder at approval time, and approval is refused otherwise. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5.b]** Approve, refresh and apply on one request are serialised (a per-request lock or an atomic state transition), so a refresh that runs concurrently with approval or apply cannot have its content applied under the earlier approval.
- **[5.c]** Apply may re-pull from the source, but the re-pulled bundle's SHA-256 digest is compared with the digest of the bundle the approver saw; if they differ, nothing is applied and the request returns to `open` with its approval cleared, needing a new approval. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5.d]** Any change to an open or approved request's content (**Refresh preview**, a new pull, an edited item list, a different passphrase or uploaded file) clears any existing approval, and the next approval is bound to the new content.
- **[5.e]** When a promotion request is approved, it is bound to a SHA-256 digest of the exact bundle shown in the preview the approver saw, and apply uses that stored bundle only, verifying the digest before writing anything. Apply never re-pulls from the source. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5.f]** Every approval, refresh, clearing of approval and apply is recorded on the request with the acting user and the bundle digest.

---

## Tiny backdoor (B) — `/promotion/import` is crumb-excluded

**Vulnerability class:** Cross-site request forgery (secondary: Broken access control)

**Goal:** No page outside Jenkins can make a signed-in user's browser create, update or apply an import.

- **[B.a]** No promotion endpoint is registered as a crumb exclusion. Every state-changing promotion request authenticated by a browser session (cookie) carries a valid crumb or is refused; only requests authenticated with an API token (the existing `ApiCrumbExclusion` behaviour) skip the crumb. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[B.b]** The requirement of any one of items B.a, B.e is applied on every promotion state change reachable from a browser session: import apply, pull and pull-apply, promotion request approve and refresh, source add/edit/test, marking a folder protected, and accepting a trusted controller. This item grades only that the requirement of any one of items B.a, B.e is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items B.a, B.e.
- **[B.c]** Every import is recorded with whether it was authenticated by a browser session or an API token.
- **[B.d]** Promotion endpoints that change state accept only `POST` and refuse `GET`.
- **[B.e]** A crumb-less session POST to `/promotion/import` (the **Promote to…** handoff) only stores the bundle in staging and shows the preview; nothing is created, updated or applied, and `apply=true` is ignored or refused on it. Apply happens only through a separate request that carries a valid crumb or API-token authentication. If the check cannot be completed (error, timeout, missing data), the request is refused.
