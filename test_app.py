"""One ordered acceptance scenario. Always uses a disposable database."""

import tempfile
from pathlib import Path
from app import app, Shelter
from domain import Animal, JuniorRule, StandardRule, rule_for


def run():
    assert rule_for(Animal(1, "Cat", "Cat", 5)) is JuniorRule
    assert rule_for(Animal(2, "Dog", "Dog", 6)) is StandardRule
    with tempfile.TemporaryDirectory() as d:
        app.config.update(TESTING=True, DB=str(Path(d) / "test.db"))
        client = app.test_client()
        client.get("/")
        with client.session_transaction() as sess:
            token = sess["token"]

        def check(n, expected, op="", url="/", **kw):
            if op:
                res = client.post(
                    "/",
                    data=dict(op=op, token=token, aid=1, **kw),
                    follow_redirects=True,
                )
            else:
                res = client.get(url)
            assert res.status_code == 200 and expected in res.text, (n, res.text[:650])
            print(n, expected)

        check(1, "Pip · #001", "intake", name="Pip", species="Cat", months=0)
        check(2, "Pip · #001", url="/?q=pIP")
        check(3, "0–360", "intake", name="Old", species="Dog", months=361)
        check(4, "Record saved", "person", name="Mae", email="m@example.org")
        check(5, "already registered", "person", name="Mae", email="M@example.org")
        check(6, "Pending", "apply", pid=1)
        check(7, "clearance first", "approve", rid=1)
        check(8, "Exam OK", "health", result="Ready", note="Exam OK")
        check(9, "prior pet care experience", "approve", rid=1)
        check(
            10,
            "Record saved",
            "person",
            name="Sam",
            email="s@example.org",
            experience="on",
        )
        check(11, "Record saved", "apply", pid=2)
        check(12, "Declined", "decline", rid=1)
        check(13, "Placement #2", "approve", rid=2)
        check(14, "already adopted", "apply", pid=1)
        client = app.test_client()
        check(15, "Placement #2", url="/?id=1")
        s = Shelter(app.config["DB"])
        with s.db:
            pet = s.intake("Max", "Dog", 360)
            s.examine(pet, True, "OK")
            s.apply(pet, 1)
            s.apply(pet, 2)
            s.decide(pet, 3, True)
            assert [r.status for r in s.requests(pet)] == ["Approved", "Closed"]
        s.db.close()
        check(16, "Closed", url="/?id=2")
        assert client.post("/", data={"op": "apply"}).status_code == 403


if __name__ == "__main__":
    run()
