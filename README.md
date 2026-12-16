# Your LangChain agent, live on Vercel

The app is a one-page digest of the [TLDR AI](https://tldr.tech/ai)
newsletter. It opens on the latest issue and has a button for each of the
last five. A LangChain agent writes each issue's digest once. The app stores
it in Postgres (in memory without `POSTGRES_URL`), and later visitors read
the stored copy. In the workshop, Claude writes the code and you review every
diff.

The look is preloaded (shadcn preset `b1ZOzzls8`, Twitter), so no step
changes colours or fonts.

## Setup

### Fork all branches

1. On [ianeiko/afa-ship-it](https://github.com/ianeiko/afa-ship-it), click
   **Fork**. Choose the owner, clear **Copy the main branch only** and
   click **Create fork**. If access or fork policies block you, ask the host.
2. Clone **your fork**. Use its owner and repo name throughout.

   ```bash
   git clone https://github.com/OWNER/afa-ship-it.git
   cd afa-ship-it
   git branch -r
   ```

3. Expect `origin/main` and all six reference branches, `origin/step-1`
   through `origin/step-6`.

### Install and sign in

Install [Claude Code](https://code.claude.com/docs/en/setup),
[Node 22+](https://nodejs.org/en/download),
[uv](https://docs.astral.sh/uv/getting-started/installation/) and the
[GitHub CLI](https://cli.github.com/). Sign in and point the CLI at
your fork. Run these commands from the repo root.

```bash
gh auth login
gh repo set-default OWNER/afa-ship-it
gh repo set-default --view
(cd backend && uv sync)
(cd frontend && npm install)
```

### Step-specific setup

- **Step 1 (offline)** needs [jq](https://jqlang.org/download/) for the edit
  hook. Ask Claude Code to check for jq and help install it if missing,
  with your permission. Test the hook. Once Playwright is installed, run
  `(cd frontend && npx playwright install chromium)`.
- **Live digests** need an [OpenRouter](https://openrouter.ai/keys) key.
  Put `OPENROUTER_API_KEY=...` in the ignored `backend/.env`.
- **Step 3** needs the [Vercel CLI](https://vercel.com/docs/cli). Check
  `vercel --version`, install with `npm install -g vercel` if missing,
  then run `vercel login` yourself. Name an existing practice project and
  its team. Stop if no prior deployment is listed. The
  [first deployment](https://vercel.com/docs/deployments/environments#first-deployment)
  targets Production even without `--prod`. Accept Neon terms if prompted.
- **Step 4** connects Vercel to your fork. Enable GitHub Actions there
  if needed.
- **Step 5** needs a [LangSmith](https://smith.langchain.com) API key.

## Run

Skip the live app for offline step 1. Live generation needs the OpenRouter key.

```bash
cd backend && uv run uvicorn main:app --reload --port 8000   # terminal 1
cd frontend && npm run dev                                    # terminal 2
cd backend && uv run pytest -q                                # tests, no key needed
```

Open http://localhost:3000. The first visit to an issue waits a few seconds
for the model.

Locally, leave `POSTGRES_URL` out of `backend/.env`: digests are then kept
in the API process's memory. A restart forgets them, and `--reload` restarts
on every code change, so the next visit calls the model again. The database
arrives in step 3, on Vercel.

## How to implement each issue

After [Setup](#setup), start from the working app on `main`. Complete
steps 1 to 6 in order, one brief and one PR per step.

**Create your own branches.** Leave `step-1` through `step-6` intact.
Start with `git switch -c my-step-1 main`. Test the offline helper and
Playwright MCP before generating the launch recipe. Branch each later
step from the one you finished, e.g. `git switch -c my-step-2 my-step-1`.
Continue through `my-step-6`.

**Prepare the prompt.** Open the brief in the [steps table](#steps).
Replace `n` in `ISSUE-n.md` with the issue number and fill in your answers
to the brief's “Ask me first” questions.

**Check the result.** Review the diff and the acceptance checks. Use
`/run` for a quick look at the offline app. To get a report without opening
a PR, run `/verify`. The project skill overrides Claude Code's bundled
command.

**Open a draft PR in your fork.** Check that `gh repo set-default --view`
shows your fork. Tell `/pr` to push to `origin` and target your fork with
`--repo OWNER/afa-ship-it`. Use `--base main` for step 1, then your previous
branch (e.g. `--base my-step-1` for step 2). Review the diff,
report and screenshots.

Compare with the reference `step-n` branches and the original repo's
[PRs #10 to #15](https://github.com/ianeiko/afa-ship-it/pulls).
Those descriptions use an earlier version of Verify. Follow the project
skill on the corresponding reference branch for current checks.

## Steps

For each step, start `claude` and paste:

> Read ISSUE-n.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

| Step | Brief | What it adds |
|---|---|---|
| 1 Template | [ISSUE-1.md](./ISSUE-1.md) | a lint hook, page checks, Playwright MCP, a launch recipe shared by `/run` and the project `/verify`, a PR review guide built from the report |
| 2 Feature | [ISSUE-2.md](./ISSUE-2.md) | a dark mode toggle, with screenshots in the PR |
| 3 Live | [ISSUE-3.md](./ISSUE-3.md) | a preview deploy, the key and the database, all through the Vercel CLI |
| 4 Pipeline | [ISSUE-4.md](./ISSUE-4.md) | CI, a preview per PR, promote and roll back |
| 5 Traces | [ISSUE-5.md](./ISSUE-5.md) | LangSmith, one project per environment |
| 6 Improve | [ISSUE-6.md](./ISSUE-6.md) | a skill that turns a bad trace into a scored prompt fix |
| Optional | [ISSUE-10.md](./ISSUE-10.md) | sign-in with Clerk |
