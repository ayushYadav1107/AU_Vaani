"""Bedrock path with a fake client: no AWS account needed."""
from backend import config, llm


class FakeBedrock:
    def __init__(self):
        self.calls = []

    def converse(self, **kw):
        self.calls.append(kw)
        return {"output": {"message": {"content": [{"text": '{"intent": "balance", "confidence": 0.8}'}]}},
                "usage": {"inputTokens": 50, "outputTokens": 9}}


def test_bedrock_classify_logs_tokens_redacts_digits_and_caps(monkeypatch):
    fake = FakeBedrock()
    monkeypatch.setattr(config, "LLM_PROVIDER", "bedrock")
    monkeypatch.setattr(config, "LLM_MAX_CALLS", 1)
    monkeypatch.setattr(llm, "_bedrock", fake)
    monkeypatch.setattr(llm, "USAGE", {"calls": 0, "input_tokens": 0, "output_tokens": 0, "capped": False})

    assert llm.classify("paisa kitna hai account 12345678")["intent"] == "balance"
    sent = fake.calls[0]
    assert "12345678" not in str(sent["messages"])  # digits never reach the model
    assert sent["inferenceConfig"]["maxTokens"] <= 60
    assert llm.USAGE["input_tokens"] == 50 and llm.USAGE["output_tokens"] == 9

    assert llm.classify("kuch aur") is None  # cap reached: falls back to rules, no second call
    assert len(fake.calls) == 1 and llm.USAGE["capped"]


def test_openai_key_is_sent_tokens_counted_and_digits_redacted(monkeypatch):
    import httpx
    sent = []

    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": '{"intent": "dispute", "confidence": 0.9}'}}],
                    "usage": {"prompt_tokens": 70, "completion_tokens": 8}}

    def fake_post(url, **kw):
        sent.append((url, kw))
        return Resp()

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(config, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "USAGE", {"calls": 0, "input_tokens": 0, "output_tokens": 0, "capped": False})

    assert llm.fallback("paise kat gaye 98765 wale account se") == ("dispute", 0.9)
    url, kw = sent[0]
    assert url.endswith("/chat/completions") and kw["headers"]["Authorization"] == "Bearer test-key"
    assert "98765" not in str(kw["json"]["messages"]) and kw["json"]["max_completion_tokens"] <= 60
    assert llm.USAGE == {"calls": 1, "input_tokens": 70, "output_tokens": 8, "capped": False}
