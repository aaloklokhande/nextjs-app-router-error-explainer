# nextjs-app-router-error-explainer
Paste a Next.js App Router error and get a plain-English explanation with a specific fix.

A tool that takes a confusing Next.js App Router error message and explains it in plain English — what caused it and how to fix it.

## Why this exists

Next.js App Router (the `app/` directory system introduced in Next.js 13+) has a different set of rules than the older Pages Router — server components, client components, layouts, metadata, caching behavior. Error messages from these mismatches are often technical and unclear, and documentation hasn't fully caught up with every edge case developers run into.

This tool is built specifically for App Router errors — not general JavaScript bugs, not Pages Router issues. Paste your error (and optionally the relevant code), and get:

- **Root cause** — what's actually going wrong, in plain English
- **The fix** — a specific code example showing how to resolve it
- **Common gotcha flag** — whether this is a well-known App Router pitfall (e.g. server/client component mismatches, "use client" placement, metadata export issues, fetch caching behavior, route handler conflicts, hydration mismatches)

## How to use it

1. Copy the exact error message from your terminal or browser console
2. Paste it into the tool
3. (Optional) Paste the relevant file/component code for more accurate context
4. Click "Explain this error"

No signup, no account, no cost.

## How it works

Built with Python and Gradio, calling Kimi (Moonshot AI) to generate explanations using a system prompt tuned specifically for Next.js App Router issues.

## Feedback

This is an early version — if it gives a wrong or unhelpful explanation, or you hit an error type it doesn't handle well, feedback is welcome. It gets better with real examples.
