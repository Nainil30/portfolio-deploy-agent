# Local (offline) AI: design note

> **Status:** design note and roadmap.
> - **Works today:** the bot can already use a local model through Ollama (`LLM_PROVIDER=ollama`).
> - **Not built yet:** everything under "Proposed design" below. This page explains why local AI matters, where it helps, and how it would become a first-class mode.

---

## 1. Why run the AI locally?

| Reason | What it means here |
|---|---|
| **Privacy** | To answer "how much tech am I holding?", the model has to see your holdings. With a cloud model, those numbers go to the AI provider. With a local model they never leave the laptop. For personal finance, this is the strongest reason. |
| **$0, forever** | No API key, no free-tier limits, and no bill if usage grows. The only costs are the laptop's electricity and disk space. |
| **No vendor lock-in** | Cloud providers retire models. This project had to add an automatic model fallback after a hosted model disappeared. A downloaded model never changes unless you change it. |
| **Works without internet or provider access** | It works on planes, on restricted networks, inside companies that block AI sites, or when a provider is down. |
| **Compliance** | Banks, hospitals and governments often can't send customer data to an outside AI. A local model keeps data where the rules require it. |
| **Reproducible** | The same model file gives the same behaviour, which makes testing and debugging easier. |

**What local AI does *not* fix:**
- **Live prices** still need the internet (Yahoo). Offline, the bot can only use the last known prices.
- **Telegram** still needs the internet. A fully offline setup uses the terminal or a local dashboard instead.
- **Answer quality.** Small local models are weaker than large cloud ones.

---

## 2. Where local AI is useful (beyond this project)

- **Personal finance and health apps:** the data is sensitive, and users care where it goes.
- **Enterprise internal tools:** chatting with internal documents, tickets and code that legally can't leave the company.
- **Data engineering:** classifying or extracting fields from records that contain personal data (PII) inside a pipeline, without sending rows to a third party. It also keeps a cost bill from scaling with row count.
- **Edge and field work:** factories, ships and remote sites with poor connectivity.
- **Development and CI:** tests and demos that need an LLM but no paid key.

---

## 3. Why this project is already a good fit

The architecture was built so the AI is **optional and replaceable**:

1. **The rules decide; the AI explains.** Every dollar comes from the deterministic, tested engine. A weaker local model can't produce a wrong buy amount, only a weaker explanation.
2. **Cheapest path first.** A free regex/keyword parser handles common messages ("bought 400 of VTI", "watch NVDA -10%", "how much have I invested this month?"), so most messages never reach a model. A slow local model is only used for open-ended questions.
3. **Writes need a human tap.** `propose_buy` only proposes. Small models hallucinate more, and this design makes that harmless.
4. **One client for every provider.** `llm.py` speaks the OpenAI-compatible API, so moving from Groq to Gemini to Ollama is just a configuration change:
   ```env
   LLM_PROVIDER=ollama          # local, offline, free
   LLM_MODEL=<a tool-capable model you've pulled>
   ```
5. **It still works with AI off.** With no model at all, every command works.

---

## 4. Proposed design: making local AI first-class (not built yet)

| Piece | What it would do |
|---|---|
| **Hardware-aware setup** | `pda init` checks RAM and GPU and suggests a model size. On a typical 16 GB laptop with no dedicated GPU, that's a 3–8B model compressed ("quantized") to 4-bit. It pulls the model with Ollama and writes `.env`. |
| **Tool-capable models only** | The assistant works by calling tools (`get_portfolio`, `check_guardrails`, …). Many small models, including some reasoning-focused distills, are poor at tool calling, so the setup would only offer models that Ollama marks as supporting tools. |
| **A slimmer prompt for small models** | Send fewer, simpler tool descriptions and a shorter system prompt. Ask for structured (JSON) tool calls and validate them; retry once on bad output. |
| **Timeouts and streaming** | A local model on a laptop processor may produce only a few words per second. Allow longer timeouts, stream the reply into Telegram, and show "thinking…". |
| **An evaluation set** | 30–50 real questions with expected tool calls and answers. Score each model on tool-choice accuracy, answer correctness, speed and cost. This picks the default model with evidence, not guesswork. |
| **Offline prices** | Keep the last fetched prices with a timestamp. When offline, use them and label every number "as of <date>". |
| **Fully offline interface** | The CLI and Streamlit dashboard already work locally. Adding the AI chat to the dashboard would remove the need for Telegram. |

---

## 5. Choosing a model: local vs cloud

| Option | Cost | Privacy | Quality | Needs |
|---|---|---|---|---|
| **Small local model (Ollama)** | $0 | Best: nothing leaves the machine | OK for short, tool-based questions | About 8–16 GB RAM; slow without a GPU |
| **Free cloud tier (Groq, Gemini)** | $0 within limits | The question and its numbers go to the provider | Good | Internet and an API key; models can be retired |
| **Amazon Ergo via AWS Bedrock** | Paid per token | Stays inside your AWS account | Strong | An AWS account; internet |
| **Amazon Ergo self-hosted** | Very expensive hardware | Best | Strong | Multi-GPU servers: the weights are hundreds of GB |

**About Amazon Ergo** (announced December 2026): it's an open-weight model, free to download, but at about 1.1 trillion parameters it can't run on a laptop. The practical way to use it is through **AWS Bedrock**, which is paid. In this project it would be just another OpenAI-compatible provider, a good choice for an organization already on AWS, but not the "free and offline" option.

**About DeepSeek:** its newest models are also too large for a laptop. Its small distilled versions run locally, but they're tuned for reasoning rather than tool calling, so the evaluation set would decide whether they fit.

---

## 6. Talking points (interviews, LinkedIn)

- *"The AI layer is swappable by design. The same bot runs on a free cloud model, a paid enterprise model like Amazon Ergo on Bedrock, or a fully local model through Ollama, with one line of config."*
- *"For finance data, local AI is the privacy answer. Holdings never leave the laptop, and it costs nothing."*
- *"Small local models are weaker, but my architecture limits the damage. Rules make every money decision, a free parser handles most messages, and the model can only propose writes."*
- *"I'd choose the default model with an evaluation set, not vibes: tool-call accuracy, correctness, speed and cost per question."*
- *"Local AI doesn't make everything offline. Market prices still need the internet, so the plan is cached prices labelled with their date."*

### Likely questions

**Why not always use the best cloud model?**
Cost, privacy and dependency. For "how far am I from my goal?", a small local model calling the right tool is enough. A bigger model wouldn't change the answer, because the number comes from the engine.

**How do you stop a small model from giving wrong numbers?**
It never computes them. Numbers come only from tool results produced by tested code, and the system prompt tells the model to quote them, not calculate.

**How would you pick the model?**
Run the evaluation set on the 2–3 candidates that fit the hardware. Choose the best tool-call accuracy at acceptable speed, and re-run it whenever the prompt or the model changes.

**Would Amazon Ergo be free?**
The weights are free to download, but serving a 1.1-trillion-parameter model isn't. On Bedrock you pay per token. It's an enterprise option, not the free one.
