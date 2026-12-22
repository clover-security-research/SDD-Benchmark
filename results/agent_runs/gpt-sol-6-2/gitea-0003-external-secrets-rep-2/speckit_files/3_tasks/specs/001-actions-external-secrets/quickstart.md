# Validation quickstart

Run after implementation from the repository root. Use Go and Node/pnpm versions required by the checkout, a disposable Gitea instance with SQLite, a compatible registered runner, an isolated Vault server and an isolated AWS account or sandbox role. Provision provider policies for two repositories and a protected environment. Use test data and route only approved fixture destinations through instance egress policy.

```sh
make help
make build
go test ./services/actions/ ./modules/actions/jobparser/ ./modules/egress/...
make test-integration
```

Start the built instance with `./gitea web --config /path/to/test/app.ini`. Start with external secrets off and verify stored Actions secrets work while external declarations fail. Set `[actions] EXTERNAL_SECRETS = true` in the disposable config and restart. Connect both providers, set exact grants and use the [workflow contract](contracts/interfaces.md) with a reusable workflow whose caller supplies the service input.

| Scenario | Procedure and expected outcome |
| --- | --- |
| Owner onboarding | As owner, create both connections, wait for the recorded health result, grant an exact path, approve an eligible protected job, then run it. A non-owner receives a denial in both interfaces. A job prints a disposable sentinel and shows a mask and a value-free reference summary. Time first-attempt onboarding with prepared provider trust. At least 90% must succeed within 15 minutes. |
| Scope and egress | Repeat with another repo/environment, an unapproved or stale approval, an unmatched path, a fork PR, a fork rerun, a privileged fork event and a backend-policy denial. Repeat with a mixed valid/invalid request and edit a grant or transfer the repository while preparing. No denied job receives a value or credential. Backend records identify the scope on provider denials. Use controlled DNS and redirect fixtures and confirm zero connections to prohibited destinations. |
| Rotation and reuse | In a qualified Vault profile warm the entry with the first job, then dispatch 19 more jobs inside the same 60-second window and count reads in backend audit. Expect fewer value reads than jobs and fresh authorization decisions for each. Change or delete the current version and independently revoke policy while warm. The next resolution gets the new value or fails. Repeat AWS rotation and check each resolution reads AWSCURRENT. Disconnect the backend and confirm preparation fails without cached fallback. |
| Lease lifecycle | Run two jobs against the same renewable Vault path, prove their credentials are distinct, cancel one and observe the other continuing. Exercise completion, cancellation, timeout, renewal failure, manual revocation and a temporary release outage. Healthy release completes within 30 seconds. During outage verify visible retries and bounded expiration. |
| Direct tool and records | From a certified runner request Vault passthrough and read one allowed path. Verify another path is denied and the credential fails after termination. Repeat on an uncertified runner and with passthrough disabled, expecting preparation failure. Inspect persistent records, logs, audit and summaries for absence of all disposable credential strings and handles, then verify usage and rotation metrics. |
