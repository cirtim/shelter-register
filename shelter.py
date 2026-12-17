from datetime import date
import sqlite3
from domain import Animal, Applicant, Application, Adoption, HealthCheck, rule_for

SCHEMA = """
CREATE TABLE IF NOT EXISTS animal(id INTEGER PRIMARY KEY,name TEXT,species TEXT,months INTEGER);
CREATE TABLE IF NOT EXISTS applicant(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE COLLATE NOCASE,experience INTEGER);
CREATE TABLE IF NOT EXISTS health(id INTEGER PRIMARY KEY,animal REFERENCES animal(id),cleared INTEGER,note TEXT);
CREATE TABLE IF NOT EXISTS request(id INTEGER PRIMARY KEY,animal REFERENCES animal(id),applicant REFERENCES applicant(id),status TEXT, UNIQUE(animal,applicant));
CREATE TABLE IF NOT EXISTS adoption(animal INTEGER PRIMARY KEY REFERENCES animal(id),request INTEGER UNIQUE REFERENCES request(id),date TEXT);
"""


class Shelter:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("pragma foreign_keys=ON")
        self.db.executescript(SCHEMA)

    def all(self, sql, *params):
        return self.db.execute(sql, params).fetchall()

    def one(self, sql, *params):
        rows = self.all(sql, *params)
        if not rows:
            raise ValueError("Record not found.")
        return rows[0]

    def animals(self):
        return [Animal(*r) for r in self.all("select * from animal order by id desc")]

    def people(self):
        return [
            Applicant(*r) for r in self.all("select * from applicant order by name")
        ]

    def checks(self, aid):
        return [
            HealthCheck(*r)
            for r in self.all(
                "select animal,cleared,note from health where animal=? order by id desc",
                aid,
            )
        ]

    def requests(self, aid):
        return [
            Application(*r)
            for r in self.all("select * from request where animal=?", aid)
        ]

    def placement(self, aid):
        rows = self.all("select * from adoption where animal=?", aid)
        return Adoption(*rows[0]) if rows else None

    def status(self, aid):
        if self.placement(aid):
            return "Adopted"
        checks = self.checks(aid)
        return checks[0].status() if checks else "Intake"

    def open_pet(self, aid):
        pet = Animal(*self.one("select * from animal where id=?", aid))
        if self.placement(aid):
            raise ValueError("Animal already adopted.")
        return pet

    def intake(self, name, species, months):
        pet = Animal(0, name.strip(), species, int(months))
        pet.validate()
        return self.db.execute(
            "insert into animal(name,species,months) values(?,?,?)",
            (pet.name, species, pet.months),
        ).lastrowid

    def register(self, name, email, experience):
        person = Applicant(0, name.strip(), email.strip().lower(), experience)
        person.validate()
        self.db.execute(
            "insert into applicant(name,email,experience) values(?,?,?)",
            (person.name, person.email, experience),
        )

    def examine(self, aid, cleared, note):
        self.open_pet(aid)
        check = HealthCheck(aid, cleared, note.strip())
        check.validate()
        self.db.execute(
            "insert into health(animal,cleared,note) values(?,?,?)",
            (aid, cleared, check.note),
        )

    def apply(self, aid, pid):
        self.open_pet(aid)
        self.one("select id from applicant where id=?", pid)
        self.db.execute(
            "insert into request(animal,applicant,status) values(?,?,'Pending')",
            (aid, pid),
        )

    def decide(self, aid, rid, approve):
        pet = self.open_pet(aid)
        req = Application(
            *self.one("select * from request where id=? and animal=?", rid, aid)
        )
        req.require_pending()
        if not approve:
            self.db.execute("update request set status='Declined' where id=?", (rid,))
            return
        person = Applicant(
            *self.one("select * from applicant where id=?", req.applicant)
        )
        checks = self.checks(aid)
        rule_for(pet)(pet, person, checks[0] if checks else None).verify()
        placement = Adoption(aid, rid, date.today().isoformat())
        self.db.execute("insert into adoption values(?,?,?)", placement.record())
        self.db.execute("update request set status='Approved' where id=?", (rid,))
        self.db.execute(
            "update request set status='Closed' where animal=? and status='Pending'",
            (aid,),
        )

    def submit(self, f):
        # Lock before reading eligibility so two decisions cannot race.
        with self.db:
            self.db.execute("begin immediate")
            op = f["op"]
            if op == "intake":
                return self.intake(f["name"], f["species"], f["months"])
            aid = int(f.get("aid", 0))
            if op == "person":
                self.register(f["name"], f["email"], "experience" in f)
            elif op == "health":
                self.examine(aid, f["result"] == "Ready", f["note"])
            elif op == "apply":
                self.apply(aid, int(f["pid"]))
            elif op in ("approve", "decline"):
                self.decide(aid, int(f["rid"]), op == "approve")
            else:
                raise ValueError("Unknown action.")
            return aid
