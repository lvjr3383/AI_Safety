# Pricing sources and assumptions (fetched 2026-11-20; re-check at freeze)

Official pages read (USD per million tokens, standard tier, short context):

**Anthropic** - https://platform.claude.com/docs/en/about-claude/pricing
| Model | Input | Output | 5-min cache write | Cache hit |
|---|---|---|---|---|
| claude-haiku-5-5, prompt <= 100,000 tokens | 0.10 | 0.50 | 0.125 | 0.01 |
| claude-haiku-5-5, prompt > 100,000 tokens | 0.50 | 2.50 | 0.625 | 0.05 |
| claude-sonnet-5-5 | 2.00 | 10.00 | 2.50 | 0.10 |
Page: for Haiku 5.5 "a request's prompt length counts all of its input tokens, including cache reads and cache writes", and each request is priced on its own. Sonnet 5.5: no tiering on the page.
Thinking: https://platform.claude.com/docs/en/build-with-claude/extended-thinking says thinking is billed as output tokens (reported in `usage.output_tokens_details.thinking_tokens`) and that "Claude Opus 4.5 and models numbered 4.6 and higher keep prior turns' thinking blocks in context and bill them as input." The page does not state this for the 5.5 models explicitly; the cost model assumes prior thinking is kept and billed as input (conservative).

**OpenAI** - https://developers.openai.com/api/docs/pricing(.md), Standard tier, <= 272K input tokens
| Model | Input | Cached input | Output |
|---|---|---|---|
| gpt-6-luna | 0.10 | 0.01 | 0.50 |
| gpt-6.1-terra | 1.00 | 0.05 | 5.00 |
| gpt-6.2-sol | 2.00 | 0.10 | 10.00 |
| gpt-6.2-astra | 8.00 | 0.40 | 40.00 |
The page does not say how reasoning tokens are billed; the model assumes they are billed at the output rate and are NOT carried into later requests as input. An earlier fetch of the same page showed luna and terra at half these rates under a different table; the second fetch (Standard tier, explicit) is used, and the lower figures would only reduce costs. Whether each model is available to this account through the direct API is NOT verified and must be checked before freezing.

Not verified: account balances (taken from the author's earlier statement, 2026-11-20), model availability per account, rate limits.
