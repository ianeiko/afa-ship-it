#!/usr/bin/env bash
# Is this machine ready for the exercise? One line per prerequisite:
#   ok       done
#   MISSING  you have to fix it -> where the README or an issue says how
#   todo     not your job yet: an issue creates it
# Exits non-zero if any line says MISSING. Never prints a secret.
cd "$(dirname "$0")/.." || exit 1
fail=0
ok()   { printf 'ok       %s\n' "$1"; }
miss() { printf 'MISSING  %-46s -> %s\n' "$1" "$2"; fail=1; }
todo() { printf 'todo     %-46s -> %s\n' "$1" "$2"; }

for tool in git claude uv; do
  command -v "$tool" >/dev/null 2>&1 && ok "$tool" || miss "$tool" "README, Setup: install links"
done
if command -v node >/dev/null 2>&1; then
  major=$(node -p 'process.versions.node.split(".")[0]')
  [ "$major" -ge 22 ] && ok "node $(node -v)" || miss "node $(node -v) is older than 22" "README, Setup: install links"
else
  miss "node" "README, Setup: install links"
fi

# The key: present, filled in, and invisible to git. The value is never shown.
if [ -f backend/.env ]; then
  key=$(grep -E '^OPENROUTER_API_KEY=' backend/.env | head -1 | cut -d= -f2- | tr -d '\r"'"'"' ')
  [ -n "$key" ] && ok "backend/.env has OPENROUTER_API_KEY" || miss "OPENROUTER_API_KEY is empty in backend/.env" "README, Setup"
else
  miss "backend/.env" "README, Setup: cp backend/.env.example backend/.env"
fi
if git rev-parse --git-dir >/dev/null 2>&1; then
  git check-ignore -q backend/.env && ok "git ignores backend/.env" || miss "git does not ignore backend/.env" ".gitignore"
  tracked=$(git ls-files | grep -E '(^|/)\.env($|\.)' | grep -v '\.env\.example$')
  [ -z "$tracked" ] && ok "no .env file is tracked by git" || miss "a .env file is tracked by git" "git rm --cached it, then rotate the key"
fi

[ -d backend/.venv ] && ok "backend dependencies installed" || miss "backend dependencies" "cd backend && uv sync"
[ -d frontend/node_modules ] && ok "frontend dependencies installed" || miss "frontend dependencies" "cd frontend && npm install"

# Agent skills: current LangChain and DeepEval guidance for Claude Code.
for skill in langchain-build-agent langchain-agent-tracing deepeval; do
  [ -e ".claude/skills/$skill" ] && ok "skill $skill" || miss "skill $skill" "README, Setup: npx skills add ..."
done

# What the issues add. Informational, never blocking.
[ -d backend/tests ] && ok "backend/tests" || todo "no tests yet" "ISSUE-1.md"
[ -d backend/guardrails ] && ok "backend/guardrails" || todo "no guardrails yet" "ISSUE-2.md"
[ -d backend/evals ] && ok "backend/evals" || todo "no evals yet" "ISSUE-2.md"
[ -f vercel.json ] && ok "vercel.json" || todo "no deploy config yet" "ISSUE-3.md"
if command -v vercel >/dev/null 2>&1; then
  # whoami can exit 0 while printing an error, so read what it says.
  who=$(vercel whoami 2>&1 | tail -1)
  case "$who" in
    ''|*rror*|*login*|*token*) todo "vercel: not logged in" "ISSUE-3.md: vercel login" ;;
    *) ok "vercel: logged in" ;;
  esac
else
  todo "vercel CLI not installed" "ISSUE-3.md: npm i -g vercel"
fi
[ -d .vercel ] && ok "linked to a Vercel project" || todo "not linked to a Vercel project" "ISSUE-3.md"

[ "$fail" -eq 0 ] && echo "ready" || echo "fix the MISSING lines, then run this again"
exit "$fail"
