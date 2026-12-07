"""
DiaCare PWA server (Flask).

Why this exists: Streamlit cannot serve a service worker from the site root,
and Web Push needs one. This tiny service hosts the installable PWA page, the
manifest, sw.js and the endpoint that stores each phone's push subscription.

Run locally:   python -m pwa_server.app          (http://localhost:5001)
Production:    gunicorn pwa_server.app:app

Push needs HTTPS (localhost is allowed for testing). iPhones only support Web
Push after the site is added to the Home Screen (iOS 16.4+).
"""
import hmac
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv                                   # noqa: E402
from flask import Flask, jsonify, request, send_from_directory   # noqa: E402

load_dotenv(ROOT / ".env")

from database.db import add_subscription, init_db, list_subscriptions, remove_subscription  # noqa: E402
from Routine_Manager.notifier import push_configured, send_push_to_all                     # noqa: E402

app = Flask(__name__, static_folder=str(Path(__file__).parent / "static"), static_url_path="/static")
init_db()

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DiaCare Reminders</title><link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#A58ACB"><link rel="apple-touch-icon" href="/static/icon-192.png">
<style>
body{font-family:system-ui,sans-serif;background:#FAF7FF;color:#40364D;margin:0;padding:20px}
.card{max-width:520px;margin:auto;background:#fff;border:1px solid #E1D7EF;border-radius:20px;padding:24px}
h1{color:#7556A5;font-size:1.4rem;margin-top:0} button{background:#A58ACB;color:#fff;border:0;border-radius:24px;
padding:12px 22px;font-size:1rem;margin:6px 6px 6px 0} input{padding:10px;border-radius:10px;border:1px solid #CFC2E6;width:100%;
box-sizing:border-box;font-size:1rem} #msg{margin-top:14px;padding:12px;border-radius:12px;background:#EEE7FA;display:none}
small{color:#665B70}</style></head><body><div class="card">
<h1>DiaCare reminders on this phone</h1>
<p>Turn on notifications so medicine and check-up reminders reach this device even when the DiaCare website is closed.</p>
<p><small>Delivery depends on your phone's notification permission, battery settings and internet connection. This is not an alarm clock.</small></p>
<label>Setup code (from the app's owner)</label><input id="code" type="password" autocomplete="off">
<p><button id="enable">Enable notifications</button><button id="test">Send test</button><button id="off">Turn off</button></p>
<div id="msg"></div>
<p><small>iPhone: first tap Share, then "Add to Home Screen", and open DiaCare from the Home Screen icon.
Android/Chrome: you can also use "Install app".</small></p></div>
<script>
const msg=t=>{const m=document.getElementById('msg');m.style.display='block';m.textContent=t};
const hdr=()=>({'Content-Type':'application/json','X-Setup-Code':document.getElementById('code').value});
function b64(s){const p='='.repeat((4-s.length%4)%4),b=(s+p).replace(/-/g,'+').replace(/_/g,'/'),r=atob(b);
return Uint8Array.from([...r].map(c=>c.charCodeAt(0)))}
async function reg(){return navigator.serviceWorker.register('/sw.js',{scope:'/'})}
document.getElementById('enable').onclick=async()=>{
 try{
  if(!('serviceWorker' in navigator)||!('PushManager' in window)) return msg('This browser does not support push notifications. On iPhone, add the site to the Home Screen first.');
  const reg_=await reg(); await navigator.serviceWorker.ready;
  if(await Notification.requestPermission()!=='granted') return msg('Notification permission was not granted.');
  const k=await (await fetch('/api/vapid-public-key')).json();
  if(!k.key) return msg('Push is not configured on the server (VAPID keys missing).');
  const sub=await reg_.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64(k.key)});
  const r=await fetch('/api/subscribe',{method:'POST',headers:hdr(),body:JSON.stringify(sub)});
  msg(r.ok?'Notifications are on for this device.':'Could not register: '+((await r.json()).error||r.status));
 }catch(e){msg('Something went wrong: '+e.message)}};
document.getElementById('test').onclick=async()=>{
 const r=await fetch('/api/test-push',{method:'POST',headers:hdr()});const j=await r.json();
 msg(r.ok?('Test sent to '+j.sent+' device(s).'):(j.error||'Failed'))};
document.getElementById('off').onclick=async()=>{
 const r_=await reg();const s=await r_.pushManager.getSubscription();
 if(s){await fetch('/api/unsubscribe',{method:'POST',headers:hdr(),body:JSON.stringify({endpoint:s.endpoint})});await s.unsubscribe()}
 msg('Notifications turned off for this device.')};
</script></body></html>"""


def _authorised():
    expected = os.getenv("PWA_SETUP_CODE", "")
    if not expected:
        return True            # dev mode only; production must set PWA_SETUP_CODE
    return hmac.compare_digest(request.headers.get("X-Setup-Code", ""), expected)


@app.get("/")
def index():
    return PAGE


@app.get("/sw.js")
def service_worker():
    response = send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")
    response.headers["Service-Worker-Allowed"] = "/"
    response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/manifest.webmanifest")
def manifest():
    return jsonify({
        "name": "DiaCare Reminders", "short_name": "DiaCare", "start_url": "/", "scope": "/",
        "display": "standalone", "background_color": "#FAF7FF", "theme_color": "#A58ACB",
        "icons": [{"src": "/static/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/static/icon-512.png", "sizes": "512x512", "type": "image/png"}],
    })


@app.get("/api/vapid-public-key")
def vapid_key():
    return jsonify({"key": os.getenv("VAPID_PUBLIC_KEY", "")})


@app.post("/api/subscribe")
def subscribe():
    if not _authorised():
        return jsonify({"error": "Wrong setup code."}), 403
    data = request.get_json(silent=True) or {}
    keys = data.get("keys") or {}
    if not (data.get("endpoint") and keys.get("p256dh") and keys.get("auth")):
        return jsonify({"error": "Invalid subscription."}), 400
    add_subscription(data["endpoint"], keys["p256dh"], keys["auth"])
    return jsonify({"ok": True})


@app.post("/api/unsubscribe")
def unsubscribe():
    if not _authorised():
        return jsonify({"error": "Wrong setup code."}), 403
    endpoint = (request.get_json(silent=True) or {}).get("endpoint")
    if endpoint:
        remove_subscription(endpoint)
    return jsonify({"ok": True})


@app.post("/api/test-push")
def test_push():
    if not _authorised():
        return jsonify({"error": "Wrong setup code."}), 403
    if not push_configured():
        return jsonify({"error": "Push is not configured on the server."}), 503
    if not list_subscriptions():
        return jsonify({"error": "No device is registered yet."}), 400
    sent, failed = send_push_to_all("DiaCare test", "Notifications are working on this device.")
    return jsonify({"sent": sent, "failed": failed})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PWA_PORT", "5001")))
