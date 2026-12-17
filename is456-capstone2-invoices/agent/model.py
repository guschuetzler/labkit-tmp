"""Where the model comes from. Everything else imports make_model() from here.

Switch between a local model and a hosted one in .env, with no code change:

    PROVIDER=ollama   MODEL=qwen3:1.7b
    PROVIDER=openai   MODEL=<a hosted model>   OPENAI_API_KEY=...   OPENAI_BASE_URL=...
"""

from langchain_core.language_models import BaseChatModel

from agent import config


def make_model(**overrides) -> BaseChatModel:
    if config.PROVIDER == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=config.MODEL,
            base_url=config.OLLAMA_BASE_URL,
            num_ctx=config.NUM_CTX,
            temperature=config.TEMPERATURE,
            reasoning=True,  # keep the model's thinking separate from its answer
            **overrides,
        )
    if config.PROVIDER == "openai":
        from langchain_openai import ChatOpenAI

        if not config.OPENAI_API_KEY:
            raise SystemExit("PROVIDER=openai needs OPENAI_API_KEY in .env")
        return ChatOpenAI(
            model=config.MODEL,
            base_url=config.OPENAI_BASE_URL,
            api_key=config.OPENAI_API_KEY,
            temperature=config.TEMPERATURE,
            **overrides,
        )
    raise SystemExit(f"Unknown PROVIDER {config.PROVIDER!r}. Use ollama or openai.")
