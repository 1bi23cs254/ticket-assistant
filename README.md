# Support Ticket Assistant

An AI-assisted support desk tool built in Python. A support ticket comes in as free text. A machine learning model predicts which **queue** (team) it belongs to, and the result is meant to be served through a REST API, enriched by an LLM (summary, urgency suggestion, draft reply) and stored in an **Oracle Database**.

> **Project status:** the data analysis, model training/evaluation and local Oracle setup are done. The API, LLM integration and PL/SQL parts are in progress. See [Status](#status).

---

## Status

| Part                                                                              | State                        |
| --------------------------------------------------------------------------------- | ---------------------------- |
| Python environment and project structure                                          | Done                         |
| Data exploration (`notebooks/01_explore.ipynb`)                                   | Done                         |
| Queue classifier: training, evaluation, tuning (`notebooks/02_train_model.ipynb`) | Done                         |
| Oracle Database Free running locally in Docker, connection from Python tested     | Done                         |
| Oracle `tickets` table                                                            | In progress (script written) |
| FastAPI REST service (`/tickets`)                                                 | Planned                      |
| LLM step: summary, urgency suggestion, draft reply                                | Planned                      |
| PL/SQL stored procedure (ticket counts per queue)                                 | Planned                      |
| Tests, screenshots, demo                                                          | Planned                      |

---

## Tech stack

| Area            | Tools                                                                   |
| --------------- | ----------------------------------------------------------------------- |
| Language        | Python 3.14                                                             |
| Data and ML     | pandas, scikit-learn (TF-IDF + Logistic Regression), joblib, matplotlib |
| Notebooks       | Jupyter in VS Code                                                      |
| Database        | Oracle Database Free (Docker), `python-oracledb` (Thin mode)            |
| API (planned)   | FastAPI                                                                 |
| GenAI (planned) | LLM API with prompt templates                                           |
| Config          | `python-dotenv` (`.env` for secrets)                                    |

---

## Architecture

```
ticket text
    |
    v
[ FastAPI service ]  (planned)
    |-- TF-IDF + Logistic Regression  -> predicted queue + confidence   (done: trained model)
    |-- LLM                           -> summary, urgency, draft reply  (planned)
    '-- Oracle Database               -> stores the ticket and results  (database ready)
```

---

## Dataset

- **Source:** Hugging Face dataset [`Tobi-Bueck/customer-support-tickets`](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets), released under CC BY-NC 4.0 (non-commercial use, attribution required).
- **Size:** 20,000 tickets, 15 columns (`subject`, `body`, `answer`, `type`, `queue`, `priority`, `language`, `tag_1` to `tag_8`).
- **Languages:** English and German. I kept the **11,923 English tickets** (see [Design decisions](#design-decisions)).
- **Target:** `queue`, with 10 classes that are quite uneven.

| Queue                           | Tickets (English subset) |
| ------------------------------- | ------------------------ |
| Technical Support               | 3,412                    |
| Product Support                 | 2,232                    |
| Customer Service                | 1,859                    |
| IT Support                      | 1,391                    |
| Billing and Payments            | 1,302                    |
| Returns and Exchanges           | 582                      |
| Service Outages and Maintenance | 442                      |
| Sales and Pre-Sales             | 330                      |
| Human Resources                 | 205                      |
| General Inquiry                 | 168                      |

The dataset file is not committed to this repository. Download the CSV from the link above and save it as `data/dataset-for-ticket-assistant.csv`.

---

## Method

1. **Exploration.** Checked the shape, columns, missing values, language mix and class balance.
2. **Cleaning.** Filled missing `subject` and `body` values with empty strings, built one `text` column from subject + body, removed empty and duplicate texts (none were found in the English subset). Text cleaning was kept deliberately light, because TF-IDF already lowercases and tokenizes.
3. **Split.** 80/20 train/test split, stratified by queue so rare queues appear in both parts (9,538 training and 2,385 test tickets, `random_state=42`).
4. **Model.** A scikit-learn `Pipeline`:
   - `TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2)`: turns text into word and phrase scores
   - `LogisticRegression(class_weight="balanced")`: learns word weights per queue; the class weighting compensates for the uneven queues
5. **Baseline.** A "model" that always predicts the most common queue scores **28.6%**. The real model has to beat this.
6. **Tuning.** Regularization strength `C` was tuned with 3-fold cross-validation on the **training set only** (`GridSearchCV`, grid `[5, 10, 20, 50]`, scoring on macro F1). Best value: `C = 50`.
7. **Final evaluation.** One check on the held-out test set, reporting accuracy, per-class precision/recall/F1 and a confusion matrix.

---

## Results: queue classifier

| Model                                                       | Test accuracy | Test macro F1 |
| ----------------------------------------------------------- | ------------- | ------------- |
| Baseline (always predict Technical Support)                 | 0.286         | n/a           |
| Logistic Regression, `C = 1` (first attempt)                | 0.449         | 0.436         |
| **Logistic Regression, `C = 50` (cross-validation choice)** | **0.551**     | **0.536**     |

Cross-validated macro F1 for the chosen setting was 0.497.

**Per-class results (final model, test set)**

| Queue                           | Precision | Recall   | F1       | Test tickets |
| ------------------------------- | --------- | -------- | -------- | ------------ |
| Billing and Payments            | 0.80      | 0.80     | 0.80     | 260          |
| Customer Service                | 0.44      | 0.49     | 0.46     | 372          |
| General Inquiry                 | 0.65      | 0.32     | 0.43     | 34           |
| Human Resources                 | 0.75      | 0.51     | 0.61     | 41           |
| IT Support                      | 0.51      | 0.45     | 0.48     | 278          |
| Product Support                 | 0.48      | 0.50     | 0.49     | 447          |
| Returns and Exchanges           | 0.60      | 0.46     | 0.52     | 116          |
| Sales and Pre-Sales             | 0.43      | 0.33     | 0.38     | 66           |
| Service Outages and Maintenance | 0.63      | 0.57     | 0.60     | 88           |
| Technical Support               | 0.56      | 0.61     | 0.59     | 683          |
| **Macro average**               | **0.59**  | **0.50** | **0.54** | 2,385        |

Confusion matrix: [`docs/confusion_matrix.png`](docs/confusion_matrix.png)

**What the results show**

- The model reaches about 55% accuracy on 10 classes, nearly double the 28.6% baseline.
- **Billing and Payments** is the easiest queue (F1 0.80), because its vocabulary is distinctive.
- Errors concentrate among **Technical Support, Customer Service, Product Support and IT Support**. These queues cover overlapping kinds of problems, so a single ticket could often reasonably go to more than one of them. This is partly a property of the labels, not only of the model.
- Small classes (General Inquiry with 34 test tickets, Human Resources with 41) give noisy scores, because one ticket changes their F1 noticeably.

<!-- TODO: after viewing docs/confusion_matrix.png from the FINAL model, add the exact biggest confusion pairs here. -->

---

## Findings: priority is not predictable from the text

I first trained the same pipeline to predict `priority` (low, medium, high) and checked whether it was learnable.

- Test accuracy was 0.346 against a 0.415 baseline, and macro F1 was **about 0.33** (0.326 at `C = 1`, 0.333 at `C = 5`). For three classes, this is chance level.
- Priority barely varies with ticket `type`: the share of high-priority tickets is 34 to 44% in every type.
- Priority does vary with queue (for example 70% of _Service Outages and Maintenance_ tickets are high, against 17% of _General Inquiry_), but that alone only gives a weak signal.

**Planned design:** the ML model predicts the **queue** only. Urgency will be suggested by the LLM step (stored in a separate `ai_urgency` column, labelled as an LLM suggestion, and not scored against the noisy dataset labels).

---

## Design decisions

| Decision                       | Why                                                                                                                           | Alternative not chosen                                                                                                                                   |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| English tickets only           | TF-IDF counts words, so the same idea in two languages looks like unrelated words                                             | A multilingual embedding model, or two separate models: heavier and more work for a small project                                                        |
| TF-IDF + Logistic Regression   | Fast, works well on sparse text, gives class probabilities (used as a confidence score) and its word weights can be inspected | Naive Bayes (usually slightly weaker), linear SVM (no easy probabilities), Random Forest (poor on sparse text), transformers/BERT (heavy for this scope) |
| `class_weight="balanced"`      | The largest queue has about 20 times more tickets than the smallest                                                           | Resampling the data                                                                                                                                      |
| Macro F1 as the main metric    | Treats every queue equally, so rare queues are not hidden by the big ones                                                     | Plain accuracy                                                                                                                                           |
| Cross-validation to tune `C`   | Keeps the test set unseen until the final check                                                                               | Choosing `C` from test scores (optimistic)                                                                                                               |
| Oracle Database Free in Docker | Matches the Oracle ecosystem and runs locally without a cloud account                                                         | Oracle Cloud Autonomous Database, MySQL                                                                                                                  |

**A note on honesty:** an early comparison of several `C` values used the test scores (`C = 0.1, 0.5, 1, 5` gave test accuracies 0.349, 0.412, 0.449, 0.519). I then switched to cross-validation for the real choice. Because the test set was looked at during that early exploration, the final 0.551 should be read as "about 55%".

---

## Database design

The `tickets` table (script: `app/create_tables.py`):

```sql
CREATE TABLE tickets (
    ticket_id          NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subject            VARCHAR2(500),
    body               CLOB NOT NULL,
    predicted_queue    VARCHAR2(100) NOT NULL,
    queue_confidence   NUMBER(5,4),
    ai_urgency         VARCHAR2(10),
    ai_urgency_reason  VARCHAR2(500),
    ai_summary         VARCHAR2(1000),
    ai_reply           CLOB,
    created_at         TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT chk_ai_urgency CHECK (ai_urgency IN ('low', 'medium', 'high'))
);
```

- An identity column generates ticket IDs, a `CLOB` holds long text, and a `CHECK` constraint stops the database accepting unexpected urgency values.
- The queue is stored as text. A normalized design with a separate `queues` table and a foreign key would be a sensible next step.

---

## Project structure

```
ticket-assistant/
  app/
    __init__.py
    db.py               # shared Oracle connection helper
    create_tables.py    # creates the tickets table
  data/                 # dataset CSV (not committed)
  docs/
    confusion_matrix.png
  models/               # trained model file (not committed)
  notebooks/
    01_explore.ipynb
    02_train_model.ipynb
  prompts/              # LLM prompt templates (planned)
  .env                  # secrets (never committed)
  .gitignore
  README.md
```

---

## Getting started

**Requirements:** Python 3.12+ (developed on 3.14), Docker Desktop, VS Code (optional).

**1. Create the environment**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pandas scikit-learn joblib matplotlib ipykernel oracledb python-dotenv
```

**2. Start Oracle Database Free in Docker**

```bash
docker run -d --name oracle-free -p 1521:1521 \
  -e ORACLE_PASSWORD=<admin_password> \
  -e APP_USER=ticketapp \
  -e APP_USER_PASSWORD=<app_password> \
  -v oracle-volume:/opt/oracle/oradata \
  gvenzl/oracle-free:slim
```

Wait for the log line `DATABASE IS READY TO USE!` (`docker logs -f oracle-free`). After a restart, run `docker start oracle-free`.

**3. Configure secrets.** Create a `.env` file in the project root:

```
DB_USER=ticketapp
DB_PASSWORD=<app_password>
DB_DSN=localhost:1521/FREEPDB1
```

**4. Get the data and train the model.** Download the dataset (see [Dataset](#dataset)) into `data/`, then run `notebooks/02_train_model.ipynb` from top to bottom. This saves `models/queue_model.joblib`.

**5. Create the table**

```bash
python -m app.create_tables
```

---

## Limitations

- Queue accuracy is about 55%. Overlapping queue definitions limit what any text model can do with this data.
- English only.
- Small queues have too few test tickets for stable scores.
- Urgency is not predicted by a trained model. It will be an LLM suggestion for a human agent and has no measured accuracy.

## Next steps

- Build the FastAPI service and save predictions to Oracle.
- Add the LLM step with versioned prompt templates and a fixed output format.
- Add a PL/SQL procedure for ticket counts per queue.
- Add automated tests for the API.
- Try multilingual embeddings or a fine-tuned transformer, and merge overlapping queues to measure the effect.

---

## Acknowledgements

Dataset: [`Tobi-Bueck/customer-support-tickets`](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets) (CC BY-NC 4.0).
