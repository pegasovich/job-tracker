# QA Skills Atlas

This local web page groups requirements from vacancy descriptions into an interactive, source-linked 3D knowledge graph. It runs without a third-party JavaScript library and keeps the generated vacancy dataset out of Git.

## Open the page

From the repository root, run:

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory knowledge-base
```

Then open `http://127.0.0.1:8765/`. Binding to `127.0.0.1` keeps the server on this computer. The page reads `data/graph.json`; use **Загрузить базу** to open a local graph JSON if the default file is absent. Drag the graph to rotate it, use the mouse wheel, **+ / −** buttons, or the zoom slider to set a scale from 55% to 500%; focus the slider and press the arrow keys for precise 1% adjustments. Press **⛶** (or `F`) to expand the graph panel to full screen (`Esc` to exit), and choose **Все навыки** in the left panel to clear a category filter. The layout and 3D projection automatically scale to fill wide and high-resolution monitors. After cloning or pulling the public repository on another computer, this tracked graph loads automatically. If you open `index.html` directly as a file, use **Загрузить базу** and select `knowledge-base/data/graph.json`.

## Build and sync the graph

### Automated Jira + Telegram/Archive sync

`main.py` automatically archives full delivered job descriptions locally into `knowledge-base/data/job_descriptions.db` (outside `jobs_seen.db`, ignored by Git) so expired postings retain requirement evidence. In GitHub Actions, `.github/workflows/tracker_cron.yml` caches `job_descriptions.db` via `actions/cache` and runs `sync-knowledge-base` after `gmail-jira-sync` and `track-jobs` to update `knowledge-base/data/graph.json` automatically whenever Jira cards and matching vacancy descriptions change (using `--use-gemini` automatically if repository secret `GEMINI_API_KEY` is configured). Base-branch Actions caches in this public repository are readable by pull request workflows, so the archive must contain public vacancy text only; never cache credentials, email evidence, or private Telegram messages ([GitHub cache security guidance](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching)). The graph builder removes Gmail thread URLs and Gmail message-ID markers from every public string before writing the graph.

A Jira card is linked to a vacancy by a public URL in the card that the tracker already knows. Otherwise the sync compares the company and role with vacancies the tracker has seen, and if nothing matches it uses the card's own URL. Company names are compared by whole words, so `ICE` does not match `Services`. If only part of the name matches, the role must be close as well.

You can also import and cache Telegram Desktop JSON exports (`result.json`) and run the sync locally:

```powershell
# Import a Telegram Desktop export, pull JA cards via Jira API, extract skills, and build graph.json
python knowledge-base/sync_vacancies.py --telegram-export path/to/result.json

# Optional: use Gemini API with the canonical normalization prompt (falls back to rule-based extraction)
$env:GEMINI_API_KEY="your-key"
python knowledge-base/sync_vacancies.py --use-gemini --fetch-missing

# Optional: politely backfill existing <=2-requirement LinkedIn entries or print missing JA-* keys
python knowledge-base/sync_vacancies.py --backfill-graph --fetch-missing --fetch-linkedin --report-missing
```

The scheduled cloud run also reads LinkedIn postings linked to Jira cards, up to 4 per run. Pages that return no text are retried once a day and skipped after 5 failures. The sync removes vacancies with at most 2 requirements whose Jira cards name another employer.

With `--post-descriptions`, which the cloud run uses, the full archived posting is copied into each linked Jira card as a comment, once per vacancy and up to 20 per run. The comment says so when the vacancy was matched by name instead of by a link in the card.

Set `JIRA_EMAIL` and `JIRA_API_TOKEN` (same credentials as `gmail_jira_sync.py`), or pass `--jira-json path/to/issues.json` to run completely offline. Extracted requirements are cached in `knowledge-base/data/job_descriptions.db` by content hash so re-runs stay fast.

### Manual build from `vacancies.json`

Put a reviewed, privacy-safe `vacancies.json` at `knowledge-base/data/vacancies.json`. The input contains public posting URLs, source title/company, optional Jira keys/links, and requirement evidence paraphrased from the posting. Do not copy Gmail IDs, email bodies, credentials, or unrelated Telegram messages into this file.

Each vacancy has this shape:

```json
{
  "id": "company-role",
  "jiraKey": "JA-123",
  "jiraUrl": "https://example.atlassian.net/browse/JA-123",
  "jiraRefs": [
    {"key": "JA-123", "url": "https://example.atlassian.net/browse/JA-123"},
    {"key": "JA-124", "url": "https://example.atlassian.net/browse/JA-124"}
  ],
  "company": "Example",
  "title": "QA Engineer",
  "url": "https://example.com/jobs/123",
  "sourceLinks": [
    {"url": "https://example.com/jobs/123", "label": "Company site"},
    {"url": "https://jobs.example.com/123", "label": "Job board"}
  ],
  "dedupeKey": "example-qa-engineer-123",
  "location": "Remote",
  "roleType": "QA Automation",
  "sourceType": "Company site",
  "requirements": [
    {
      "id": "rest-api",
      "name": "REST API",
      "category": "api_data",
      "level": "required",
      "evidence": "The posting asks for hands-on REST API testing."
    }
  ]
}
```

`level` is `required`, `preferred`, or `mentioned`. Use `mentioned` when the ad lists a technology but does not state its priority. Repeated canonical URLs are merged before frequency counts are calculated. Set `dedupeKey` only when separate public links are confirmed cross-posts of the same vacancy; their links and Jira references are retained on one source node. Do not merge roles just because the company or title is similar. Then run:

```powershell
python knowledge-base/build_graph.py
```

The result is `knowledge-base/data/graph.json`. The public repository tracks this generated snapshot for the user's cross-device access; it contains summarized vacancy requirements, public source URLs, and Jira references. Keep `vacancies.json` ignored. Since the graph may reveal job-search history, review any refreshed snapshot before publishing it. Requirements stay linked to public job postings, and the graph counts each canonical posting once, including verified cross-posts grouped with `dedupeKey`.

## Current data coverage

The private graph is a working snapshot, not a complete export of every Jira application. Some older cards do not have a matching posting in the Telegram history available for this snapshot, and some source pages have expired. The local graph shows its coverage note; keep that note accurate when refreshing the private data.
