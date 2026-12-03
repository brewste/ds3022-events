# Chaos round (Project 4 Session 2 · Mon 30 Nov)

Break your own pipeline on purpose, then explain what happened. **C1 and C4 are compulsory**; do at least one more. Every card goes into the Chaos round table of your README.

## How to run a card

1. **Predict.** Before you type anything, write in your README what you expect (counts, status, Lambda terminal lines).
2. **Do.** Run the steps. The emulator terminal (`moto_server -p 9324`), the Lambda terminal (`python kit/local_lambda.py`) and the API terminal (`chalice local --stage local --port 8000`) must be running.
3. **Observe.** Write the numbers before and after. Useful numbers: the `count` of `/buildings/<code>/access?date=<day>`, the number of rows in `/files` and the row of your file, the `REPORT` / `ERROR` / `GAVE UP` lines in the Lambda terminal.
4. **Explain.** Two or three sentences: why did it happen, and which line of your code makes it so?

`doors.py` prints the key of every file it uploads (`Uploaded s3://ds3022-access-events/uploads/...`): copy it exactly when a card needs it. The day for `/buildings/...` is the UTC date of the events (the `access_time` in the file, also in `out/`).



## C1 · The same file twice (compulsory)

**Predict:**
I predict that the building/day account number should increase by the number of events uploaded in the file, but then after the same file is uploaded the second time, building count and number of files should remain the same. 

**What I did:**
1. `python kit/doors.py normal --files 1` and note the key, the building and the date.
2. Note the count for that building and day, and the number of rows in `/files`.
3. `python kit/doors.py again <key>`.
4. Look at the Lambda terminal, the building count, `/files`.

**Numbers:**
Useful numbers: the `count` of `/buildings/<code>/access?date=<day>`, the number of rows in `/files` and the row of your file, the `REPORT` / `ERROR` / `GAVE UP` lines in the Lambda terminal. (make table)

- First upload
    - Key: A01-34
        - Building: A01
        - Date: 2026-12-03
    - Buildings/day count: 8 events
    - Number of files rows: 6
- Second upload
    - Buildings/day count: 8 
    - Number of files rows: 6
    - Any lambda lines: There are two reports for the same key 


**Explain:**
Yes, building count did not change (remains as 8 events) and files still has only one recorded row for that key. Re-uploading the same file triggered Lambda again but did not increase the number of stored events or file log entries. This is because the DynamoDB partition and sort keys are deterministic!! So repeated writes overwrite existing records instead of creating duplicates.


**Expected:** a second `REPORT` for the same key; the building count does not change; `/files` still has one row for that key, with a new `processed_at`.



## C4 · Broken configuration, dead-letter queue, redrive (compulsory)

**Prediction:**
I think that there will be an error when dynamodb tries to upload files, because there is no table to upload these to. I think that there will be an error that stops the lambda file from uploading them, but since there is a "dead letter queue", the failed reports will be saved and can be uploaded later once it is fixed. 

**To do:**
1. In the Lambda terminal, stop `local_lambda.py` (Ctrl+C). In `access-events/.chalice/config.json`, stage `local`, change `"ACCESS_TABLE": "access"` to `"acess"`. Start `local_lambda.py` again.
2. `python kit/doors.py normal --files 2`. Wait about 30 seconds and watch the Lambda terminal.
3. `python kit/redrive.py` (shows what waits in the dead-letter queue).
4. Fix the name, restart `local_lambda.py`, then `python kit/redrive.py --go`.
5. Take a screenshot of the Lambda terminal showing the `ERROR` lines, `GAVE UP` and the final `REPORT ... ok` lines: save it in `docs/`.

**Numbers:**

- File rows: 8
- Lambda lines:
    - ResourceNotFoundException
    - WARNING will retry in about 10s
    - 3 attempts to send file
    - Requested Resource not found

**Explanation:**
Changing the DynamoDB table name to an incorrect value causes Lambda to fail when writing events, triggering retries until the failed files are sent to the dead letter queue. Once the table name is corrected, the files can be redriven from the DLQ and processed successfully without losing their events.

**Expected:** `ResourceNotFoundException`, attempts 1, 2 and 3 about 10 seconds apart, `GAVE UP ... event sent to access-file-dlq` for both files; `redrive.py` lists them; after the fix and `--go`, two `REPORT ... status: ok`. Explain why this error must raise (and the one in C3 must not), and what would have happened without a dead-letter queue.




