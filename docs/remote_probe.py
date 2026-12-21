"""Optional authorized remote inference probe; no credentials persisted; no billing inference.
Usage: I_ACK_REMOTE_COST=1 ENDPOINT_URL=https://.../v1/chat/completions MODEL=... API_KEY=... python docs/remote_probe.py
"""
import json, os, time, urllib.request, statistics
if os.environ.get("I_ACK_REMOTE_COST")!="1": raise SystemExit("Remote calls can cost money. Set I_ACK_REMOTE_COST=1 only after approving provider costs.")
url=os.environ["ENDPOINT_URL"]; model=os.environ["MODEL"]
if not url.startswith("https://"): raise SystemExit("HTTPS required")
key=os.environ.get("API_KEY")
headers={"Content-Type":"application/json"}
if key: headers["Authorization"]="Bearer "+key
measurements=[]
for i in range(5):
    payload={"model":model,"messages":[{"role":"user","content":"Answer exactly with the word ready."}],"max_tokens":8,"temperature":0}
    start=time.perf_counter()
    with urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(payload).encode(),headers=headers),timeout=180) as resp:
        data=json.load(resp)
    measurements.append({"request":i,"elapsed_s":time.perf_counter()-start,"usage":data.get("usage"),"model":data.get("model"),"finish_reason":data.get("choices",[{}])[0].get("finish_reason")})
print(json.dumps({"endpoint_model":model,"scope":"HTTP round trips, not lease startup or billing","measurements":measurements,"median_s":statistics.median(x["elapsed_s"] for x in measurements)},indent=2))
