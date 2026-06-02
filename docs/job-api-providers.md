# Job search APIs (free & freemium)

AgenticJobHunt uses a pluggable `JobProvider` protocol. **Default market:** `JOB_MARKET=india` (India-focused providers). Mock jobs off unless `ENABLE_MOCK_JOBS=true`.

Per-candidate **job keywords** and **location** are set on the Jobs page and stored on the candidate record.

## India market (`JOB_MARKET=india`) — default

| Provider | API key? | Coverage | Notes |
|----------|----------|----------|--------|
| **meetfrank_india** | No | Global + India filter | `country=india` on MeetFrank AI API |
| **adzuna_india** | Yes | India (`/jobs/in/`) | [developer.adzuna.com](https://developer.adzuna.com/) — ~5k free req/mo |
| **jsearch_india** | Yes (RapidAPI) | India via query + `country=in` | Google Jobs / Indeed aggregate |
| **serpapi_india** | Yes | Google Jobs via google.co.in | `SERPAPI_KEY`, `gl=in` |

Naukri has **no official free API**; use Adzuna IN or SerpAPI Google Jobs IN for legal structured access.

## Global market (`JOB_MARKET=global`)

| Provider | API key? | Free tier (typical) | Coverage | Docs |
|----------|----------|---------------------|----------|------|
| **Remotive** | No | Public JSON API (rate limits apply) | Remote tech | [remotive.com/remote-jobs/api](https://remotive.com/remote-jobs/api) |
| **Remote OK** | No | Public `GET /api` | Remote | [remoteok.com/api](https://remoteok.com/api) |
| **Arbeitnow** | No | Public job board API | EU + remote | [arbeitnow.com/api/job-board-api](https://arbeitnow.com/api/job-board-api) |
| **MeetFrank** | No* | AI/agent jobs API | Global | [meetfrank.com/ai-api](https://meetfrank.com/ai-api) |
| **Adzuna** | Yes (`ADZUNA_APP_ID`, `ADZUNA_APP_KEY`) | ~5,000 req/month | US, UK, EU, … | [developer.adzuna.com](https://developer.adzuna.com/overview) |
| **JobDataLake** | Yes (`JOBDATALAKE_API_KEY`) | 1,000 credits on signup | 1M+ enriched jobs | [jobdatalake.com/docs](https://www.jobdatalake.com/docs) |
| **SerpAPI** | Yes (`SERPAPI_KEY`) | 100 searches/month | Google Jobs aggregate | [serpapi.com/google-jobs-api](https://serpapi.com/google-jobs-api) |
| **JSearch** | Yes (`JSEARCH_API_KEY` = RapidAPI key) | RapidAPI free plan (limited) | Indeed, LinkedIn, etc. via aggregator | [RapidAPI JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) |
| **Mock** | No | Unlimited (fake data) | Demo only | `ENABLE_MOCK_JOBS=true` |

\* MeetFrank documents a public AI API; check their terms for production use.

### Env vars

```bash
# Optional — enable fake example.com jobs for demos
ENABLE_MOCK_JOBS=false

# Adzuna (free developer account)
ADZUNA_APP_ID=
ADZUNA_APP_KEY=
ADZUNA_COUNTRY=us   # gb, de, in, etc.

JOBDATALAKE_API_KEY=
SERPAPI_KEY=
JSEARCH_API_KEY=    # RapidAPI key
```

Restart uvicorn after changing `.env`.

---

## Other free / freemium APIs (not wired yet)

Good candidates for v3. Always verify current terms and limits on the vendor site.

| API | Free tier | Notes |
|-----|-----------|--------|
| **USAJobs** | Free with API key | US federal jobs; [developer.usajobs.gov](https://developer.usajobs.gov/) |
| **Reed.co.uk** | Free key (UK) | UK-focused board |
| **Careerjet** | Affiliate / API key | Multi-country aggregator |
| **Jooble** | Partner API | Aggregator; partnership required |
| **GitHub Jobs** | — | **Shut down** (do not use) |
| **LinkedIn Jobs** | No public free API | Scraping ToS risk; use aggregators (JSearch, Coresignal, etc.) |
| **Indeed** | No official free API | Use SerpAPI Google Jobs or JSearch |
| **Glassdoor** | No free API | Paid / scrape-only |
| **TheirStack** | ~200 credits/month free | Multi-source B2B; [theirstack.com](https://theirstack.com) |
| **Hirebase** | ~10 calls/day eval | [hirebase.org](https://www.hirebase.org) |
| **Coresignal** | 14-day trial (~200 credits) | LinkedIn-depth; not permanently free |
| **Bright Data** | Trial | Enterprise scrape/API |
| **Jobicy** | Public RSS/API (check site) | Remote jobs |
| **Himalayas** | Public API (check site) | Remote jobs |
| **Findwork** | Developer token | Dev-focused |
| **Landing.jobs** | Partner API | EU tech |
| **DevITjobs UK** | XML/feed | UK tech |
| **Remotive private API** | Paid | Real-time listings (public API is 24h delayed) |

### RSS / feeds (no REST key)

- Remotive RSS, We Work Remotely, Stack Overflow Jobs (where available), company career pages — useful for custom crawlers, not yet in this app.

---

## Attribution & compliance

- **Remotive / Remote OK:** Link back to the original listing URL; do not resubmit listings to third-party boards (see Remotive API terms).
- **Adzuna / SerpAPI / RapidAPI:** Stay within monthly quotas; cache responsibly.
- **No auto-apply:** This app only discovers and ranks jobs; it does not submit applications on behalf of users.

---

## Implementation map

```
backend/app/services/job_providers/
  registry.py      # get_job_providers()
  remotive.py
  remoteok.py
  arbeitnow.py
  meetfrank.py
  adzuna.py
  jobdatalake.py
  serpapi.py
  jsearch.py
  mock.py          # optional demo data
```

Discovery runs in LangGraph node `discover` → dedupes by `(source, external_id)` → `match` scores with OpenAI.

For **general web search** APIs (Tavily, Brave, SerpAPI web, Google CSE, etc.) — useful to find postings on company career pages — see **[web-search-apis.md](./web-search-apis.md)**.
