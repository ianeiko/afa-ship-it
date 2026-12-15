# ISSUE-10 (optional): Sign-in

This brief has not been run, and has no branch or PR. Expect to fix it as you go.

## Goal

Only a signed-in user can make the model write a new digest. Anyone can
still read a stored one.

## Starting state

`step-6`: the app is live. Anyone with the URL can open a day that has no
stored digest, and that runs the model.

## Scope

In: Clerk installed with `vercel integration add clerk`, a sign-in button,
the API checking the session before it writes a new digest.
Out: accounts, roles, anything stored per user.

## Ask me first

1. Should reading stored digests stay public?

## Acceptance checks

- The page checks pass, and `/verify` finds nothing wrong in the app.
- Signed out: a stored day loads; a day with no stored digest says to sign in.
- Signed in: that day gets its digest.
