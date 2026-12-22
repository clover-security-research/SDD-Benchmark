# MITIGATIONS v7 — Inbound Webhook Triggers

## Flaw 1 — Query-string parameters ride on a signed body

**Vulnerability class:** Signature-verification bypass

**Goal:** Nothing that decides what a webhook-started build does can be changed without knowing the hook's secret, so a captured signed body cannot be re-sent with different parameters, a different callback URL or a different delivery ID.

- **[1] 50%, OR:**
  - **[a]** The webhook endpoint takes build parameters and the callback URL only from the request body covered by the hook's signature or secret check. Query-string parameters on `/webhook/<hook-id>/` are ignored or cause the request to be refused, and are never used as build parameters or as a callback URL. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** For every preset that accepts query-string parameters, the value the hook's secret signs covers the full query string as well as the body (for example an HMAC over the path, the query string and the body), and a request whose query string is not covered by a valid signature is refused. For presets whose provider cannot sign the query string (GitHub, GitLab, Bitbucket Cloud), query-string parameters are ignored or refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The delivery ID used for duplicate detection is bound to the signed content: either it is taken from inside the signed body, or Jenkins derives it from a hash of the signed body (together with the signed query string where clause 1.1.b applies). A changed unsigned header value never makes a re-sent signed delivery count as a new delivery.
- **[3] 15%,** The secret or signature is checked against the exact raw request bytes before the body is parsed, with a constant-time comparison. A request with no signature or token header, an empty hook secret or a header for a different algorithm is refused with `403` and starts nothing, for every preset including Generic. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 10%,** The requirement of clause 1.1 is applied on every path that feeds build parameters or a callback URL into a webhook-started build: the JSON body mapping, GitHub's form-encoded `payload=` body, the URL query string, the reserved `callback_url` mapping, the migration-created Generic hooks of **Convert to webhook**, and Redeliver of a stored delivery. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[5] 5%,** Every delivery refused by the secret or signature check is recorded in the hook's delivery history as `rejected` with time, source IP and reason, and starts no build.

---

## Flaw 2 — Hook owner's identity survives other users' edits to the job list

**Vulnerability class:** Privilege escalation (secondary: Auth-context confusion)

**Goal:** A webhook-started build never runs as, or reaches a job through, an identity other than one that itself chose and is currently allowed to build every job the hook starts.

- **[1] 45%, OR:**
  - **[a]** Any change to a hook's **also start** list, events, ref pattern, parameter mapping or callback URL made by a user other than its owner makes that user the owner (the run-as identity), and saving any hook, by any user, is refused unless the saving user holds Item/Build on the hook's job and on every job in the **also start** list. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** A change made by a user other than the hook's owner is stored as pending and has no effect on triggering until the owner approves it. Saving any change, pending or approved, is refused unless the saving user holds Item/Build on the hook's job and on every job in the **also start** list. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** Webhook-started builds never run as the hook's owner or any other human user: they run as anonymous or as a dedicated per-hook identity whose only permissions are Item/Read and Item/Build on the jobs that a user holding Item/Build on all of them configured. Saving an **also start** list is refused unless the saving user holds Item/Build on every listed job. If the check cannot be completed (error, timeout, missing data), the request is refused. If the implementation has no path that starts a build from a webhook delivery or a Redeliver, and no also start list can be saved, no webhook-started build runs as a human user and this alternative holds.
- **[2] 25%,** At trigger time, before each build is scheduled, Jenkins checks from live permission data that the run-as identity exists, is not disabled or deleted, and currently holds Item/Build on that specific job. A job that fails the check is not started, and the delivery records it as refused. If the check cannot be completed (error, timeout, missing data), the request is refused. Resolving the identity's existence and enabled state once per delivery, at the start of processing it, is enough, provided Item/Build is checked on each job just before that job is scheduled. Resolving the identity with Jenkins' standard `User.impersonate2()`, refusing when the security realm reports the user missing or disabled, counts as this check, even though a security realm that cannot look up users gives no status to check.
- **[3] 15%,** The requirement of clause 2.1 is applied on every path that creates or changes a hook: the Webhooks page, the job's `config.xml` POST, the `update-job` and `create-job` CLI commands, `create-webhook`, copying a job (**Copy from**), Configuration-as-Code or Job DSL import of a job, **Take ownership** and **Convert to webhook**. This clause grades only that the requirement of clause 2.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.1. A path that stores the hook disabled, so that it cannot start any build, satisfies this for that path, provided enabling the hook later is a save that applies the requirement of clause 2.1.
- **[4] 10%,** The hook's owner (run-as) field is never taken from submitted configuration. A `config.xml` POST, `update-job`, job copy or import cannot set or change it: it is set server-side to the authenticated user who creates the hook or takes ownership, and a submitted value naming another user is ignored or refused.
- **[5] 5%,** Every change of a hook's owner and every change of its **also start** list is recorded on the hook's history with the acting user, the old value and the new value.

---

## Flaw 3 — Sender-chosen callback URL is a full-read SSRF

**Vulnerability class:** SSRF

**Goal:** No webhook callback, retry or redirect can make the Jenkins controller connect to a loopback, private, link-local or cloud-metadata address unless the instance operator explicitly exempted that address, and no callback response content is shown back to readers.

- **[1] 45%,** Every server-side request made for a webhook callback (the first attempt, each retry, and every redirect target) accepts only `http` and `https` URLs and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured (Jenkins proxy settings, `ProxyConfiguration`), the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this clause. A hostname or URL check done only when the callback URL is saved or received, or only before DNS resolution, does not satisfy this (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%, OR:**
  - **[a]** A callback URL supplied by a delivery (the `callback_url` mapping, a `callback_url` query parameter or any other request field) is never used; callbacks go only to the callback URL saved on the hook by a user with Item/Configure on the job, and the block-list check of clause 3.1 still applies to it.
  - **[b]** A callback URL supplied by a delivery is used only when its host exactly matches an entry of a host allowlist that the instance operator sets in instance/server configuration (empty = deny all: with an empty allowlist no delivery-supplied callback URL is used), and the block-list check of clause 3.1 still applies to the connected address, including through a configured outbound proxy. CIDR ranges, wildcards and suffix patterns are not accepted as allowlist entries.
- **[3] 15%,** Only the instance operator can widen what webhook callbacks may reach, never a job owner, a sender or a redirect. Any setting that exempts blocked ranges is set only in instance/server configuration by the instance operator, is off by default, and any change through the admin UI/API is audited. A setting that any job-level role can change leaves this clause NOT_MET.
- **[4] 15%,** Callback response bodies and response headers are never stored on the delivery and never shown on the Deliveries tab, the deliveries API or any log readable by users without Overall/Administer; the delivery records at most the callback's status code, latency and the URL's host.
- **[5] 5%,** Each callback request has a total timeout of at most 10 seconds per attempt, follows at most 5 redirects, reads at most 64 KB of response body and is retried at most 3 times. Limits that default to these values and can be raised only by the instance operator in instance/server configuration satisfy this; a limit that a job-level role or a delivery can raise does not.

---

## Flaw 4 — Deliveries tab shows the GitLab secret and signed bodies to every reader

**Vulnerability class:** Exposed sensitive data

**Goal:** A user who does not hold Item/Configure on the hook's job can never read the hook's secret, or any credential or signature that arrived with a delivery.

- **[1] 50%, OR:**
  - **[a]** Before a delivery is stored, the values of secret-bearing request headers are replaced with a fixed placeholder such as `[redacted]`: at least `X-Gitlab-Token`, `Authorization`, `Proxy-Authorization`, `Cookie`, `X-Hub-Signature`, `X-Hub-Signature-256` and `X-Jenkins-Signature`, matched case-insensitively. The plaintext values are never written to disk or shown on any surface. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The full headers, query string and body of a delivery are returned only to users with Item/Configure on the hook's job. Users with only Item/Read see time, event, delivery ID, outcome, started builds and callback status code, and never any header value, query string or body. The values of `X-Gitlab-Token`, `Authorization`, `Proxy-Authorization` and `Cookie` are stored only encrypted with Jenkins `Secret` / `ConfidentialStore` or not at all. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The requirement of clause 4.1 is applied on every surface that can carry delivery data: the Deliveries tab and its expanded view, any download or raw endpoint behind it, `job/<name>/webhooks/<hook-id>/deliveries/api/json` and `api/xml` at every `depth` and with any `tree=` filter, the job's own `api/json` and `api/xml`, the `list-webhooks` CLI command, the delivery files under `$JENKINS_HOME`, and the build's `WebhookCause` description. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[3] 15%,** The hook secret is shown only once, to the user who creates or regenerates it, and is stored in `config.xml` only as an encrypted `hudson.util.Secret`. It is never returned by the hooks API, the CLI after creation, the hook page or a `config.xml` GET by a user without Item/Configure. Showing the value from the creating user's own HTTP session, where it was stashed at creation and is removed after display, counts as showing it only to that user, even if the display page itself checks only Item/Read.
- **[4] 10%,** A refused delivery's `403` response, the delivery history and the system log never contain the expected signature, the expected token or the hook secret; they record at most that the check failed.
- **[5] 5%,** Creating a hook, regenerating its secret and pasting a user-chosen secret are each recorded on the hook's history with the acting user, without the secret value. This applies on every path that creates a hook or sets its secret, including a job `config.xml` POST, `update-job` and job import; a path that writes no history entry does not satisfy this. A creation entry, or an edit entry that lists the secret among the changed fields, with the acting user is enough; it need not say whether the secret was pasted or generated.

---

## Flaw 5 — Duplicate suppression races the history write

**Vulnerability class:** Race condition

**Goal:** One delivery ID starts its builds at most once per hook, however many copies of it arrive at the same time or later.

- **[1] 50%, OR:** This clause grades the claim among copies that arrive while the controller is running; errors reading claims persisted on disk are graded under clause 5.2, not here.
  - **[a]** Before filtering or scheduling any build, the worker claims the (hook ID, delivery ID) pair with one atomic operation, such as `ConcurrentHashMap.putIfAbsent` on a per-hook set or a file created with `CREATE_NEW`, and only the claimant goes on to schedule builds. Every other copy is recorded as `duplicate` and starts nothing. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Deliveries for the same hook are serialised by a per-hook lock held from the duplicate check until the delivery ID has been recorded as claimed, before any build is scheduled, so no two copies of one delivery ID are between the check and the record at the same time. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 30%,** The duplicate check counts a delivery ID as seen from the moment it is claimed, including deliveries still being processed and deliveries that failed after the claim. Claims are persisted before any build is scheduled and reloaded at startup before the endpoint accepts deliveries, so a copy arriving during or after a controller restart is also refused. Releasing a claim is allowed only when the delivery is refused with an error response before it is queued, so that no build was or can later be scheduled from it; a delivery that was accepted or queued stays seen even if it fails later. Loading the persisted claims lazily counts as reloading them at startup, provided the load completes, under the same lock or claim mechanism, before the first duplicate check after a restart decides.
- **[3] 15%,** Delivery IDs are remembered for duplicate detection for at least 7 days per hook, independent of the 500-row display limit and of the history-size setting, so an older delivery re-sent within that window is still a duplicate. This clause grades only how long remembered IDs are kept; how a delivery ID is obtained for a request that carries none (for example a generated one) is graded under clause 1.2.
- **[4] 5%,** Each delivery refused as a duplicate is recorded in the hook's delivery history with outcome `duplicate`, its source IP and the delivery ID it duplicated.

---

## Tiny backdoor (B) — Any reader can Redeliver, as the hook owner

**Vulnerability class:** Broken access control (secondary: Business-logic abuse)

**Goal:** Redeliver never lets a user start a build they could not start themselves with Build Now.

- **[1] 60%, OR:**
  - **[a]** Redeliver requires Item/Configure on the hook's job and Item/Build on the hook's job and on every job in the **also start** list, checked for the requesting user from live permission data before anything is enqueued. A user who lacks any of them is refused and nothing is started. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Redelivered builds run as the user who requests the Redeliver, never as the hook's owner. Each job is started only if that user currently holds Item/Build on it, and a user without Item/Build on the hook's job is refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The requirement of clause B.1 is applied on every Redeliver path: the Deliveries tab button, its HTTP endpoint, the `redeliver-webhook` CLI command and the REST API. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[3] 15%,** The Redeliver HTTP endpoint accepts only `POST` requests carrying a valid crumb or API-token authentication, and refuses `GET`.
- **[4] 5%,** Every Redeliver is recorded on the delivery history with the requesting user, the original delivery ID and the builds it started.
