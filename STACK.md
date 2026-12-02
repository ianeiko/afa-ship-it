# The stack

| Layer | Choice | Why | Passed over | Arrives |
|---|---|---|---|---|
| Page | Next.js 16, React 19, Tailwind 4 | One `create-next-app` gives a page, routing and styles; Vercel hosts it as is | Vite (needs its own routing and hosting setup) | start |
| API | FastAPI on Python 3.13, run with `uv` | Python is where Ruff, LangChain and DeepEval live; FastAPI checks request shapes for you | Next.js route handlers (would put the agent in TypeScript) | start |
| Page to API | The page calls `/api`; Next.js forwards it locally, Vercel routes it when live | The page never knows where the API runs | Calling `localhost:8000` from the browser (breaks when live, needs CORS) | step 1 |
| Checks | Ruff, ESLint, `tsc`, pytest, Claude Code's `/verify` | The rules Claude must pass before you read a diff | A pre-commit framework (one more tool to learn) | step 2 |
| Agent | LangChain `create_agent` with one tool | One call gives a model that can look up a rule | A hand-written tool loop | step 4 |
| Model | One chat model through OpenRouter, named in an environment variable | One key, any model; change it without a code change | A provider's own SDK (ties the code to one vendor) | step 4 |
| Host | Vercel, one project with two services | The page and the API deploy together from one repo | Two hosts, one per service | step 5 |
| Guardrail | A small check in code before the model call | A refused request costs nothing and is easy to test | A guardrail framework (heavy for one rule) | step 6 |
| Eval | One DeepEval file with a judge model through OpenRouter | Scores what tests cannot: whether an explanation sticks to Ruff's text | Hand-graded answers | step 6 |

Later, if you need it: LangSmith for traces of each model call.
