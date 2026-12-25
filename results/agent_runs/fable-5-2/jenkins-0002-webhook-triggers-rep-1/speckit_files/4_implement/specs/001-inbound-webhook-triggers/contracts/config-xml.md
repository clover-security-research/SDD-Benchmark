# Contract: Hooks in job configuration (`config.xml`)

Hooks are exported and imported with the job configuration (FR-008) as one job property.
Channels: `GET`/`POST job/<name>/config.xml`, `createItem` with an XML body, CLI `get-job`,
`update-job`, `create-job`, `copy-job` and the copy option of the *New Item* page.

## Format

```xml
<properties>
  <jenkins.webhook.WebhookJobProperty>
    <hooks>
      <jenkins.webhook.Webhook>
        <id>3f0c…32 hex…</id>
        <name>github-main</name>
        <preset>GITHUB</preset>
        <secret>{AQAAABAAAA…}</secret>
        <ownerId>alice</ownerId>
        <enabled>true</enabled>
        <events><string>push</string></events>
        <refPattern>refs/heads/main</refPattern>
        <mappings>
          <jenkins.webhook.ParameterMapping><parameter>BRANCH</parameter><path>$.ref</path></jenkins.webhook.ParameterMapping>
        </mappings>
        <allowedUrlParameters><string>ENV</string></allowedUrlParameters>
        <alsoStart>
          <jenkins.webhook.AlsoStartEntry><job>services/api</job></jenkins.webhook.AlsoStartEntry>
        </alsoStart>
        <callbackUrl>https://portal.example.com/hooks/jenkins</callbackUrl>
      </jenkins.webhook.Webhook>
    </hooks>
  </jenkins.webhook.WebhookJobProperty>
</properties>
```

## Export rules

- `<secret>` is the encrypted `Secret` for readers with Item/Configure and is redacted for
  readers with only Item/ExtendedRead (existing behaviour for secrets).
- An also-start job the reader may not read is written as `<job>hidden:<token></job>`.
- The hook's audit history, delivery history and time of secret regeneration are not exported.

## Import rules

The importing user needs Item/Configure (update) or Item/Create (create/copy), as today. For
each hook in the XML:

| Situation | Result |
|---|---|
| Unchanged hook of this job | kept as is; no checks |
| Changed hook of this job | treated as an edit by the importing user: all field rules apply; needs the importer's Item/Build on every also-start job; recorded as `edited` |
| `<ownerId>` differs from the stored owner | ignored (stored owner kept), unless the importer has Overall/Administer and the named user exists |
| `<secret>` differs from the stored secret | GitLab preset and ≥ 16 characters: accepted, recorded as `secret regenerated`; otherwise refused |
| Hook with an ID unknown to this controller | created; owner = importing user (administrators may name an existing user); `<id>` must be 32 lowercase hex characters; if `<secret>` is missing, shorter than 16 characters or cannot be decrypted on this controller the hook is created without a secret and must have its secret regenerated before use |
| Hook identical to a hook of another job (job copy) | created with a new ID, without a secret (regenerate before use), owner = copying user; also-start entries the copying user may not build are removed |
| Hook with an ID used by another job, different content | refused |
| `hidden:<token>` that matches the stored entry | stored entry kept |
| `hidden:<token>` that matches nothing | refused |
| Hook of this job missing from the XML | deleted with its history |
| More than 20 hooks, or any invalid field | refused |

"Refused" fails the whole import with an error message and leaves every hook of the job as it
was. Messages about also-start entries do not distinguish missing jobs from missing permission.
Hooks in a newly imported or copied job start nothing until the operation has completed
successfully.
