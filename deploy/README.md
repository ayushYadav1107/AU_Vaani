# Put it online

[← Main README](../README.md) · [Configuration](../docs/guide/configuration.md) · [Run it locally](../docs/guide/reproduce.md)

| Where | Cost | Good for | State |
|---|---|---|---|
| Your laptop | Free | Development, and a backup on the day | Tested |
| **Render** | Free | A public link | Running at [au-vaani.onrender.com](https://au-vaani.onrender.com) |
| AWS | About USD 0.40 a day | Teams with an AWS account | Template checked, never deployed |

The microphone works only on `localhost` or an `https://` address. Both options below provide one.

## Render, free

```mermaid
flowchart LR
  gh[GitHub] -->|every push to main| b[Render builds<br/>Python and web app]
  b --> s[One web service<br/>with HTTPS]
  v([Visitor]) --> s
  s -.->|optional| llm[LLM provider]
  classDef main fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  class s main
```

1. Push the repository to GitHub.
2. On [render.com](https://render.com), sign in with GitHub and choose **New**, then **Blueprint**. Pick the repository and press **Apply**. [`render.yaml`](../render.yaml) holds all the settings.
3. Wait for the first build. If it stops at the web app, check that the log shows Node.js 22.12 or newer.
4. Open the address with `/api/health` added. It should show `"ok": true`.
5. Optional: under **Environment**, add `LLM_PROVIDER` and the provider's key.

**What to expect from the free plan**

- It sleeps after 15 quiet minutes, and the next visit takes about a minute.
- Call records are lost at every restart. [Why, and what would change that](../docs/guide/data-storage.md#should-it-move-to-another-database).

> [!TIP]
> After a quiet period, open the link once to wake it up. **Run sample calls** on the dashboard fills it with data.

## AWS, only with a team account

[`template.yaml`](template.yaml) starts one small server in Mumbai (`ap-south-1`) behind CloudFront, following the rules of the AUreka sandbox.

```mermaid
flowchart LR
  v([Visitor]) -->|HTTPS| cf[CloudFront]
  cf -->|port 8000,<br/>CloudFront only| ec2[t3.micro<br/>AU Vaani]
  ec2 -.->|optional,<br/>server role, no keys| br[Amazon Bedrock]
  gh[GitHub] -->|git pull at start| ec2
  classDef main fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  class ec2 main
```

In AWS CloudShell, or after `aws sso login`:

```bash
git clone https://github.com/ayushYadav1107/AU_Vaani.git && cd AU_Vaani
bash deploy/deploy.sh "Your name"            # rules only
bash deploy/deploy.sh "Your name" bedrock    # with the Bedrock fallback
```

It takes 5 to 10 minutes, plus 2 to 3 for the first start. The `Url` in the output is your link.

| Question | Answer |
|---|---|
| Who can reach the server? | Only CloudFront. There is no SSH; use Session Manager |
| What may it do? | Call Bedrock, nothing else. No IAM users or access keys |
| How do I update it? | Reboot the instance: `aws ec2 reboot-instances --instance-ids <InstanceId>` |
| What must I avoid? | Stopping and starting it. Its address would change and CloudFront would lose it |
| How do I remove it? | `aws cloudformation delete-stack --stack-name au-vaani --region ap-south-1` |

> [!WARNING]
> The stack costs money until you delete it.
