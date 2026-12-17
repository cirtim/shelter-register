# Shelter Register

A local web application for animal intake, health checks and adoption decisions. Staff can track several applications for one animal and record a single placement.

**Group 4301BDA · Topic 17**  
Python 3.12 · Flask · SQLite

![Animal register with status counts, search and intake form](docs/desk.png)

## How placement works

1. Register a dog or cat and open its file by ID.
2. Record a health decision. An application can wait during a hold, but only the latest check can clear an animal.
3. Register an applicant and record prior pet care experience. This prototype requires experience for animals under six months at intake.
4. Approve an eligible request. The transaction creates a dated receipt and closes competing requests. A declined request keeps its original outcome.

![Animal file showing health checks and a pending adoption request](docs/pet.png)

## Architecture

| Module | Responsibility |
| --- | --- |
| [app.py](app.py) | HTTP requests, form tokens, session messages and rendering |
| [domain.py](domain.py) | Immutable records and interchangeable placement rules |
| [shelter.py](shelter.py) | SQLite schema, queries and transactional decisions |
| [templates/desk.html](templates/desk.html) | Register, animal file and decision forms |

[Use cases](docs/Models/scope.png) · [Initial model](docs/Models/initial.png) · [Class diagram](docs/Models/design.png) · [Components](docs/Models/components.png) · [PlantUML sources](docs/Models/)

## Setup

Use synthetic data only. This local demonstration has no login or role enforcement. Keep it on loopback. A new process invalidates old form tokens, so reload the page after restarting.

### Windows PowerShell
Open the extracted Shelter folder and run

    py -3.12 -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe demo.py

### macOS or Linux
From the extracted Shelter directory run

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python demo.py

Visit http://127.0.0.1:5055 and stop the process with Ctrl+C. demo.py uses disposable example records. Replace demo.py with app.py to keep records in shelter.db across restarts. Stop the process before copying that file for backup. To restore, keep the current file separately and copy the backup into the same folder under the original name.

## Demo
Open Milo. Register a first-time carer with a unique email, add a request and try approving it. The intake age is four months, so the policy blocks this. Approve Alex Example instead. Check the receipt and Closed state on the rival application. Open Oreo to record a new medical decision. Try the Ready filter and a partial name search.

## Reproduction
Use the virtual environment Python from the commands above in place of python below. Tests create temporary databases. Run without the -O option.

    python test_app.py
    python test_filters.py
    python test_race.py
    python -m pip install radon==6.0.1
    python metrics.py

The extra browser test uses Playwright and a local Chromium executable. Keep port 5123 free and run these commands from the Shelter directory. The test starts its own temporary server.

    python -m pip install playwright
    python -m playwright install chromium
    python browser_test.py

results.txt and metrics.txt are captured outputs. The metric script covers domain.py. LCOM1 counts direct field references, not transitive method calls. DIT includes ABC and omits object. An approval runs inside BEGIN IMMEDIATE. Approval is final, and an applicant can file only once per animal. Ages are intake estimates in months. Applications are allowed before clearance. A newer hold blocks approval.

## Verification evidence

[Acceptance test log](results.txt) · [Domain measurements](metrics.txt)

The race test opens independent connections for two competing approvals and checks both application states and the placement count. The browser test uses a separate database and restarts the server before checking the saved receipt.
