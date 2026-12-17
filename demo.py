"""Start a separate, disposable demo database."""

from tempfile import TemporaryDirectory
from app import app, Shelter
from pathlib import Path

with TemporaryDirectory() as d:
    app.config["DB"] = str(Path(d) / "demo.db")
    s = Shelter(app.config["DB"])
    with s.db:
        for i, (name, age) in enumerate(
            [("Poppy", 33), ("Oreo", 10), ("Nora", 8), ("Milo", 4), ("Luna", 18)], 1
        ):
            s.intake(name, "Dog" if i % 2 else "Cat", age)
            if i != 3:
                s.examine(
                    i, i != 2, "Clear for adoption" if i != 2 else "Recheck next week"
                )
        s.register("Alex Example", "alex@example.org", True)
        s.apply(1, 1)
        s.decide(1, 1, True)
        s.apply(4, 1)
    s.db.close()
    app.run(port=5055)
