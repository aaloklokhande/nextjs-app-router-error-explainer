"\"\"\"
Next.js App Router Error Explainer
-----------------------------------
A small Gradio app that takes a Next.js (App Router) error message and
optional code snippet, sends it to the Kimi (Moonshot AI) chat completions
API, and returns a plain-English explanation + a specific fix.

Designed to run on Hugging Face Spaces (free tier).
The API key is read from the KIMI_API_KEY environment variable / Space secret.
\"\"\"

import os
import json
import requests
import gradio as gr

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
# Kimi (Moonshot AI) exposes an OpenAI-compatible chat completions endpoint.
KIMI_API_URL = \"https://api.moonshot.ai/v1/chat/completions\"

# Model name. `moonshot-v1-8k` is the cheapest / fastest general chat model.
# You can bump this to `moonshot-v1-32k` or `moonshot-v1-128k` for longer
# error messages + code snippets.
KIMI_MODEL = \"moonshot-v1-8k\"

# Request timeout in seconds. Kimi can be slow on cold requests, so give it
# some breathing room but not so much that the UI hangs forever.
REQUEST_TIMEOUT = 45

# System prompt: pins the model to Next.js App Router expertise and enforces
# a predictable response shape so the markdown output area looks consistent.
SYSTEM_PROMPT = \"\"\"You are a senior Next.js engineer who specializes ONLY in the Next.js App Router (the `app/` directory introduced in Next.js 13+). You do NOT answer questions about the legacy Pages Router.

You are especially strong at diagnosing these common App Router gotchas:
- Server vs. Client Component mismatches (\"use client\" placement, passing functions/classes as props from Server to Client Components)
- `metadata` / `generateMetadata` export errors (e.g. exporting metadata from a Client Component)
- `fetch` caching behavior (`cache: 'no-store'`, `next: { revalidate }`, dynamic vs. static rendering)
- Route Handler conflicts (`route.ts` vs `page.tsx` in the same segment, wrong HTTP method exports)
- Layout / page / template nesting issues (nested layouts, `loading.tsx`, `error.tsx`, `not-found.tsx` placement)
- Hydration mismatches (Date.now(), Math.random(), locale-formatted values rendered on server vs. client)
- `params` / `searchParams` being async in Next.js 15+
- `cookies()` / `headers()` making a route dynamic
- Importing server-only code into a Client Component

When the user gives you an error message (and optionally some code), respond in **Markdown** with EXACTLY these three sections, in this order, and nothing else:

### 1. Root Cause
1-2 plain-English sentences. No jargon dumps. Explain what Next.js is actually complaining about and why.

### 2. The Fix
A specific, actionable fix. Include a short code example in a fenced code block (```tsx or ```ts). Show the minimal change — do not rewrite the whole file. If multiple fixes are possible, pick the most common correct one and briefly mention the alternative in one line.

### 3. Common Gotcha?
Answer **Yes** or **No**, then one short sentence saying why (e.g. \"Yes — this is the #1 mistake devs hit when adding `useState` to an App Router page.\").

Rules:
- If the error is clearly NOT an App Router issue (e.g. it's a Pages Router error, a webpack config issue unrelated to App Router, or a totally unrelated stack), say so in section 1 and skip sections 2 and 3.
- Never invent APIs. Only reference real Next.js App Router APIs.
- Keep the total response under ~250 words.
\"\"\"


# ---------------------------------------------------------------------------
# Core: call the Kimi API
# ---------------------------------------------------------------------------
def explain_error(error_message: str, code_snippet: str) -> str:
    \"\"\"
    Send the user's error + optional code to Kimi and return a markdown
    explanation. Never raises — always returns a user-readable string.
    \"\"\"

    # --- Validation: don't waste an API call on an empty error ---
    if not error_message or not error_message.strip():
        return \"⚠️ **Please paste a Next.js error message first.**\"

    # --- Read API key from env / HF Space secret ---
    api_key = os.environ.get(\"KIMI_API_KEY\")
    if not api_key:
        return (
            \"❌ **Server misconfiguration:** the `KIMI_API_KEY` environment \"
            \"variable is not set. If you're the maintainer, add it as a \"
            \"Secret in your Hugging Face Space settings.\"
        )

    # --- Build the user message. Include the code only if provided. ---
    user_content = f\"**Error message:**\n```\n{error_message.strip()}\n```\"
    if code_snippet and code_snippet.strip():
        user_content += (
            f\"\n\n**Relevant code:**\n```tsx\n{code_snippet.strip()}\n```\"
        )

    # --- Build the OpenAI-compatible request payload ---
    payload = {
        \"model\": KIMI_MODEL,
        \"messages\": [
            {\"role\": \"system\", \"content\": SYSTEM_PROMPT},
            {\"role\": \"user\", \"content\": user_content},
        ],
        # Low temperature: we want deterministic, factual debugging answers,
        # not creative writing.
        \"temperature\": 0.3,
        \"max_tokens\": 800,
    }

    headers = {
        \"Authorization\": f\"Bearer {api_key}\",
        \"Content-Type\": \"application/json\",
    }

    # --- Make the request with layered error handling ---
    try:
        response = requests.post(
            KIMI_API_URL,
            headers=headers,
            data=json.dumps(payload),
            timeout=REQUEST_TIMEOUT,
        )
    except requests.exceptions.Timeout:
        return (
            \"⏳ **The Kimi API timed out** after \"
            f\"{REQUEST_TIMEOUT} seconds. Try again in a moment, or shorten \"
            \"the error/code you pasted.\"
        )
    except requests.exceptions.RequestException as e:
        return f\"🌐 **Network error contacting Kimi API:** `{e}`\"

    # --- Handle non-200 responses ---
    if response.status_code != 200:
        # Try to surface the API's own error message if it sent one.
        try:
            err_body = response.json()
            err_msg = err_body.get(\"error\", {}).get(\"message\") or str(err_body)
        except ValueError:
            err_msg = response.text[:300]
        return (
            f\"❌ **Kimi API returned HTTP {response.status_code}.**\n\n\"
            f\"```\n{err_msg}\n```\"
        )

    # --- Parse the JSON body defensively ---
    try:
        data = response.json()
        explanation = data[\"choices\"][0][\"message\"][\"content\"]
    except (ValueError, KeyError, IndexError, TypeError) as e:
        return (
            \"❌ **Unexpected response shape from Kimi API.**\n\n\"
            f\"Parser error: `{e}`\n\n\"
            f\"Raw body (truncated):\n```\n{response.text[:400]}\n```\"
        )

    return explanation


# ---------------------------------------------------------------------------
# Gradio UI
# ---------------------------------------------------------------------------
# Placeholders use real-world App Router errors so the tool feels immediately
# useful even before the user types anything.
ERROR_PLACEHOLDER = \"\"\"Error: You're importing a component that needs useState. It only works in a Client Component but none of its parents are marked with \"use client\", so they're Server Components by default.

  ,-[/app/dashboard/page.tsx:1:1]
1 | import { useState } from 'react'
  :          ^^^^^^^^\"\"\"

CODE_PLACEHOLDER = \"\"\"// app/dashboard/page.tsx
import { useState } from 'react'

export default function Dashboard() {
  const [count, setCount] = useState(0)
  return <button onClick={() => setCount(count + 1)}>{count}</button>
}\"\"\"

# Using Blocks (not Interface) so we control the layout precisely.
with gr.Blocks(
    title=\"Next.js App Router Error Explainer\",
    theme=gr.themes.Soft(),
) as demo:

    # --- Header ---
    gr.Markdown(
        \"\"\"
        # 🧭 Next.js App Router Error Explainer
        Paste a confusing Next.js **App Router** error and get a plain-English
        root cause + a specific fix. Powered by Kimi (Moonshot AI).

        *This tool focuses only on the `app/` directory (Next.js 13+). Pages
        Router errors are out of scope.*
        \"\"\"
    )

    # --- Inputs ---
    with gr.Row():
        with gr.Column():
            error_input = gr.Textbox(
                label=\"Error message\",
                placeholder=ERROR_PLACEHOLDER,
                lines=8,
                max_lines=20,
            )
            code_input = gr.Textbox(
                label=\"Relevant code (optional)\",
                placeholder=CODE_PLACEHOLDER,
                lines=8,
                max_lines=20,
            )
            submit_btn = gr.Button(\"Explain this error\", variant=\"primary\")

        # --- Output ---
        with gr.Column():
            output = gr.Markdown(
                label=\"Explanation\",
                value=\"*Your explanation will appear here.*\",
            )

    # --- Wire the button to the function ---
    submit_btn.click(
        fn=explain_error,
        inputs=[error_input, code_input],
        outputs=output,
    )

    # --- Footer ---
    gr.Markdown(
        \"\"\"
        ---
        Built with [Gradio](https://gradio.app) · Model: `moonshot-v1-8k` ·
        Not affiliated with Vercel or Moonshot AI.
        \"\"\"
    )


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
if __name__ == \"__main__\":
    # `server_name=\"0.0.0.0\"` is required so HF Spaces can reach the app.
    demo.launch(server_name=\"0.0.0.0\")
"
