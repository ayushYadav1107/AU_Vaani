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
