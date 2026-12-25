# Contract: Job Configuration

Hooks are part of `config.xml` and work with `get-job`, `update-job`, `create-job`, `POST config.xml` and tools built on them, such as Job DSL's raw XML block.

```xml
<properties>
  <jenkins.webhooks.WebhookJobProperty>
    <hooks>
      <jenkins.webhooks.Webhook>
        <id>Zk3…</id>
        <name>GitHub</name>
        <preset>GITHUB</preset>
        <secret>{AQAAABAAAA…}</secret>
        <events><string>push</string></events>
        <refPattern>refs/heads/main</refPattern>
        <mappings>
          <jenkins.webhooks.ParameterMapping>
            <parameter>BRANCH</parameter>
            <path>$.ref</path>
          </jenkins.webhooks.ParameterMapping>
        </mappings>
        <alsoStart><string>folder/svc-billing</string></alsoStart>
        <callbackUrl>{AQAAABAAAA…}</callbackUrl>
        <allowedCallbackHosts><string>deploy.example</string></allowedCallbackHosts>
        <enabled>true</enabled>
        <ownerId>alice</ownerId>
        <createdBy>alice</createdBy>
        <createdAt>1798207200000</createdAt>
        <editedBy>bob</editedBy>
        <editedAt>1798210800000</editedAt>
      </jenkins.webhooks.Webhook>
    </hooks>
  </jenkins.webhooks.WebhookJobProperty>
</properties>
```

Users without Item/Configure see `********` for encrypted values, as for other secrets.

## Submission rules

Each submitted hook is compared with the current hook of the same ID on the same job. "Administrator" includes `SYSTEM`.

| Submitted hook | Result |
|---|---|
| Same as current | Kept exactly, whoever submits it |
| Changed | Treated as an edit: Build on all target jobs required, except for disabling or removing also-start jobs |
| New, ID unknown to the controller or absent | Treated as a creation; an absent or malformed ID is generated |
| ID belongs to another job | New ID and secret, disabled, owned by the submitter |
| Current hook missing from the submission | Deleted with its history |

| Field | Rule |
|---|---|
| `ownerId` | Kept if it is the current owner. Otherwise the submitter, unless an administrator submits. Naming oneself counts as taking ownership |
| `createdBy`, `createdAt`, `editedBy`, `editedAt` | Ignored unless an administrator submits; set by the system |
| `secret` | Current value unchanged; a different valid value counts as replacing the secret; a missing, redacted or invalid value keeps the current one |
| `preset` | A change is refused |
| Any invalid value, or more than 20 hooks | The whole submission is refused |

- A refused submission leaves the job, in memory and on disk, unchanged.
- A new hook without a usable secret gets a generated one and is disabled, because nobody has seen that secret. A job owner regenerates it, then enables the hook.
- A submission with a missing `ownerId` for an existing hook keeps the owner.
- These rules also apply while the feature is switched off.

## Other routes

| Route | Behaviour |
|---|---|
| Normal configuration form | Never changes hooks |
| Copy | Every hook gets a new ID and secret, belongs to the copier and is disabled |
| Rename or move | Hook URLs stay valid, history moves along, and **Also start** entries elsewhere follow |
| Pipeline `properties` step | Cannot define hooks |
| Multibranch branch jobs | Cannot have hooks |
