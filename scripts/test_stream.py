"""Quick SSE stream test against production or local API."""
import json
import sys
import urllib.request

url = sys.argv[1] if len(sys.argv) > 1 else "http://47.76.46.88/api/research/stream"
query = sys.argv[2] if len(sys.argv) > 2 else "宁德时代"

req = urllib.request.Request(
    url,
    data=json.dumps({"query": query}).encode(),
    headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=600) as resp:
    raw = resp.read()

text = raw.decode("utf-8", errors="replace").replace("\r\n", "\n")
if not text.endswith("\n\n"):
    text += "\n\n"

events = []
for block in text.split("\n\n"):
    if not block.strip():
        continue
    event = "message"
    data = ""
    for line in block.split("\n"):
        if line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:"):
            data += line[5:].strip()
    if data:
        events.append((event, data))
        preview = data[:100] + ("..." if len(data) > 100 else "")
        print(f"[{event}] {preview}")

print(f"\nTotal events: {len(events)}")
print(f"Raw bytes: {len(raw)}")
types = {}
for e, _ in events:
    types[e] = types.get(e, 0) + 1
print(f"Event types: {types}")

complete = [d for e, d in events if e == "complete"]
if complete:
    obj = json.loads(complete[0])
    print(
        f"complete: task_id={obj.get('task_id')} "
        f"report_len={len(obj.get('report', ''))} "
        f"indicators={len(obj.get('indicators', []))}"
    )
else:
    print("NO complete event!")
    errors = [d for e, d in events if e == "error"]
    if errors:
        print("errors:", errors)
