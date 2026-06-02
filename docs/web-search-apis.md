# Free & freemium internet search APIs

Use these when you want to **search the open web** (e.g. `"ML engineer jobs site:linkedin.com/jobs"`) instead of (or in addition to) structured job-board APIs in [job-api-providers.md](./job-api-providers.md).

**Typical flow for AgenticJobHunt:** search API → extract URLs → fetch/parse posting pages → dedupe → same `JobListing` + match pipeline.

---

## Best fit for AI agents (RAG / tool use)

| API | Free tier (typical) | Strengths | Weaknesses |
|-----|---------------------|-----------|------------|
| **[Tavily](https://tavily.com)** | ~1,000 credits/month | Built for LLM agents; clean snippets; LangChain-friendly | Credits burn fast on “search + extract”; acquired by Nebius (2026) — check terms |
| **[Exa](https://exa.ai)** | ~1,000 credits/month | Semantic / “find similar” search; good for research | Not classic keyword SERP; pricing scales quickly |
| **[Firecrawl](https://firecrawl.dev)** | ~1,000 credits/month | Search + scrape in one stack; agent endpoint | Credits shared across crawl/search |
| **[Perplexity Sonar API](https://docs.perplexity.ai)** | Limited / pay-per-use | Answers with citations in one call | Less control over raw SERP; cost per query |
| **[Brave Search API](https://brave.com/search/api/)** | ~$5 monthly credits (~1k queries) for new accounts; card required | Independent index, privacy-focused, JSON SERP | No longer unlimited free; not Google’s entire index |

---

## Classic SERP (Google/Bing-shaped results)

| API | Free tier (typical) | What it wraps | Notes |
|-----|---------------------|---------------|--------|
| **[SerpAPI](https://serpapi.com)** | ~100 searches/month | Google Jobs, Google Web, Bing, etc. | You already use this engine for **Google Jobs** in job providers |
| **[Serper](https://serper.dev)** | Small free trial / limited free | Google SERP | Cheap paid tier; good for `site:greenhouse.io` style queries |
| **[Google Custom Search JSON API](https://developers.google.com/custom-search/v1/overview)** | **100 queries/day** (Programmable Search Engine) | Google web | Must create a CSE; only searches sites you configure unless you use “search entire web” (limited) |
| **[Bing Web Search API](https://www.microsoft.com/en-us/bing/apis/bing-web-search-api)** | Azure free tier / trial credits | Bing | Historically paid-first; check current Azure free account limits |
| **[ScrapingDog / Scale SERP / etc.](https://www.scrapingdog.com)** | ~1,000 credits on signup (varies) | Google SERP scrape | Fragile vs official APIs; OK for prototypes |

---

## Truly $0 / no key (limited, unofficial)

| Option | Cost | Notes |
|--------|------|--------|
| **DuckDuckGo HTML/lite** | Free | Unofficial clients; rate limits; not for production |
| **SearXNG** (self-host) | Free (your server) | Meta-search aggregator; you operate compliance & uptime |
| **Common Crawl + your index** | Free data | Build-your-own search — heavy engineering |

Not recommended as the only production path for a job product.

---

## Open-source / local

| Tool | Cost | Use case |
|------|------|----------|
| **[Playwright](https://playwright.dev) + your crawler** | Free | Scrape career pages after you have URLs from search |
| **LlamaIndex / LangChain web tools** | Depends on backing API | Orchestration only — still need a search backend |

---

## How this compares to your current job APIs

| Approach | Pros | Cons |
|----------|------|------|
| **Job board APIs** (Remotive, Adzuna, …) | Structured title, company, URL, description | Coverage gaps by region/board |
| **Internet search APIs** | Find anything indexed (company boards, niche sites) | Noisy results; parsing HTML; ToS on scraping |
| **Hybrid (recommended)** | Board APIs for bulk + search for `site:jobs.lever.co` gaps | Two integrations to maintain |

Example agent queries:

- `"{role}" remote jobs 2026`
- `"{role}" site:greenhouse.io OR site:lever.co`
- `"{company}" careers machine learning`

---

## Suggested stack for this project (if you add web search)

1. **Prototype:** Tavily or Brave (one env key, tool in `discover` node).
2. **Google-shaped:** SerpAPI (reuse `SERPAPI_KEY`) with `engine=google` + `q=... jobs`.
3. **Production:** Job board APIs + optional Brave/Tavily for fill-in; cache results in SQLite.

Env vars (not wired yet):

```bash
TAVILY_API_KEY=
EXA_API_KEY=
BRAVE_SEARCH_API_KEY=
GOOGLE_CSE_ID=
GOOGLE_CSE_API_KEY=
```

---

## Compliance

- Respect robots.txt and each site’s terms when scraping job pages found via search.
- Search API providers often **forbid** reselling raw SERP; storing derived `JobListing` rows for one user is usually fine.
- Attribute sources in the UI (you already show `source` on job cards).

See also: [job-api-providers.md](./job-api-providers.md).
