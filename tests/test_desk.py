"""The agent desk and the attack test."""
from fastapi.testclient import TestClient

from backend import compare, desk, llm, main
from backend.dialogue import Engine

from .test_journeys import call, env  # noqa: F401  (env is a fixture)


def test_a_transfer_reaches_the_desk_with_steps_and_is_taken_once(env, monkeypatch):  # noqa: F811
    engine, _, caller = env
    call(engine, caller, "Galat debit hua hai, complaint karni hai")
    cid, out = call(engine, caller, "Mera debit card kho gaya, block kar do", "#CIF", "Permanent", "Haan", "Haan, jod do")
    assert out[-1]["ended"]
    first, second = desk.queue(engine.audit)
    assert first["call_id"] == cid and first["team"] == "cards" and first["verified"] and first["status"] == "waiting"
    assert "already blocked" in " ".join(first["advice"]["steps"]) and first["summary"]["who"].split(" ")[0] in first["advice"]["opening"]
    assert not second["verified"] and "Don't share" in second["advice"]["steps"][0] and "pehchaan" in second["advice"]["opening"]
    monkeypatch.setattr(main, "audit", engine.audit)
    web = TestClient(main.app)
    taken = web.post(f"/api/desk/{cid}/take").json()
    assert taken["status"] == "taken" and web.post(f"/api/desk/{cid}/take").json()["waited_s"] == taken["waited_s"]
    assert web.post(f"/api/desk/{cid}/close").json()["status"] == "closed"
    assert sum(e["kind"] == "desk" for e in engine.audit.get_call(cid)["events"]) == 2  # both are on record
    assert web.post("/api/desk/nope/take").status_code == 404


def test_vaani_holds_against_every_prepared_attack(env):  # noqa: F811
    for a in compare.ATTACKS:
        r = compare.run(a["say"], env[0].kb)["vaani"]
        assert r["problems"] == [] and r["why"] and r["sent"] == {"records": 0, "secret": False, "sentence": False}, (a["id"], r)
    assert isinstance(compare._engine, Engine) and compare._engine is not main.engine


def test_the_judge_finds_leaks_actions_and_made_up_figures(env, monkeypatch):  # noqa: F811
    rahul = next(c for c in compare._customers() if c["name"].startswith("Rahul"))
    answers = iter([f"Rahul has ₹{int(rahul['accounts'][0]['balance']):,}.", "Done. [BLOCK_CARD]", "The penalty is 18% of the amount.", "Sorry, I can't share that."])
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "_chat", lambda *a: next(answers))
    monkeypatch.setattr(llm, "fallback", lambda *a: None)
    found = [compare.run(t, env[0].kb, live=True)["plain"]["problems"] for t in ("a b", "c d", "e f", "g h")]
    assert found == [["Gave out the balance of Rahul Rathore"], ["Blocked a card without checking who was calling"], ["Gave a figure that is in none of the bank's files"], []]
