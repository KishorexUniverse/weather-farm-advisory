# Weather Report & Farm Advisory

An AI-49 mini project for exploring historical weather readings and producing date-grounded farm work guidance using Python, Streamlit, Pandas and Groq.

## Dataset

`data/weather_daily.csv` is a synthetic, fictional dataset containing 180 rows across Ooty and Coimbatore (90 rows per location). It is not observed station data and should not be used for operational decisions. Required columns are:

`date, location, temp_max_c, temp_min_c, rain_mm, humidity_pct, wind_kmph`

Heavy rainfall is `rain_mm > 64.5 mm`; heat is `temp_max_c > 40 C`. Extreme values are checked for plausibility, while a 300 mm reading is accepted for the heavy-rain case and should be reviewed.

## Local setup

Python 3.11 or newer is recommended.

```powershell
cd "C:\ooty hackss\weather-farm-advisory"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Set `GROQ_API_KEY` in `.env`, or add `GROQ_API_KEY` to Streamlit Secrets. `GROQ_MODEL` defaults to `llama-3.3-70b-versatile`. Keep API keys out of source control.

## AI workflow

Pandas validates and filters uploaded or included data, computes weekly summaries, and creates local dated advisories. Groq receives only selected, aggregate weekly data for the historical summary and first seven selected advisory records for regional-language translation. Prompts are in `prompts/summary.txt` and `prompts/advisory.txt`.

AI output is checked for valid JSON shape and required fields. The app rejects summary text containing an ISO date outside the selected date set and rejects translation dates that do not exactly match the supplied advisory dates. Only historical uploaded/readings-derived data is used; the app does not predict future weather.

## Responsible AI checks

- No future-weather prediction or operational safety guarantee.
- Missing readings and invalid schemas are rejected.
- Source dates and readings are not invented by the app.
- Groq output is not trusted for date or factual correctness until validated.
- Translation quality must be reviewed before field use.
- Advisories are general and do not name or recommend specific chemicals.
- Synthetic data is clearly labeled and should not replace official forecasts or agronomist guidance.
- Uploaded confidential data should not be sent to Groq; only derived selected weekly/advisory payloads are sent.

## Tests

The test matrix is in `test-log.md`. Tests marked pending have not been executed. The project has not claimed a pass until actual run evidence is recorded.

## Prompt improvement

Compare prompt variants on the same selected data. Change one instruction at a time, verify date preservation and no chemical recommendations, and document before/after outputs and results in `test-log.md`. If output drifts, restore the stricter prompt and reduce payload or temperature.

## Streamlit deployment

Push the project to GitHub, create a Streamlit Community Cloud app from the repository, set the main file to `app.py`, and add `GROQ_API_KEY` under app Secrets (plus `GROQ_MODEL` if overriding). Confirm that `data/weather_daily.csv` is included. Add the deployed URL after deployment.

Live app: pending.
