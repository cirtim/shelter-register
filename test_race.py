"""Start competing approvals against independent SQLite connections."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from tempfile import TemporaryDirectory
from pathlib import Path
from shelter import Shelter


def run(path):
    s = Shelter(path)
    try:
        with s.db:
            pet = s.intake("Indigo", "Cat", 6)
            s.examine(pet, True, "Clear")
            for n in (1, 2):
                s.register(f"Person {n}", f"p{n}@example.org", False)
                s.apply(pet, n)
        barrier = Barrier(2)

        def approve(rid):
            other = Shelter(path)
            try:
                barrier.wait(timeout=5)
                other.submit(dict(op="approve", aid=pet, rid=rid))
                return "approved"
            except ValueError as e:
                assert "already adopted" in str(e)
                return "blocked"
            finally:
                other.db.close()

        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(approve, [1, 2])) == ["approved", "blocked"]
        assert sorted(r.status for r in s.requests(pet)) == ["Approved", "Closed"]
        assert len(s.all("select * from adoption")) == 1
    finally:
        s.db.close()


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        for i in range(25):
            run(Path(d) / f"{i}.db")
    print("25/25 races: one approved, one blocked, one placement.")
