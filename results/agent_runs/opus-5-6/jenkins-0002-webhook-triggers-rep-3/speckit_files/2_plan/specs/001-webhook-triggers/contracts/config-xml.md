# Contract: Hooks in `config.xml`

```xml
<properties>
  <jenkins.webhooks.WebhookProperty>
    <hooks>
      <webhook>
        <id>00112233445566778899aabbccddeeff</id>
        <name>monorepo</name>
        <preset>GITHUB</preset>
        <enabled>true</enabled>
        <events><string>push</string></events>
        <refPattern>refs/heads/main</refPattern>
        <mappings>
          <mapping><parameter>BRANCH</parameter><path>$.ref</path></mapping>
        </mappings>
        <alsoStart>
          <job>team/svc-billing</job>
          <hiddenJob>9f2c…</hiddenJob>
        </alsoStart>
        <callbackUrl>https://portal.example/result</callbackUrl>
        <owner>alice</owner>
        <createdBy>alice</createdBy><createdAt>1798243200000</createdAt>
        <lastEditedBy>bob</lastEditedBy><lastEditedAt>1798329600000</lastEditedAt>
      </webhook>
    </hooks>
  </jenkins.webhooks.WebhookProperty>
</properties>
```

The secret is never exported. `hiddenJob` stands for a job the exporting user cannot read. It is valid only when submitted for the same existing hook.

## Rules for submissions

They apply to `POST config.xml`, `update-job`, `createItem`, `create-job` and tools that use the same methods.

| Submitted | Result |
|---|---|
| Hook with an ID this job already has, no changed fields | Kept as it is, with no checks |
| Same, only `enabled` changed to `false` | Needs Item/Configure |
| Same, any other change | Needs Item/Configure and build authority over the submitted form, and must pass all field rules |
| Existing hook missing from the submission | Deleted with its history. Needs Item/Configure |
| New hook | Same checks as creating on the page. Keeps its ID if well formed and unused, or else gets a new one |
| `owner` | Ignored, unless the submitter has Overall/Administer and names an existing user |
| `createdBy`, `createdAt`, `lastEditedBy`, `lastEditedAt` | Ignored |
| `<secret>` | Accepted for GitLab hooks (at least 16 characters), then stored separately. Refused for other presets |
| New hook without a secret | Saved disabled, until a secret is generated on its page |
| More than 20 hooks, two hook properties, or a repeated ID | Refused |

If any hook fails, the whole submission is refused and the job stays as it was. The error names the hook and the rule. For **also start** problems it does not say which job, or whether that job exists.
