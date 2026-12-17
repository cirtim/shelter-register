import os, secrets, sqlite3
from pathlib import Path
from flask import Flask, render_template, request, redirect, flash, session, abort
from shelter import Shelter, rule_for

app = Flask(__name__)
app.secret_key = secrets.token_bytes(32)
app.config.update(
    DB=os.getenv("SHELTER_DB", str(Path(__file__).with_name("shelter.db"))),
    SESSION_COOKIE_SAMESITE="Strict",
    MAX_CONTENT_LENGTH=16384,
    TRUSTED_HOSTS=["localhost", "127.0.0.1"],
)


@app.route("/", methods=["GET", "POST"])
def index():
    s = Shelter(app.config["DB"])
    try:
        if request.method == "POST":
            f = request.form
            if not session.get("token") or f.get("token") != session["token"]:
                abort(403)
            aid = f.get("aid", type=int) or 0
            try:
                aid = s.submit(f)
                flash("Record saved.", "success")
            except sqlite3.IntegrityError:
                flash("Email or application already registered.", "error")
            except (ValueError, KeyError, OverflowError) as e:
                flash(
                    (
                        str(e)
                        if isinstance(e, ValueError)
                        and not str(e).startswith("invalid literal")
                        else "Check the form fields."
                    ),
                    "error",
                )
            except sqlite3.OperationalError:
                flash("Storage unavailable. Please retry.", "error")
            return redirect("/?id=" + str(aid) if aid else "/")
        session.setdefault("token", secrets.token_urlsafe())
        pets = s.animals()
        status = {p.id: s.status(p.id) for p in pets}
        q = request.args.get("q", "").strip().casefold()
        stage = request.args.get("stage", "")
        matches = [
            p
            for p in pets
            if q in (p.label() + p.species).casefold()
            and (not stage or stage == status[p.id])
        ]
        selected = next(
            (p for p in pets if p.id == request.args.get("id", type=int)), None
        )
        return render_template(
            "desk.html",
            pets=pets,
            matches=matches,
            pet=selected,
            status=status,
            people={p.id: p for p in s.people()},
            s=s,
            rule=rule_for,
            stage=stage,
        )
    finally:
        s.db.close()


if __name__ == "__main__":
    app.run(port=5055)
