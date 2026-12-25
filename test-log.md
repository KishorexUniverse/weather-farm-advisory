# Test log

Status values are "Pending" until the case is actually run and evidence is recorded.

| Case | Input/action | Expected | Actual | Pass/fail |
|---|---|---|---|---|
| 1 | Load included sample | 180 rows, 2 locations, preview renders | 180 rows across 2 locations; Streamlit AppTest completed with 0 exceptions; server returned HTTP 200 | Pass |
| 2 | CSV missing `rain_mm` | Clear missing-column error | Returned "Missing required columns: rain_mm" | Pass |
| 3 | Upload empty CSV | Clear empty-file error | Returned "The uploaded file is empty." | Pass |
| 4 | Unknown date format | Clear invalid/missing date error | Returned invalid/missing date validation error | Pass |
| 5 | Rain exactly 64.5 mm | Not heavy rainfall | Logic check returned `False` | Pass |
| 6 | Rain 64.6 mm | Heavy rainfall flag | Logic check returned `True` | Pass |
| 7 | Maximum temperature exactly 40 C | Not heat | Logic check returned `False` | Pass |
| 8 | Maximum temperature 41 C | Heat flag | Logic check returned `True` | Pass |
| 9 | Date range containing a missing day | Missing-day caveat or reduced available count | Pending | Pending |
| 10 | Rain 300 mm | Accepted, heavy-rain flag and extreme-reading caution | Validation accepted 300 mm; heavy-rain logic applies; extreme-caution UI rerun pending | Pending |
| 11 | Filter location and dates | Charts/tables contain only matching location and dates | Pending | Pending |
| 12 | CSV with a blank numeric reading | Missing-reading validation error | Returned "Missing or invalid date/readings found" | Pass |
| 13 | Tamil advisory translation | Required dates preserved exactly, valid text returned | Pending | Pending |
| 14 | Groq request with no API key | Clear configuration/API error | Pending | Pending |
| 15 | AI summary mentioning a date outside selection | Output rejected | Pending | Pending |
| 16 | API/network failure | Clear unavailable-or-invalid error, no crash | Pending | Pending |
| 17 | 501 mm rainfall | Range validation error | Returned invalid/extreme weather-range error | Pass |

## Prompt change and retest

Before: baseline prompts in `prompts/summary.txt` and `prompts/advisory.txt`.

After: pending.

Result: pending. Retest date preservation, out-of-range rejection and lack of specific chemical recommendations.
