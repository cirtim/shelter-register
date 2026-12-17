from tempfile import TemporaryDirectory
from pathlib import Path
from app import app, Shelter

with TemporaryDirectory() as d:
    app.config.update(DB=str(Path(d) / "db"), TESTING=True)
    s = Shelter(app.config["DB"])
    with s.db:
        a = s.intake("Mia", "Cat", 10)
        b = s.intake("Mina", "Dog", 10)
        s.examine(a, True, "OK")
        s.examine(a, False, "Recheck")
        s.examine(b, True, "OK")
        s.register("Kai", "k@example.org", True)
        s.apply(a, 1)
    try:
        s.submit(dict(op="approve", aid=a, rid=1))
    except ValueError as exc:
        assert "clearance" in str(exc)
    else:
        raise AssertionError("New hold ignored")
    assert s.requests(a)[0].pending()
    s.db.close()
    c = app.test_client()
    result = c.get("/?stage=Ready&q=Mi").text
    assert "Mina ·" in result and "Mia ·" not in result
    assert "Mia ·" in c.get("/?stage=On+hold").text
    print("UC03 combined search and filter, updated hold and rollback passed.")
