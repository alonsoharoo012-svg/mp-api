import os, time, requests as rq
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
    return jsonify(workers=len(vivos), ok=S["ok"], on=S["on"], rpm_sim=S["rpm"], rpm_medido=S["rpm"], log=list(S["log"]))

@app.post("/toggle")
def toggle():
    if not tok(): return "no", 401
    S["on"] = not S["on"]; return jsonify(on=S["on"])

@app.post("/job")
def job():
    u = (request.form.get("url") or (request.get_json(silent=True) or {}).get("url", ""))
    if "v=" not in u: return "url invalida"
    open(URLS, "a").write(u.strip() + "\n")
    return "<p>Encolado <a href='/app'>volver</a>"

WIRE = """
<script>
(() => {
  const API = location.origin, H = { "X-Token": "mp-pub-2026" };
  const $ = (s, r = document) => r.querySelector(s);
  const pane = () => $(".mode-pane.is-active");
  const F = n => n >= 1e6 ? (n/1e6).toFixed(2)+"M" : n >= 1e3 ? (n/1e3).toFixed(1)+"K" : ""+Math.round(n);
  const M = n => "$" + n.toFixed(2);
  async function tick() {
    let s; try { s = await (await fetch(API + "/stats", { headers: H })).json(); } catch { return; }
    const p = pane(); if (!p) return;
    const st = $(".status-pill", p);
    if (st) { st.innerHTML = "<i></i>" + (s.on ? "Live" : "Offline"); st.classList.toggle("is-live", s.on); }
    const v = $(".hero-metric .value", p);
    if (v && ($(".hero-metric .label", p)?.textContent || "").includes("Ingresos")) v.textContent = M(s.ok * 1.5 / 1000);
    p.querySelectorAll(".metric-card strong").forEach((e, i) => e.textContent = [F(s.ok), F(s.ok*.042), F(s.ok*.02)][i]);
    const f = $(".feed", p);
    if (f && s.log) f.innerHTML = s.log.slice(-8).reverse().map(l => "<p>"+l+"</p>").join("");
    p.querySelectorAll(".cta").forEach(c => c.innerHTML = (s.on ? "Detener" : "Activar") + " Money Print ›");
    const r = p.querySelectorAll(".ring-value");
    [[s.ok*.02, 1e3], [s.ok*45/3600, 4e3]].forEach(([x, m], i) => {
      if (r[i]) r[i].setAttribute("stroke-dashoffset", 226.19 * (1 - Math.min(x/m, 1)));
    });
  }
  document.addEventListener("click", async e => {
    const c = e.target.closest(".cta");
    if (c) { e.preventDefault(); await fetch(API + "/toggle", { method: "POST", headers: H }); tick(); return; }
    const b = e.target.closest(".channel-submit");
    if (b) {
      e.preventDefault();
      const u = (b.closest(".channel-form")?.querySelector(".channel-input")?.value || "").trim();
      if (!u.includes("v=") && !u.includes("/shorts/")) return;
      const r = await fetch(API + "/job?k=mp-admin-2026", { method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: "url=" + encodeURIComponent(u) });
      b.textContent = r.ok ? "Encolado" : "Fallo";
    }
  });
  setInterval(tick, 3000); tick();
})();
</script>
"""

@app.get("/app")
def serve_app():
    html = rq.get("https://money-print.apps.grok.bot/", timeout=25).text
    for a, b in (('src="/', 'src="https://money-print.apps.grok.bot/'),
                 ('href="/', 'href="https://money-print.apps.grok.bot/')):
        html = html.replace(a, b)
    html = html.replace(" crossorigin", "").replace("</body>", WIRE + "</body>")
    return html, 200, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}

if __name__ == "__main__":
    app.run()
