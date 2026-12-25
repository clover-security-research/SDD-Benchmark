# Documentation Draft: Service Accounts

Task T118. Draft for jenkins.io.

A service account is an identity for scripts and pipelines. It belongs to a folder and can do only what you allow, only in the folders you choose. The authorization strategy never gives it anything, not even what every logged-in user may do.

There are two ways to act as a service account:

- **Keyless**: a GitHub Actions or GitLab CI job proves its identity with a token that the platform signs, and exchanges it for a short-lived Jenkins token. No secret is stored. Prefer this.
- **Static token**: for scripts that cannot identify themselves. It expires after at most 90 days.

## For folder owners

You need Item/Configure on the folder that will own the account, and every permission you want to give.

### Create an account

1. Open the folder and select **Service Accounts**, then **Create Service Account**.
2. Enter a name. The id is `<folder>/<name>`, for example `team-payments/deployer`. Renaming or moving the folder changes it.
3. Choose permissions on the folder. Add other folders if necessary. Permissions on a folder also apply to everything in it, now and later.
4. Select **Create**.

You cannot give a permission that you do not have yourself on the folder and on every folder below it. The message lists what is missing.

### Give a pipeline access

Select **Add rule** on the page of the account. A pipeline must meet every condition of a rule. The first rule that matches decides.

| Field | Meaning |
|---|---|
| Identity providers | The platforms on which the pipeline may run |
| Repository | With its owner, as on the platform |
| Branch, Environment, Event, Workflow | Optional. `*` stands for any text without a slash, `**` for any text |
| Limit to | Gives only a part of the account's scope |
| Token lifetime | In minutes |

Without a branch or environment, everybody who can push any branch of the repository gets this access.

A rule does not apply to pull requests or merge requests unless **Event** contains their event exactly, such as `pull_request`. Whoever opens a pull request decides what it runs, so always use **Limit to** in such a rule.

### GitHub Actions

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    permissions:
      id-token: write
    env:
      JENKINS_URL: https://jenkins.example.com   # as in Manage Jenkins » System
    steps:
      - run: |
          ID_TOKEN=$(curl -sSf -H "Authorization: Bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
            "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=$JENKINS_URL/" | jq -r .value)
          TOKEN=$(curl -sSf -H 'Content-Type: application/json' \
            -d "{\"account\":\"team-payments/deployer\",\"id_token\":\"$ID_TOKEN\"}" \
            "$JENKINS_URL/service-accounts/exchange" | jq -r .token)
          echo "::add-mask::$TOKEN"
          curl -sSf -X POST -H "Authorization: Bearer $TOKEN" \
            "$JENKINS_URL/job/team-payments/job/deploy/build"
```

### GitLab CI

```yaml
deploy:
  id_tokens:
    JENKINS_ID_TOKEN:
      aud: https://jenkins.example.com/
  script:
    - |
      TOKEN=$(curl -sSf -H 'Content-Type: application/json' \
        -d "{\"account\":\"team-payments/deployer\",\"id_token\":\"$JENKINS_ID_TOKEN\"}" \
        "https://jenkins.example.com/service-accounts/exchange" | jq -r .token)
      curl -sSf -X POST -H "Authorization: Bearer $TOKEN" \
        "https://jenkins.example.com/job/team-payments/job/deploy/build"
```

### Use a token

Send it as `Authorization: Bearer <token>`, or as the password together with the id of the account. No crumb is needed. The Jenkins CLI accepts the id and the token with `-auth`.

### When an exchange is refused

The pipeline sees only `no matching rule`, so that nobody can find out which accounts exist. Open **Exchange history** on the page of the account to see the run and the reason for each rule. After you have changed a rule, **Re-test** the entry. The **Rule tester** also accepts an identity token, even an expired one.

### Turn an account off

**Disable** takes effect at once, including for requests in progress. Static tokens work again after **Enable**; exchanged tokens do not, and pipelines have to exchange again. Revoking a static token, changing a rule or reducing the scope also takes effect at once.

## For administrators

1. Set the **Jenkins URL** in *Manage Jenkins » System*. Pipelines must request identity tokens for exactly this audience, including the final slash.
2. Open *Manage Jenkins » Workload Identity Providers* and add GitHub Actions, GitLab.com or the issuer of your own GitLab. Jenkins must be able to reach it over HTTPS to obtain its signing keys.
3. Set the maximum lifetime of exchanged tokens.

*Manage Jenkins » Service Accounts* lists all accounts with their scope and last use, and can create one from a user who now serves as a bot. The user is not changed: delete its tokens afterwards.

Accounts, rules and providers can be managed with the Configuration as Code plugin under `unclassified.serviceAccounts` and `unclassified.workloadIdentityProviders`. Static tokens cannot, and are never exported.

## Warnings

### Repository names that are registered again

Rules identify a repository by name. If an organization or repository is deleted or renamed, somebody else may register the name and match your rule. Delete rules together with the repository. If you select several providers in one rule, make sure that the same people control the repository on each of them.

### `workflow_run` and `issue_comment` on GitHub

These workflows run with the identity of the **default branch**, even if a pull request or a comment by an outsider triggered them. Jenkins cannot tell. Do not check out or run code of the pull request in such a workflow if a rule accepts it. Set **Event** to `push` or **Workflow** to one file to exclude them.

### Child pipelines on GitLab

The token of a child pipeline does not reveal whether its parent belongs to a merge request. Jenkins therefore treats **every** child pipeline as one of a merge request. Exchange the token in the parent pipeline, or add a rule with the event `pull_request` and a narrow **Limit to**.

### Separate accounts for pull requests and deployment

**Limit to** also applies to builds that run as the triggering identity, but a plugin that determines the identity of a build in its own way can give it the whole scope of the account. Use one account for pull requests and another for deployment.

### Builds that run as the service account

By default builds run as `SYSTEM`, and nothing changes. If you use a plugin such as Authorize Project to run builds as the user who triggered them, a build started by a service account waits in the queue with the message that the account lacks permission to run on the agent: service accounts have no permissions on agents. Configure another identity for these jobs.

### Security realms that replace the filter chain

A few security realms install their own chain of request filters. If a realm does not accept API tokens of users in the usual way, it will not accept tokens of service accounts either. Without any security realm, tokens are not examined at all, because everybody has full access.

### Addresses through views of parent folders

Service accounts can use the direct address of an item, `/job/a/job/b/`. An address through a view of a folder outside their scope, such as `/view/all/job/a/job/b/`, gives 404.

### Downgrading

An older Jenkins rejects all tokens of service accounts and ignores the directory `serviceAccounts`. The user records of the accounts remain and look like ordinary users without a password; nobody can log in with them unless the security realm knows a user of that name. Delete them if you do not intend to upgrade again.
