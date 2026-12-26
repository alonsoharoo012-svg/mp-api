import json, os, time
from collections import deque
from flask import Flask, jsonify, request
HERE = os.path.dirname(os.path.abspath(__file__)); URLS = os.path.join(HERE, "urls.txt")
ADMIN = os.environ.get("ADMIN", "mp-admin-2026"); PUB = os.environ.get("PUBLIC", "mp-pub-2026")
S = {"ok": 0, "on": True, "rpm": 1.5, "last": {}, "log": deque(maxlen=20), "q": deque()}
app = Flask(__name__)
@app.after_request
def cors(r):
    r.headers["Access-Control-Allow-Origin"] = "*"
    r.headers["Access-Control-Allow-Headers"] = "X-Token, Content-Type"
    r.headers["Access-Control-Allow-Methods"] = "GET, POST"
    return r
def tok(admin=False):
    t = request.headers.get("X-Token") or request.args.get("k")
    return t == PUB or (admin and t == ADMIN)
@app.post("/lease")
def lease():
    if not tok() or not S["on"]: return jsonify(job=None)
    if not S["q"] and os.path.exists(URLS):
        S["q"].extend({"url": u.strip(), "dur": 45} for u in open(URLS) if "v=" in u)
    if not S["q"]: return jsonify(job=None)
    S["last"][request.remote_addr] = time.time()
    return jsonify(job=S["q"].popleft())
@app.post("/report")
def report():
    if request.get_json(force=True).get("ok"):
        S["ok"] += 1; S["log"].append(time.strftime("%H:%M") + " view OK")
    return jsonify(ok=True)
@app.get("/stats")
def stats():
    if not tok(): return "no", 401
    vivos = [t for t in S["last"].values() if time.time() - t < 180]
    return jsonify(workers=len(vivos), ok=S["ok"], on=S["on"], rpm_sim=S["rpm"], rpm_medido=S["rpm"], hist=[], log=list(S["log"]))
@app.post("/toggle")
def toggle():
    if not tok(): return "no", 401
    S["on"] = not S["on"]; return jsonify(on=S["on"])
@app.post("/job")
def job():
    u = (request.form.get("url") or (request.get_json(silent=True) or {}).get("url", ""))
    if "v=" not in u: return "url invalida"
    open(URLS, "a").write(u.strip() + "\n")
    return "<p>Encolado <a href='/panel'>volver</a>"
@app.get("/panel")
def panel():
    return f"""<body style="font:16px system-ui;background:#111;color:#eee;padding:24px">
    <h2>Money Print</h2><form method="post" action="/job?k={ADMIN}">
    <input name="url" placeholder="https://youtube.com/watch?v=..." style="width:420px;padding:8px"><br><br>
    <input name="views" value="1000" style="padding:8px;width:120px">
    <button style="padding:8px 16px">Encolar</button></form><p id="s"></p>
    <script>setInterval(async()=>{{const s=await (await fetch('/stats?k={PUB}')).json();
    document.getElementById('s').textContent='workers '+s.workers+' · ok '+s.ok+(s.on?' LIVE':' OFF')}},3000)</script></body>"""
if __name__ == "__main__":
    app.run()
