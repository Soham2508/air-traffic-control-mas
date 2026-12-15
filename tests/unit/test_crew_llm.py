from atc_mas.crews.common import agent_llm_kwargs


def test_openai_compatible_endpoint_uses_base_url(monkeypatch):
    monkeypatch.setenv("ATC_MAS_LLM_MODEL", "openai/Fast (Qwen3.6-35B-A3B)")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://localhost:8000/v1")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    llm = agent_llm_kwargs()["llm"]
    assert llm.model == "Fast (Qwen3.6-35B-A3B)"
    assert llm.base_url == "http://localhost:8000/v1"
    assert llm.custom_openai  # native OpenAI client, no LiteLLM fallback


def test_plain_model_string_is_passed_through(monkeypatch):
    monkeypatch.setenv("ATC_MAS_LLM_MODEL", "gemini/gemini-1.5-flash")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    monkeypatch.delenv("OPENAI_API_BASE", raising=False)
    assert agent_llm_kwargs() == {"llm": "gemini/gemini-1.5-flash"}


def test_no_model_configured_means_crewai_default(monkeypatch):
    monkeypatch.delenv("ATC_MAS_LLM_MODEL", raising=False)
    assert agent_llm_kwargs() == {}
