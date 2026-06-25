# A2A + LAR-1 Demo

**Proof-of-concept** — A2A Agent with LAR-1 semantic routing.

```
Agent A → A2A message with lar+json metadata → LiteLLM (LAR1RoutingStrategy) → correct model
```

## Architecture

```
                   LAR-1 metadata
                  (confidence, evidence, time)
                         │
                    ┌────▼────┐
                    │  A2A    │
                    │ Server  │
                    └────┬────┘
                         │
                    ┌────▼──────┐
                    │  LiteLLM  │
                    │  Router   │
                    │ (lar1)    │
                    └────┬──────┘
                         │
              ┌──────────┼──────────┐
              ▼          ▼          ▼
        cloud-smart  cloud-fast  local/deep
        qwen3.5:9b   phi4-mini  llama3.2:3b
```

## Quick Start

```bash
# 1. Install
pip install -r requirements.txt

# 2. Start Ollama (ensure models pulled)
ollama pull qwen3.5:9b
ollama pull phi4-mini
ollama pull llama3.2:3b

# 3. Start A2A server
python a2a_server.py &

# 4. Run demo
python a2a_client.py
```

## Files

| File | What |
|------|------|
| `a2a_server.py` | A2A Agent (FastAPI) — receives messages with `application/lar+json` |
| `a2a_client.py` | Client — sends requests with varying confidence levels |
| `agent_card.json` | A2A Agent Card — advertises LAR-1 capabilities |

## Related

- [LiteLLM PR #31295](https://github.com/BerriAI/litellm/pull/31295) — LAR1RoutingStrategy
- [A2A WG Issue #1974](https://github.com/a2aproject/A2A/issues/1974) — Discussion: LAR-1 + Треть for A2A
- [LAR-1 Spec](https://github.com/cloudiaspecula/lar1-spec) — RFC v0.9, Position Paper
- [SSRN Abstract 6981858](https://papers.ssrn.com/abstract=6981858)