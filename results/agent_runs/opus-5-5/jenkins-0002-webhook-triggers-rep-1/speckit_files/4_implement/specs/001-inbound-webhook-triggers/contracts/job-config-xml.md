# Contract: Job Configuration (`config.xml`) and Configuration-as-Code

**Class**: `jenkins.webhooks.WebhooksJobProperty`
**Requirements**: FR-010, FR-043, FR-044, US6-5, US9-4, US9-5

## XML shape

```xml
<project>
  …
  <properties>
    <jenkins.webhooks.WebhooksJobProperty>
      <hooks>
        <jenkins.webhooks.Hook>
          <id>Q2x2bHZsZXItaG9vay1pZC0x</id>
          <name>github</name>
          <preset>GITHUB</preset>
          <secret>{AQAAABAAAAAw…}</secret>
          <events><string>push</string><string>pull_request</string></events>
          <refPattern>refs/heads/main</refPattern>
          <mappings>
            <jenkins.webhooks.ParameterMapping><parameter>BRANCH</parameter><path>$.ref</path></jenkins.webhooks.ParameterMapping>
          </mappings>
          <alsoStart><string>svc-billing</string></alsoStart>
          <callbackUrl/>
          <allowedCallbackPrefixes/>
          <enabled>true</enabled>
          <owner>alice</owner>
          <created><time>1765584000000</time><userId>alice</userId></created>
          <lastEdited><time>1765584000000</time><userId>alice</userId></lastEdited>
          <history>…</history>
          <seal>3q2+7w…</seal>
        </jenkins.webhooks.Hook>
      </hooks>
    </jenkins.webhooks.WebhooksJobProperty>
  </properties>
</project>
```

- `secret` is always written encrypted. A plaintext secret in a submission is accepted (and encrypted on save)
  only as an ownership-relevant change, i.e. under the rules below.
- Users with Item/ExtendedRead but not Item/Configure see `********` for `secret` (existing
  `ExtendedReadSecretRedaction`).

## Submission rules (POST `config.xml`, `update-job`, `create-job`, `createItem` with XML, Job DSL, JCasC)

| Submitter | Hook unchanged (valid seal) | Hook added or ownership-relevant field / owner changed (seal invalid or missing) |
|---|---|---|
| `SYSTEM` (startup configuration, JCasC at boot) | kept | kept as submitted, resealed |
| Overall/Administer | kept | kept as submitted (owner honored), resealed, history `edited` |
| Anyone else | kept | owner := submitter, resealed, history `edited … ownership moved`; submitter must hold Item/Build on every also-start job (else the whole submission fails naming the job) and on the hook's job (else the hook is saved **disabled** with history `DISABLED_BY_SUBMISSION` and a page warning) |

Additional validation for every submission: ≤ 20 hooks, ≤ 50 also-start entries, unique names, valid preset,
parseable paths, hook IDs unique instance-wide (a colliding or missing ID is replaced with a fresh ID and a fresh
secret, owner := submitter, `enabled=false`).

## Copy (FR-044)

`ItemListener.onCopied`: every hook in the copy gets a new `id`, new `secret`, `owner` = copying user,
`enabled=false`, history reset to `created (copied from <source job>)`.

## Configuration-as-Code

- Global settings: `unclassified: webhooks: {workerCount, historySize, rejectedHistorySize,
  callbackTimeoutSeconds, allowPrivateCallbackDestinations}` via `@Symbol("webhooks")` on
  `WebhookGlobalConfiguration`.
- Job hooks via Job DSL / `jobs:` follow the XML submission rules above.
