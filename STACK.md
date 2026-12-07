# The stack

| Layer | Choice | Why | Passed over | Arrives |
|---|---|---|---|---|
| Page | Next.js 16, React 19, Tailwind 4 | One `create-next-app` gives a page, routing and styles; Vercel hosts it as is | Vite (needs its own routing and hosting setup) | start |
| UI kit | shadcn/ui and Vercel's AI Elements, generated into the repo | Buttons, cards, highlighted code and chat turns come ready; Claude composes them instead of hand-styling | A hosted component library (code you can't read or change) | start |
| Data | Ruff's own rule export, and 26 popular projects' Ruff configs resolved by Ruff | The cards rest on what Ruff says and what real projects do | Opinions typed in by hand | start |
| API | FastAPI on Python 3.13, run with `uv` | Python is where Ruff, LangChain and DeepEval live; FastAPI checks request shapes for you | Next.js route handlers (would put the agent in TypeScript) | start |
| Page to API | The page calls `/api`; Next.js forwards it locally, Vercel routes it when live | The page never knows where the API runs | Calling `localhost:8000` from the browser (breaks when live, needs CORS) | step 1 |
| Checks | Ruff, ESLint, `tsc`, pytest, Claude Code's `/verify` | The rules Claude must pass before you read a diff | A pre-commit framework (one more tool to learn) | step 2 |
| Agent | LangChain `create_agent` with two tools | Look up a rule's text; look up which projects turn it on | A hand-written tool loop | step 4 |
| Model | One chat model through OpenRouter, named in an environment variable | One key, any model; change it without a code change | A provider's own SDK (ties the code to one vendor) | step 4 |
| Structured output | The model returns typed suggestions, not prose | The page can mark a suggested pick without parsing text | Asking for JSON in the prompt | step 5 |
| Host | Vercel, one project with two services | The page and the API deploy together from one repo | Two hosts, one per service | step 6 |
| Guardrail | A small check in code before the model call | A refused request costs nothing and is easy to test | A guardrail framework (heavy for one rule) | step 7 |
| Eval | One DeepEval file with a judge model through OpenRouter | Scores what tests cannot: whether an explanation sticks to Ruff's text | Hand-graded answers | step 7 |
| CI | GitHub Actions running the `/verify` static checks on every PR | The same checks as the hook and `/verify`, before a merge, with no key | Running evals in CI (need a key, cost money on every push) | step 8 |
| Release | Vercel previews per PR; promote and roll back with the CLI | Production changes only to a deploy that was checked, and goes back in one command | Deploying to production on every push to `main` | step 8 |
| Traces and eval loop | LangSmith: one project per environment, a dataset, experiments with a judge | See each model call (steps, tokens, cost, time) and score a prompt change on the same examples | Reading logs; judging a prompt change by eye | step 9 |
