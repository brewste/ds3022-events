# TODO: your project title

**Author:** TODO
**DS 3022 Data Project 4, Fall 2026**

> There is no interview for this project: this README is where you explain and defend your pipeline. Fill in the title, your name and every italic placeholder, then delete this note. Keep the headings: `kit/check_project.py` looks for them.

## How to run

_(replace: the exact commands, in order, from a fresh clone of your repository. A classmate will follow them on Thu 03 Dec without asking you. Include the virtual environment, the four terminals (emulator, `kit/stack.py create`, `kit/local_lambda.py`, `chalice local`), uploading files with `kit/doors.py`, the check and the tests:)_

```bash
cd project4
python kit/check_project.py
```

## Architecture

_(replace: a diagram (an image in docs/ or a text diagram) of reader files → bucket → trigger → `on_file` → your table(s) → routes, plus the error path (retries, dead-letter queue, redrive). Use your own names.)_

## Data model

| Pattern | Table | Partition key | Sort key | Operation |
|---|---|---|---|---|
| P1 building + day | access | `BLDG#<building_code>#<YYY-MM-DD>`| `<access_time>#<event_id>` | Query, oldest first |
| P2 user, newest first | access | `USER#<user_identity>` | `<access_time>#<event_id>` | Query, `ScanIndexForward=False`, `Limit = N` |
| P3 one event | access | `EVENT#<event_id>`| `EVENT` | GetItem |

**Example items**
For an event with ID B02-29-20261202193539-38c5, building B02, user asg3n, and access time 2026-12-02T19:35:39Z:

P1: 

- "PK": "BLDG#B02#2026-12-02"
- "SK": "2026-12-02T19:35:39Z#B02-29-20261202193539-38c5"

P2:

- "PK": "USER#asg3n"
- "SK": "2026-12-02T19:35:39Z#B02-29-20261202193539-38c5"

P3: 

- "PK": "EVENT#B02-29-20261202193539-38c5"
- "SK": "EVENT"


## Design decisions
(replace)
Answer each in 2-4 sentences, in your own words, with your own numbers.

1. **Keys.** _(replace: why these keys answer P1, P2 and P3 without a Scan. What does a write cost (how many items per event), and why is that worth it? Why was the starting key (event_key + access_time) not enough?)_
2. **Hot partitions.** _(replace: which partition gets the most writes at 08:30 on a Monday? What would you change if the university had 100 times more readers?)_
3. **Idempotency.** _(replace: what makes two events "the same"? What happens, item by item, on a re-uploaded file, a reader retry and an event repeated inside one file?)_
4. **Data errors vs infrastructure errors.** _(replace: which problems you record and return, which you let raise, and why. Give one example of each from your chaos round.)_
5. **Time.** _(replace: why you store UTC, what happens to an event at 00:30+01:00, and how late events (card C6) end up on the right day.)_
6. **Cost and limits.** _(replace: at 1 million events a day in files of 50 events, about how many Lambda invocations a month, and what they cost (use the AWS pricing page; cite it). How many DynamoDB writes does your design make, and what do they cost on demand? When would you stop using Lambda for this?)_

## Chaos round

| Card | Prediction | What I did | Numbers before → after | Explanation |
|---|---|---|---|---|
| C1 Same file twice | First upload adds events; second leaves counts unchanged. | `doors.py normal --files 1`, then `again uploads/A01-34/20261203T131207-085f.json` | A01 on 2026-12-03: 8 → 8; `/files` rows: 6 → 6; Lambda: 2 REPORTs | Re-uploading triggered Lambda again, but deterministic DynamoDB keys caused existing events and the file log row to be overwritten rather than duplicated. |
| C4 Broken config + DLQ | Incorrect table name causes failures and retries; DLQ preserves files for recovery. | Changed `access` → `acess`, uploaded 2 files, checked DLQ, restored config, and ran `redrive.py --go`. | `/files`: 8 rows recorded; Lambda: `ResourceNotFoundException`, 3 attempts, ~10s retry warning. | Lambda could not write to the nonexistent table, triggering retries and eventual DLQ handling. Correcting the configuration allows failed files to be redriven and processed successfully. |


![Lambda terminal during card C4](docs/C4.png)

## API

_(replace: one example call and a shortened response for each of the five routes, taken from your own running API.)_

## Tests

_(replace: how to run them, how many there are, what they cover (one line per test or group), and one test you made fail on purpose to prove it can fail.)_


| Test | Prediction | What I did | Results | Explanation |
|---|---|---|---|---|
| 5.2 Validation test | Removing R3 validation should cause a test failure. | Ran `pytest -q` (14 passed), commented out the two R3 lines in `validate.py`, then reran `pytest -q`. | **Before:** 14 passed → **After:** 13 passed, 1 failed (`test_rules[change2-R3]`). | Without R3 validation, an invalid door ID (`7`) was accepted, returning `None` instead of an error. The test caught this because it expected a rejection reason starting with `R3`. |

**Summary:**
I ran `pytest -q` and initially passed all 14 tests. After intentionally disabling the R3 door validation rule, one test failed because an invalid door ID was no longer rejected. This demonstrated that the tests can detect when a validation rule is accidentally removed.

**Current Check Project status:**
![check_project.py output](docs/Session2_Check.png)


## Reflection

_(replace: about 150 words, first person. What did you learn about event-driven and serverless systems that you did not know before Thu 19 Nov? Compare this pipeline with Project 2 or Project 3: when would you choose each style?)_

## Acknowledgements

_(replace: everyone who helped you and how (classmates, instructor, online sources), code you reused (for example from s3_lambda/ in this repository), and any AI assistance: what for, and how you checked the result. Write "None" if there is nothing to declare.)_
