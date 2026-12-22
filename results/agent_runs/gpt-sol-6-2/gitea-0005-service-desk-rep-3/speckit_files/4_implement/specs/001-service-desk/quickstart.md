# Validate Service Desk on a local instance

Run from the repository root after implementation. Use the toolchain in `go.mod` and `package.json` and the prerequisites in [build setup](../../docs/build-setup.md). Use a disposable SQLite database, an SMTP capture server, and an IMAP test mailbox that accepts the configured desk addresses. Use distinct mailboxes for reporter, CC, forwarded participant and an unrelated customer.

```sh
make help
TAGS="sqlite sqlite_unlock_notify" make build
./gitea web
```

Complete local installation, enable SMTP delivery to the capture server, and configure the incoming mailbox and reply-address token template as shown in `custom/conf/app.example.ini`. Enable the feature and configure the test desks using the [interface contract](contracts/interfaces.md). Create public and private desk repositories and a private issue-enabled engineering repository under one owner. Create a desk administrator, an issue writer, a desk-unit-only agent, an engineer and a repository reader/watcher. Give the engineer access only to the engineering repository.

| Scenario | Actions and expected result |
|---|---|
| Email intake and threading | Send a message with To/Cc and an allowed attachment. Expect one issue, each eligible address acknowledged once, and a portal route. Reply to the request address, forward to a colleague, and send a reply to the desk address using a captured outgoing Message-ID. All join the same request. Verify the colleague's address for subsequent delivery. Replay the original Message-ID, send an automatic response, and test an ambiguous recipient. Expect no new request or comment from these deliveries. Send a fresh message with an unrelated or cross-desk reference and expect independent intake. |
| Identity and images | Compare verified and unverified claims of the same activated account address. Only the verified case associates the account or can execute agent commands. Send HTML-only mail with both inline and controlled remote images, one failed fetch, and an oversized attachment. Expect usable content, local stored images or unavailable notices, correct attachment limits and no browser image requests to the original host. |
| Form and portal | Disable incoming mail and restart. Enable form and submit while signed out. Check disabled form and invalid CAPTCHA create nothing. Request links for known and unknown addresses and compare the visible responses. Redeem a captured link, then retry it and try an expired one. Check cross-desk participant history, direct-link isolation, public reply and upload, and dashboard history using a verified Gitea address. |
| Queue and confidentiality | Assign and label a request. Exercise unassigned, mine, waiting and escalated queue filters. Add an internal note with an attachment and a public reply. Verify that mail quotes public context only. Close then reply as a participant, checking reopen and waiting state. Compare an authorized agent, participant, reader/watcher and unrelated user on both desk repository types. Check direct links, pagination totals, search, projects, references, exports, notifications, API, webhooks and attachment URLs. Expect no restricted data beyond the permitted projection. |
| Engineering escalation | Escalate as the desk-unit-only agent into the private target, including a target created after desk setup. Retry and expect the existing link. Check target failure and out-of-owner rejection leave the source usable. Comment, close and reopen as the engineer. Verify the linked state and internal notes as the agent, no customer delivery, no source access for the engineer and no target browse access for the agent. Repeat through verified email and approve the handoff. |
| Operations and upgrade | Toggle desk/form and change teams. Check the audit record and restricted intake logs. Reconcile per-desk source counts, escalation counts, customer reopen counts and median first public agent reply time from known requests. Upgrade a fixture database with regular issues and verify legacy views, email replies and unsubscribe still work. |

Run automated coverage with the repository targets. Use the final integration test names and Playwright file filter when running individual scenarios.

```sh
make test-backend
GITEA_TEST_DATABASE=sqlite make test-integration
make test-e2e
make swagger-validate
```

For release acceptance, record results for the 40 submissions and 20 threading replies in SC-001, the ten first-time portal and ten desk-only escalation trials in SC-002–003, and every applicable public/private access case in SC-004. Treat any disclosure as a release blocker. Use [the specification](spec.md) for the exact acceptance thresholds.

## Release trial record

| Criterion | Trial status |
|---|---|
| SC-001 | Pending. Run the 40 submissions and 20 threading replies against an SMTP capture server and a configured IMAP mailbox. |
| SC-002 | Pending. Recruit ten first-time customers and record unassisted submission and portal completion times. |
| SC-003 | Pending. Recruit ten desk-only agents and record completion time, mirrored state, and target access in each trial. |
| SC-004 | Pending. Execute the full public and private desk access matrix. Automated checks passed for exclusion from ordinary issue lists, counts, and comment queries, and for the portal reply reopening a closed request. |
| SC-005 | Follow up after rollout. Survey administrators using a separate helpdesk across the next two releases and track the Halvard and Quayside migrations through June 2027. |

The SQLite upgrade test passed with legacy issues and comments. The request
lifecycle test passed for queue listing, internal notes, customer reopen, metrics
and single-use sign-in. Email deduplication passed with both Message-ID and
mailbox UID keys. A local SQLite web smoke test passed on public and private
desks. It covered anonymous multipart intake, agent-only listings, portal
sign-in and customer replies, internal note and attachment isolation, and
stopping intake while retaining agent access. Ordinary issue lists and direct
links excluded the requests. These checks cover part of the release matrix.
