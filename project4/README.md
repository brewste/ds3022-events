# Project 4: Event Driven Access Monitoring with AWS

**Author:** Caroline Brewczak
**DS 3022 Data Project 4, Fall 2026**

> There is no interview for this project: this README is where you explain and defend your pipeline. Fill in the title, your name and every italic placeholder, then delete this note. Keep the headings: `kit/check_project.py` looks for them.

## How to run


1. **Setup and virtual environment**

While in the folder DS3022-Events, activate virtual environment 

```bash
python3 -m venv .venv
python source .venv/bin/activate
```
After this environment activation, all work will continue within the project4 folder. **ALL remaining commands occur in project4**

2. **The four terminals**
The project uses four terminals to run a local AWS environment, create the required resources, process uploaded files, and serve the API. They need to be started in a certain order as below... 

**First**, start the Moto server, which simulates AWS services locally. This allows the project to use S3, DynamoDB, and other AWS services without connecting to a real AWS account. Keep this terminal running throughout the project. Moto must start first because the other components depend on its AWS services.

```bash
cd project4
moto_server -p 9324
```

**Secondly**, create the AWS resources needed by the project. This uses the project’s template.yaml to create the S3 bucket and DynamoDB tables in Moto:

```bash
cd project4
python kit/stack.py create
```
This will now be your main working terminal, where you will run commands to upload files, check resources, and perform chaos tests.


**Thirdly**, run your Lambda terminal (with venv activated). This simulates an AWS Lambda function that responds to new files uploaded to S3. When a file arrives, Lambda reads its contents, validates the events, and writes valid records to DynamoDB: 

```bash
source .venv/bin/activate
cd project4
python kit/local_lambda.py
```

Lambda starts after the stack because it needs the S3 bucket and DynamoDB tables to exist. Keep this terminal running to observe processing reports, errors, and retries. If the stack is recreated, restart the Lambda runner so it can work with the recreated resources.

**Finally**, you will start a Chalice API in a fourth terminal. Open a fourth terminal, activate the virtual environment, and navigate to the Chalice application:

```bash
source .venv/bin/activate
cd project4/access-events

chalice local --port 8000
```
Chalice is the Python framework used to define and serve the project’s API routes. It allows users to retrieve building access records, user histories, individual events, and file-processing logs from DynamoDB. 

The API is available at: http://127.0.0.1:8000 

3. **Uploading Files:**
Return to the working terminal to upload files. To generate and upload badge-reader files:

```bash
python kit/doors.py normal --files 2
```

This creates two JSON files containing simulated badge-reader events and uploads them to the S3 bucket. The local Lambda runner in Terminal 3 detects the uploads, validates the events, and writes them to DynamoDB.

To check the results, open: http://127.0.0.1:8000/files


4. **Check**

If a check is needed to evaluate the status of the project, the following will print a To-Do list with each task's status: 

```bash
cd project4
python kit/check_project.py
```


4. **Tests:**
From the working terminal again, navigate to access-events and run the unit tests:

```bash
cd access-events
pytest -q
```
All 14 tests should pass. Return to project4 home folder afterwards with cd ..


## Architecture

![Architecture Diagram](docs/project4_architecture.png)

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
Answer each in 2-4 sentences, in your own words, with your own numbers.

1. **Keys.** 

- My DynamoDB keys allow each access pattern to use a Query or GetItem instead of scanning the entire table. 
    - P1 groups events by building and UTC day
    - P2 groups them by user and sorts by timestamp
    - P3 retrieves an individual event using its ID. 
- Each event requires three writes, but this makes retrieving specific records much faster. The original key using only event_id and access_time was insufficient because it did not group events by building/day or user.

2. **Hot partitions.** 

- At 08:30 on a Monday, the busiest building’s partition would probably receive the most writes because many students and staff are entering around the same time. Since P1 groups events by building and day, a busy building could create a hot partition. 
- If the university had 100 times more readers, I would consider splitting busy building/day partitions into smaller groups, such as by door or a hash-based shard, and combining their results when querying.

3. **Idempotency.** 

- Two events are considered the same when they have the same event_id, which produces the same DynamoDB keys when the other key fields are unchanged. 
- During my C1 chaos round, re-uploading the same file left the building count at 8 → 8 and /files rows at 6 → 6, showing that existing items were overwritten rather than duplicated. 
- A reader retry or repeated event within one file should behave similarly because the same three keys are written again, while the file log also overwrites its existing row when the S3 key is unchanged.

4. **Data errors vs infrastructure errors.** 

- Data errors, such as an invalid door ID, are rejected during validation and recorded in the file log without stopping the entire file. 
- Infrastructure errors, such as the incorrect DynamoDB table name in C4, are allowed to raise exceptions because the system cannot successfully write the events. In C4, Lambda encountered a ResourceNotFoundException and retried three times before giving up, allowing the failed work to be recovered through the dead-letter queue.


5. **Time.** 

- I store all timestamps in UTC so that events are consistently ordered and grouped by the correct day, regardless of the reader’s timezone. 
- For example, 2026-11-16T00:30:00+01:00 becomes 2026-11-15T23:30:00Z, meaning it belongs to November 15 in UTC. 
- My validation code (validation.py) converts timestamps before items_for() extracts the date, so late-arriving events in C6 should still be written to their actual event date rather than the upload date.


6. **Cost and limits.** 

- At 1 million events per day in files of 50, Lambda would process approximately 20,000 files per day. This is 600,000 invocations per 30-day month. 
- AWS charges $0.20 per million Lambda requests, so the request cost would be about $0.12 before the free tier.(*source: https://aws.amazon.com/lambda/pricing*)
- My design makes three DynamoDB writes per event, totaling 90 million writes per month, costing approximately $56.25 assuming each item is under 1 KB. 
- I would consider moving away from Lambda if processing became consistently long-running, required sustained high throughput, or needed more control over batching and resource usage.


## Chaos round

| Card | Prediction | What I did | Numbers before → after | Explanation |
|---|---|---|---|---|
| C1 Same file twice | First upload adds events; second leaves counts unchanged. | `doors.py normal --files 1`, then `again uploads/A01-34/20261203T131207-085f.json` | A01 on 2026-12-03: 8 → 8; `/files` rows: 6 → 6; Lambda: 2 REPORTs | Re-uploading triggered Lambda again, but deterministic DynamoDB keys caused existing events and the file log row to be overwritten rather than duplicated. |
| C4 Broken config + DLQ | Incorrect table name causes failures and retries; DLQ preserves files for recovery. | Changed `access` → `acess`, uploaded 2 files, checked DLQ, restored config, and ran `redrive.py --go`. | `/files`: 8 rows recorded; Lambda: `ResourceNotFoundException`, 3 attempts, ~10s retry warning. | Lambda could not write to the nonexistent table, triggering retries and eventual DLQ handling. Correcting the configuration allows failed files to be redriven and processed successfully. |


![Lambda terminal during card C4](docs/C4.png)

## API
Routes are from app.py 

1. **P1: Building Access**

    Call: http://127.0.0.1:8000/buildings/A01/access?date=2026-12-03
    
    Response (*showing one event instead of all*):
   
    {"building_code":"A01","date":"2026-12-03","count":8,"events":[{"event_id":"A01-34-20261203122134-9ea4","building_code":"A01","building_door_id":"34","user_identity":"qrz0l","access_time":"2026-12-03T12:21:34Z","result":"granted"}]}


2. **After-hours access:**

    Call:http://127.0.0.1:8000/buildings/A01/after-hours?date=2026-12-03
    
    Response (no after hours access events): 
        {"building_code":"A01","date":"2026-12-03","count":0,"events":[]}


3. **P2: User access**
    
    Call: http://127.0.0.1:8000/users/hi7zwp/access?limit=5
   
    Response (shortened): 
        {"user_identity":"hi7zwp","count":3,"events":[{"event_id":"A01-34-20261203130835-6ece","building_code":"A01","building_door_id":"34","user_identity":"hi7zwp","access_time":"2026-12-03T13:08:35Z","result":"granted"}]}


4. **P3: Event Lookup**

    Call: http://127.0.0.1:8000/events/A01-34-20261203125748-4623
    
    Response: 
        {"event_id":"A01-34-20261203125748-4623","building_code":"A01","building_door_id":"34","user_identity":"nr8b","access_time":"2026-12-03T12:57:48Z","result":"granted"}


5. **File log**
    
    Call: http://127.0.0.1:8000/files
    
    Reponse (shortened):
        [{"file_key":"check/A01-23/f2.json","processed_at":"2026-12-03T14:09:03+00:00","status":"ok","valid":8,"rejected":0,"reasons":[]},{"file_key":"check/J10-11/f1.json","processed_at":"2026-12-03T14:09:03+00:00","status":"ok","valid":11,"rejected":0,"reasons":[]}]




## Tests

| Test | Prediction | What I did | Results | Explanation |
|---|---|---|---|---|
| 5.2 Validation test | Removing R3 validation should cause a test failure. | Ran `pytest -q` (14 passed), commented out the two R3 lines in `validate.py`, then reran `pytest -q`. | **Before:** 14 passed → **After:** 13 passed, 1 failed (`test_rules[change2-R3]`). | Without R3 validation, an invalid door ID (`7`) was accepted, returning `None` instead of an error. The test caught this because it expected a rejection reason starting with `R3`. |

**Summary:**
I ran `pytest -q` and initially passed all 14 tests. After intentionally disabling the R3 door validation rule, one test failed because an invalid door ID was no longer rejected. This demonstrated that the tests can detect when a validation rule is accidentally removed.

**Current Check Project status:**
![check_project.py output](docs/Session2_Check.png)



## Reflection

Before this project, I did not fully understand the roles of Lambda and DynamoDB in an event-driven system, nor how they worked together in a serverless sytem. I learned that Lambda runs code automatically in response to events, such as a file being uploaded to S3, while DynamoDB stores the processed data for later retrieval. 

One of the most interesting concepts to me was the dead-letter queue, which prevents failed processing attempts from being lost. During the chaos round, by intentionally breaking the DynamoDB configuration and observing Lambda retrying before sending the failed files to the queue, I saw how serverless systems recover from failures.

Project 4 uses an event-driven pipeline where uploading a file to S3 automatically triggers Lambda to process it. I would choose this approach when data arrives occasionally and needs to be processed immediately. 

- In contrast, Project 3 uses a continuous streaming pipeline, which is better for handling large amounts of live data. 
- Also, Project 2 is good for when messages arrive at unpredictable times and need to be collected before processing together. 

Project 4 is more efficient when processing only needs to happen after specific events.


## Acknowledgements

Class material/online sources:

- Slides and worksheets from class were used to guide my project
- Online sources about AWS and its pricing were referenced.

Reused code:

- Code from the original zip file DS3022-events was used as a base for some of the code in this project (such as s3_lambda/app.py, local_lambda.py)

AI: 

- I used AI occasionally to clarify concepts such as DynamoDB keys, Lambda functions, and dead-letter queues, as well as to help troubleshoot errors. 
- I checked its suggestions against my code, assignment instructions, and actual terminal outputs. 
- I also ran tests and chaos rounds to verify that the pipeline worked as expected rather than relying only on AI explanations.



