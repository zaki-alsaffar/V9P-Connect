import json, os, secrets, subprocess, time, uuid
from functools import wraps
import bcrypt
from flask import Flask, request, session, redirect, url_for, jsonify, render_template
from wakeonlan import send_magic_packet

DATA = os.environ.get("DATA_DIR", "/data")
SETTINGS = os.path.join(DATA, "settings.json")
DEVICES = os.path.join(DATA, "devices.json")
KEYS = os.path.join(DATA, "keys")

app = Flask(__name__)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "1") == "1",
    PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 14,
)


def load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def init_settings():
    os.makedirs(KEYS, exist_ok=True)
    s = load(SETTINGS, None)
    if s is None:
        s = {"username": "admin", "password": "changeme"}
    if "password" in s:
        s["password_hash"] = bcrypt.hashpw(
            s.pop("password").encode(), bcrypt.gensalt()
        ).decode()
    if "secret_key" not in s:
        s["secret_key"] = secrets.token_hex(32)
    save(SETTINGS, s)
    return s


settings = init_settings()
app.secret_key = settings["secret_key"]

fails = {}  # ip -> (count, locked_until)


def client_ip():
    return request.headers.get("CF-Connecting-IP", request.remote_addr)


def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("ok"):
            if request.path.startswith("/api/"):
                return jsonify(error="auth"), 401
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        ip = client_ip()
        count, until = fails.get(ip, (0, 0))
        if time.time() < until:
            error = "Too many attempts. Try again in a few minutes."
        else:
            s = load(SETTINGS, {})
            user_ok = secrets.compare_digest(
                request.form.get("username", ""), s.get("username", "")
            )
            pw_ok = bcrypt.checkpw(
                request.form.get("password", "").encode(),
                s["password_hash"].encode(),
            )
            if user_ok and pw_ok:
                fails.pop(ip, None)
                session.permanent = True
                session["ok"] = True
                return redirect(url_for("index"))
            count += 1
            fails[ip] = (count, time.time() + 300 if count >= 5 else 0)
            error = "Wrong username or password."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    return render_template("index.html")


def devices():
    return load(DEVICES, [])


def find_device(did):
    for d in devices():
        if d["id"] == did:
            return d
    return None


def ssh_run(d, command):
    key = os.path.join(KEYS, "id_ed25519")
    cmd = [
        "ssh", "-i", key,
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", "UserKnownHostsFile=" + os.path.join(KEYS, "known_hosts"),
        "-o", "ConnectTimeout=5",
        "-o", "BatchMode=yes",
        "%s@%s" % (d["ssh_user"], d["ip"]),
        command,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    return r.returncode, (r.stderr or r.stdout).strip()


COMMANDS = {
    "linux": {"shutdown": "sudo shutdown -h now", "restart": "sudo reboot"},
    "mac": {"shutdown": "sudo shutdown -h now", "restart": "sudo shutdown -r now"},
    "windows": {"shutdown": "shutdown /s /t 0", "restart": "shutdown /r /t 0"},
}


def is_online(ip):
    r = subprocess.run(["ping", "-c", "1", "-W", "1", ip], capture_output=True)
    return r.returncode == 0


@app.route("/api/devices")
@login_required
def api_devices():
    out = []
    for d in devices():
        out.append({"id": d["id"], "name": d["name"], "os": d["os"],
                    "ip": d["ip"], "mac": d["mac"],
                    "ssh_user": d.get("ssh_user", ""),
                    "online": is_online(d["ip"])})
    return jsonify(out)


@app.route("/api/devices", methods=["POST"])
@login_required
def api_add():
    j = request.get_json(force=True)
    d = {
        "id": uuid.uuid4().hex[:8],
        "name": j["name"].strip(),
        "os": j["os"],
        "ip": j["ip"].strip(),
        "mac": j["mac"].strip(),
        "ssh_user": j.get("ssh_user", "").strip(),
    }
    if d["os"] not in COMMANDS:
        return jsonify(error="bad os"), 400
    all_d = devices()
    all_d.append(d)
    save(DEVICES, all_d)
    return jsonify(ok=True)


@app.route("/api/devices/<did>", methods=["PUT"])
@login_required
def api_edit(did):
    j = request.get_json(force=True)
    if j.get("os") not in COMMANDS:
        return jsonify(error="bad os"), 400
    all_d = devices()
    for d in all_d:
        if d["id"] == did:
            d["name"] = j["name"].strip()
            d["os"] = j["os"]
            d["ip"] = j["ip"].strip()
            d["mac"] = j["mac"].strip()
            d["ssh_user"] = j.get("ssh_user", "").strip()
            save(DEVICES, all_d)
            return jsonify(ok=True)
    return jsonify(error="not found"), 404


@app.route("/api/devices/<did>", methods=["DELETE"])
@login_required
def api_delete(did):
    save(DEVICES, [d for d in devices() if d["id"] != did])
    return jsonify(ok=True)


@app.route("/api/devices/<did>/<action>", methods=["POST"])
@login_required
def api_action(did, action):
    d = find_device(did)
    if not d:
        return jsonify(error="not found"), 404
    if action == "wake":
        send_magic_packet(d["mac"], ip_address=os.environ.get("BROADCAST", "255.255.255.255"))
        return jsonify(ok=True, message="Magic packet sent")
    if action in ("shutdown", "restart"):
        try:
            code, out = ssh_run(d, COMMANDS[d["os"]][action])
        except subprocess.TimeoutExpired:
            return jsonify(ok=False, message="Timed out"), 504
        # a device that powers off can drop the connection, so 255 is normal
        ok = code in (0, 255)
        return jsonify(ok=ok, message="Sent" if ok else out)
    return jsonify(error="bad action"), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
