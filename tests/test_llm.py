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
    assert url.startswith("https://api.openai.com/") and "reasoning_effort" not in kw["json"]
    assert llm.USAGE == {"calls": 1, "input_tokens": 70, "output_tokens": 8, "capped": False}


def test_groq_uses_its_own_key_and_leaves_room_to_think(monkeypatch):
    import httpx
    sent = []

    class Resp:
        status_code = 200

        def raise_for_status(self):
            if self.status_code != 200:
                raise httpx.HTTPStatusError("429 Too Many Requests", request=None, response=None)

        def json(self):
            return {"choices": [{"message": {"content": '{"intent": "summary", "confidence": 0.82}'}}], "usage": {"prompt_tokens": 180, "completion_tokens": 60}}

    monkeypatch.setattr(httpx, "post", lambda url, **kw: sent.append((url, kw)) or Resp())
    monkeypatch.setattr(config, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(config, "GROQ_API_KEY", "")
    assert not llm.available()  # no key: rules only, and nothing is sent
    monkeypatch.setattr(config, "GROQ_API_KEY", "groq-test")
    monkeypatch.setattr(llm, "USAGE", {"calls": 0, "input_tokens": 0, "output_tokens": 0, "capped": False})

    assert llm.fallback("account details 123456") == ("summary", 0.82)
    url, kw = sent[0]
    assert url == "https://api.groq.com/openai/v1/chat/completions" and kw["headers"]["Authorization"] == "Bearer groq-test"
    assert kw["json"]["reasoning_effort"] == "low" and kw["json"]["max_completion_tokens"] > 300 and "123456" not in str(kw["json"])

    monkeypatch.setattr(Resp, "status_code", 429)  # free limit used up
    assert llm.fallback("account details") is None  # back to the rules: she asks again
