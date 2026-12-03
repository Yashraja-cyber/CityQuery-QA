# CityQuery QA

**Catching silent data errors that type and range checks miss.**

Every row in a database can look valid and still be wrong. A population typed as `230,300` instead of `2,303,000` is a positive integer, so it passes a type check and a range check. This project shows how to catch that kind of mistake with six repeatable SQL checks that compare records against a known reference snapshot and reconcile the totals. A Streamlit dashboard and a CSV export show the evidence.

Built by **Yaswanth Rajamaniekam** ([GitHub](https://github.com/Yashraja-cyber)).

## What I built and what I adapted

| Part | Files | Source |
| --- | --- | --- |
| Six SQL data-quality checks, CLI and exit codes | `quality_checks.py` | Mine |
| Controlled defect demo (Houston typo) and CSV report | `quality_checks.py`, `sample-defect-report.csv` | Mine |
| QA dashboard with SQL inspection and CSV download | `app.py` | Mine |
| Query assistant (LlamaIndex router, SQL and document tools, Milvus, Codex validation) | `pages/1_Query_Assistant.py`, `tools.py`, `workflow.py`, `notebook.ipynb` | Adapted from the AI Engineering Hub tutorial (MIT) |
| Six-city sample database | `city_database.sqlite` | From the same tutorial |

I extended an existing open-source RAG and SQL router with a data-quality layer. I made small changes to the adapted assistant page: I removed a placeholder trust-score display that showed a random number, and I made its custom SQL box read-only and limited to a single `SELECT`.

## Try the QA demo

You need Python 3.12 or newer. The checks use the built-in SQLite driver, so they run offline with no installation and no API key.

```sh
python quality_checks.py
python quality_checks.py --demo-defect --csv defect-report.csv
```

The first command passes all six checks. The second changes Houston's population in memory and reports four passes and two failures. Use a new filename for each CSV export, because the command refuses to overwrite an existing file.

| What changes | Expected | Observed in defect demo |
| --- | ---: | ---: |
| Houston population | 2,303,000 | 230,300 |
| Sum of all six populations | 18,324,770 | 16,252,070 |

Both values are positive integers, so a type or range check alone misses the typo. Looking up the record against its reference value catches the changed row. Reconciling the total shows how far the error spreads into the dataset. A saved copy of this output is in [`sample-defect-report.csv`](sample-defect-report.csv).

### Exit codes

| Code | Meaning |
| --- | --- |
| 0 | All checks passed |
| 1 | At least one check failed (this includes the intentional defect demo) |
| 2 | The run could not complete (for example, the CSV file already exists) |

These make the script usable in a CI step or a scheduled job.

## The six checks

| Check | Passing result |
| --- | --- |
| City row count | 6 rows in the sample |
| Missing city or state | 0 rows with a null, empty or whitespace-only name |
| Duplicate city/state groups | 0 duplicate pairs after trimming whitespace and lowercasing |
| Invalid populations | 0 null, non-integer or non-positive values |
| Houston lookup | Houston, Texas has a population of 2,303,000 |
| Population reconciliation | The six records sum to 18,324,770 |

The expected values belong to the bundled tutorial snapshot. They are reference values for regression testing, not current census figures.

## Design choices

- **The source database is never modified.** The checks open the file read-only, copy it into an in-memory SQLite database, and run everything against the copy. The defect demo edits only that copy.
- **Whitespace is trimmed before comparing.** The missing-value and duplicate checks trim tabs, newlines and spaces first, so `"Houston "` and `"houston"` count as the same city.
- **Type checking uses SQLite's own `typeof()`.** SQLite stores whatever you give it, so the population check confirms each value really is an integer.
- **Each check pairs an expected value with its SQL.** The dashboard shows the exact query behind every result, so a reviewer can verify it.

## Browser dashboard

To use the QA dashboard on its own, install Streamlit and launch it from this folder.

```sh
python -m pip install "streamlit>=1.47.1,<2"
python -m streamlit run app.py
```

The home page shows the check results, a toggle for the Houston typo, the SQL behind each check, and a CSV download.

## Optional query assistant

The sidebar page **Query Assistant** is the tutorial's AI workflow. It routes a question to either a natural-language-to-SQL tool over the city table or a semantic search over documents you upload. It needs more setup than the QA demo:

```sh
uv sync --locked
uv run streamlit run app.py
```

- Python 3.12 and [uv](https://docs.astral.sh/uv/) are required.
- Chat needs an **OpenRouter API key**, entered in the sidebar. The embedding model downloads on first use.
- Document search needs a running [Milvus](https://milvus.io/docs/install_standalone-docker.md) server at `http://localhost:19530`.
- A **Cleanlab Codex key** is optional and adds a trust score to document answers. Without it, document answers show "not available" instead of a score.
- API keys are typed into the app at run time. None are stored in this repository.

The page also has a database viewer with charts and a SQL box. The SQL box accepts a single `SELECT` statement and opens the database read-only.

A diagram of the router workflow is in [`docs/workflow_all_flows.html`](docs/workflow_all_flows.html).

## Project layout

```
app.py                      QA dashboard (Streamlit entry point)
quality_checks.py           Six checks, defect demo, CSV report, CLI
pages/1_Query_Assistant.py  Query assistant page (adapted)
tools.py, workflow.py       Router tools and workflow (adapted)
city_database.sqlite        Six-city sample database
sample-defect-report.csv    Saved output of the defect demo
notebook.ipynb              Reference notebook (adapted)
docs/                       Workflow diagram
pyproject.toml, uv.lock     Dependencies
LICENSE                     MIT, including the upstream notice
```

## Limitations

- The dataset is six rows, so this is a demonstration of the technique, not a production monitor.
- The reference values are hard-coded in `quality_checks.py`. A real system would load them from a controlled source.
- The assistant's answers depend on the language model and are not covered by the QA checks.

## Credits and license

The SQL checks, defect demo, CSV report and QA dashboard were written by Yaswanth Rajamaniekam. The upstream MIT license notice is kept in [`LICENSE`](LICENSE).
