# Gmail → Jira sync

The `gmail_jira_sync.yml` workflow runs as a reusable job inside `tracker_cron.yml` whenever the existing cron-job.org schedule dispatches the job tracker (every 30 minutes). Both run on GitHub-hosted runners, so this PC does not need to stay on. There is no second Gmail schedule. A Gmail-only manual run is also available in the repository's **Actions** tab.

For this repository, setup has already been completed and the first backfill has run. The active `GMAIL_REFRESH_TOKEN` is isolated to a dedicated job-search Gmail mailbox (`oleg.kryvokobylskyi@gmail.com`) fed by selective forwarding filters from the primary mailbox (with global forwarding kept disabled and OAuth access revoked on the primary mailbox). Repository Actions secrets live in GitHub, not on a particular computer. A new workstation or agent does not need the OAuth JSON file or Jira token to use the existing automation; run the credential setup below only for a new repository or credential rotation.

## What it does

- Reads recent incoming Gmail messages that match application, interview, assessment, offer, or rejection wording, as well as DOU application confirmations, LinkedIn Easy Apply receipts (`your application was sent`) and verified LinkedIn InMail / recruiter message notifications (including replies in LinkedIn email threads). DOU confirmations are queried directly from `dou.ua` and accepted only when the message contains a clear application-receipt phrase; this handles DOU Promotions/`List-Id` metadata without importing DOU Daily/newsletters. LinkedIn notifications from `messages-noreply@linkedin.com` and `messaging-digest-noreply@linkedin.com` must name a person (`via LinkedIn`) or explicitly reference a direct message, InMail, or unread message. Explicit application receipts are searched separately so Gmail's Promotions category does not hide them; only bodies that clearly confirm receipt bypass that category. Ordinary promotional messages, Social, Spam/Trash, mailing-list messages, LinkedIn `Sponsored` InMail ads, hiring-trends/feed digests, collaborative-article prompts, and social network noise remain ignored.
- Adds an English Jira comment with the event, date, status rationale, and a direct link to the Gmail thread.
- Attaches a PDF export of the email headers and visible message body so a reviewer can open the evidence even without Gmail access.
- Moves a matched application card to `Applied / Waiting`, `Screening`, `Interview`, `Assessment`, `Offer`, or `Rejected` when the email clearly supports that status.
- For LinkedIn Easy Apply receipts, uses the employer named in a `your application was sent to ...` subject before looking for company names in the job description or existing Jira cards. This keeps words such as programming languages from redirecting a new application to an unrelated card.
- For other application emails, it can identify an employer from a standalone recruiting-team signature line such as `HR Team <Company>`. A team mentioned in ordinary message text is not treated as the employer; uncertain company names remain available for manual review.
- If an application subject explicitly names the employer, that name takes priority over incidental company-like words already present in the email body or Jira issues.
- Creates a separate Jira task (`linkedin-message` label) for each LinkedIn InMail, recruiter message, or sent reply. LinkedIn messages are never attached to application cards or combined by Gmail thread, company, or role; exact Gmail message IDs prevent duplicates on retry. Other employer emails are matched to an existing role only when the match is safe. An exact normalized company-and-role summary reuses an existing application task, including a review card with the generated date suffix, even when fuzzy scoring ties across duplicate cards; ties between genuinely different roles remain marked for manual review. Generic words such as “Candidates” are not treated as employers, and a Gmail thread can match only a card for the same identified employer. Unmatched cards carry the `email-needs-review` label and state what could not be identified.
- When `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are set, sends a Telegram alert once per newly recorded LinkedIn InMail / recruiter message (within the last `LINKEDIN_TELEGRAM_MAX_AGE_DAYS`, default 7 days).
- Reports only aggregate counts for manual review. Email subjects, bodies, IDs, bot tokens, and secrets are not written to GitHub logs or repository files.

Direct Telegram bot chats outside email notifications remain manual. Continue moving Telegram-only job conversations manually.

## Jira issue and Kanban lifecycle

The workflow writes Jira `Task` issues to project `JA`. It does not create the Jira project, board, workflow, or board columns. The Jira board displays whatever columns are mapped to the project's statuses in Jira settings.

For application emails that match an existing employer and role safely, the workflow adds a comment with the event, date, status rationale, and a Gmail link that finds the email by its `Message-ID` header, then attaches a PDF export of the email. When the message clearly indicates a new stage, the issue status can move to `Applied / Waiting`, `Screening`, `Interview`, `Assessment`, `Offer`, or `Rejected`. Known statuses do not move backward; `Rejected` can replace any earlier stage. `Interview` and `Assessment` are treated as the same progression rank.

Messages that become new issues use Jira issue type `Task`. Summaries include the employer and role when known; descriptions include the email event, received date, and evidence link. The sync uses these labels to distinguish review paths:

- `linkedin-message`: one task per LinkedIn InMail, recruiter message, or sent reply.
- `djinni-message`: a task created from a Djinni recruiter message when no safe existing card is matched.
- `email-needs-review`: employer or role information was not reliable enough for automatic matching.

The automation deduplicates updates using Gmail message IDs and checks Jira comments and evidence filenames before retrying. It also reuses an existing task when the normalized employer and role exactly match, preventing a fuzzy-score tie among duplicate cards from creating another copy. Review `email-needs-review` issues manually in Jira project `JA`; do not treat their inferred employer or role as confirmed.

The first run scans up to the previous 365 days so it can backfill recent application history. Later runs use a private Actions-cache timestamp cursor with a one-day overlap, and Jira comments plus message-specific PDF filenames are checked before writing so retries do not duplicate the same update. The cached state contains only the last-run timestamp, not Gmail message IDs or message content.

## One-time credentials setup

The workflow needs read-only Gmail access and a Jira API token. Do not paste either token into chat or commit credentials to the repository.

1. In Google Cloud, use [Personal mode setup](https://support.google.com/cloud/answer/15544987) (direct onboarding page: `https://console.cloud.google.com/auth/overview/personal`) under the **same** Google account that owns the target mailbox (Personal mode clients reject any other account with `client_user_mismatch`, whereas the legacy *Create credentials* wizard creates a 7-day-expiring External/Testing app). Enable the **Gmail API** on that Personal mode project, choose **Desktop app**, and download its client JSON before closing the dialog.
2. Create a **classic** Atlassian API token for `pegasovich.atlassian.net` at [Atlassian API tokens](https://id.atlassian.com/manage-profile/security/api-tokens) (choose **Create API token**, not *with scopes*, because `configure_github_secrets.py` and `gmail_jira_sync.py` call `https://pegasovich.atlassian.net/rest/api/3/...` directly rather than `api.atlassian.com/ex/jira/{cloudId}`).
3. Authenticate GitHub CLI with repository access. From PowerShell, run `gh auth login -h github.com`; then confirm with `gh auth status`.
4. From the repository folder, run:

   ```powershell
   python configure_github_secrets.py --google-client-file "C:\path\to\client_secret.json"
   ```

   The helper asks for the Jira API token with hidden input, opens Google's Gmail read-only consent page, validates both connections, and saves the credentials directly as repository Actions secrets. It does not print the secret values.

The helper creates these repository secrets: `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN`, `JIRA_EMAIL`, and `JIRA_API_TOKEN`.

   To rotate only the Gmail OAuth credentials (for example when switching to a dedicated forwarding mailbox without re-entering an existing Jira token), add `--gmail-only` and `--gmail-email`:

   ```powershell
   python configure_github_secrets.py --google-client-file "C:\path\to\client_secret.json" --gmail-email you-jobs@gmail.com --gmail-only
   ```

## Start and backfill

After secrets are saved, the next cron-job.org dispatch will run Gmail sync automatically. To start it immediately without waiting, open **Actions → Gmail to Jira application sync → Run workflow**. The default first-run lookback is 365 days. To rescan a different period, set `force_lookback_days` to the desired number; duplicates are skipped when Jira already contains the same message ID or proof filename.

The 30-minute cadence is owned by the existing cron-job.org job, which dispatches `tracker_cron.yml`; the Gmail workflow itself has no schedule, so it cannot create duplicate timer runs. The Gmail and Jira API requests run only on GitHub-hosted runners.

## Implementation notes

- Gmail OAuth requests only `https://www.googleapis.com/auth/gmail.readonly`; the script never marks messages read, labels them, archives them, or sends mail.
- When reading a dedicated mailbox fed by Gmail filter forwarding, incoming `From:` headers are preserved so LinkedIn/Djinni/DOU/ATS classification continues to work; outgoing replies sent from the primary mailbox (such as LinkedIn `reply_sent`) are not forwarded unless sent from or BCC'd to the dedicated mailbox.
- Jira REST access is limited by the rights of the Atlassian account represented by the API token; the workflow writes only to project `JA`.
- Evidence PDFs are generated from the message headers and visible body. They are exports, not screenshots of the Gmail interface. The PDF also includes the direct Gmail thread link.
- Google documents the Gmail API message-list query and `gmail.readonly` scope in its [Gmail API reference](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/list). Google's [Personal mode setup](https://support.google.com/cloud/answer/15544987) is intended for a single-account app; its refresh tokens do not have the seven-day testing-mode expiry.
