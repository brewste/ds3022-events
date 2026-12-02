"""Your key design: how one event becomes DynamoDB item(s), and the keys each route queries.

The three access patterns (BRIEF.md) must each be answered by a Query or a GetItem,
never a Scan:
  P1  every access to building B on UTC day D, oldest first
  P2  the latest N accesses of user U, newest first
  P3  one event by its event_id

Write your design here first (it becomes "Data model" in your README):
  TODO A1: table(s), partition key and sort key values for P1, P2 and P3

P1: Every access to building B on UTC day D, oldest first
    PK = BLDG#<building_code>#<YYYY-MM-DD>
    SK = <access_time>#<event_id>
    Operation: Query (ScanIndexForward=True)

P2: Latest N accesses of user U, newest first
    PK = USER#<user_identity>
    SK = <access_time>#<event_id>
    Operation: Query (ScanIndexForward=False, Limit=N)

P3: One event by its event_id
    PK = EVENT#<event_id>
    SK = EVENT
    Operation: GetItem
"""
FIELDS = ["event_id", "building_code", "building_door_id", "user_identity", "access_time", "result"]




def items_for(event):
    """TODO A2: the item(s) to write for one valid, normalised event.
    Writing the same event again must produce exactly the same keys (idempotent)."""

    event_id = event["event_id"]
    building = event["building_code"]
    user = event["user_identity"]
    access_time = event["access_time"]

    # Extract UTC date from normalized ISO timestamp
    day = access_time[:10]

    # P1: Building + day
    p1 = { "PK": f"BLDG#{building}#{day}", "SK": f"{access_time}#{event_id}", **event }

    # P2: User, newest first
    p2 = { "PK": f"USER#{user}", "SK": f"{access_time}#{event_id}", **event }

    # P3: One event by ID
    p3 = { "PK": f"EVENT#{event_id}", "SK": "EVENT", **event }
    
    return [p1, p2, p3]





def public(item):
    """The event as the API returns it: the six FIELDS only, without your key attributes."""
    return {f: item[f] for f in FIELDS if f in item}
