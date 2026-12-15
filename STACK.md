# The stack

| Layer | Choice | Why | Passed over | Arrives |
|---|---|---|---|---|
| Page | Next.js 16, React 19, Tailwind 4 | One `create-next-app` gives a page, routing and styles; Vercel hosts it as is | Vite (needs its own routing and hosting setup) | start |
| Look | shadcn/ui components and the preset `b1ZOzzls8` (Twitter), generated into the repo | The look is fixed before any step, so step diffs show only the step's change | Styling the page in a step | start |
| Digest text | `react-markdown` | Renders the model's Markdown with real links | A chat UI kit (the page has no chat) | start |
| API | FastAPI on Python 3.13, run with `uv` | Python is where LangChain lives; FastAPI checks request shapes for you | Next.js route handlers (would put the agent in TypeScript) | start |
| Agent | LangChain `create_agent` with three tools | `today`, `list_issues`, `fetch_issue`; the five-day limit lives in the tool | A hand-written tool loop | start |
| Prompt | One Markdown file, `backend/prompts/digest.md` | A prompt fix is a one-file diff | A prompt inside the code | start |
| Model | One chat model through OpenRouter, named in an environment variable | One key, any model; change it without a code change | A provider's own SDK (ties the code to one vendor) | start |
| Source | tldr.tech, fetched live; saved issues for tests | The newsletter's own pages, with ads labelled and links cleaned | Crawling every linked article | start |
| Stored digests | Postgres (on Vercel: a Neon store, `POSTGRES_URL`), one table per environment; in memory without it | The model runs once per issue; every visitor after reads the stored copy | Calling the model on every page load | start |
| Checks | Ruff, ESLint, `tsc`, pytest, Playwright page checks, project `/verify` with the `run-tldr-digest` recipe, Playwright MCP | The rules Claude must pass before you read a diff | A pre-commit framework (one more tool to learn) | step 1 |
| Host | Vercel, one project with two services | The page and the API deploy together from one repo | Two hosts, one per service | step 3 |
| CI and release | GitHub Actions; Vercel previews per PR; promote and roll back with the CLI | Production changes only to a deploy that was checked | Deploying to production on every push to `main` | step 4 |
| Traces | LangSmith, one project per environment | Each digest's steps, tokens, cost and time | Reading logs | step 5 |
