# Last Resort Hotels

Group 10: Jeffrey Chen, Charlotte Ma, Dennis Zhu.

This repository contains the working staff application, populated SQLite database, reproducible database export, eight analytical queries, and milestone materials.

## Run the live application

From the repository folder:

```bash
python3 app.py
```

Open http://localhost:5000. Python 3 and its standard library are sufficient; no packages need installation.

The app reads `LastResortHotels.db`. Its primary workflow is: **Overview → reservation #1136 → Find eligible rooms → Harbor House / Main / East / room 101 → inspect room status history**. Matching uses the actual database to check sleeping capacity, room requirements, overlapping assignments and events, and room readiness. The result is a recommendation and does not create a booking.

The EdStem workspace also has all runnable files: https://edstem.org/us/courses/105050/workspaces/pmZJQgfRfU5JTtJxHwUNbaFjEc8e7I2K . There, run `python3 app.py` in Terminal, open **Network**, and select **0.0.0.0:5000**.

## Files

- `app.py`: working staff portal.
- `LastResortHotels.db`: populated SQLite database.
- `LastResortHotels_Database.sql`: schema and generated sample data.
- `LastResortHotels_Queries.sql`: eight analytical queries.
- `schema.md`: implemented schema description.
- `verify.py`: database verification.
- `milestone1_erd.pdf`, `milestone1_draft_analysis.pdf`: milestone 1 submissions.
- `wireframe_overview.png`, `wireframe_operations.png`: interface wireframes.

Data and people are fictional. The seeded activity spans January through June 2026, with some forward July reservations.
