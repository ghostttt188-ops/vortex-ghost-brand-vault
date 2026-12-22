import os
import io
import json
import time
import base64
import hashlib
import zipfile
import requests
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Flask, request, redirect, url_for, render_template_string, session, send_file, flash, jsonify

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "vgsw-vault-local-dev-key")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "VortexAdmin2026!")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "ghostttt188-ops/vortex-ghost-brand-vault")
GITHUB_BRANCH = os.environ.get("GITHUB_BRANCH", "main")

DIVISIONS = [
    "Vortex Ghost Weather",
    "Vortex Ghost Aerospace",
    "Miscellaneous",
]
ALLOWED_EXTENSIONS = {"png", "svg", "jpg", "jpeg", "webp"}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_VAULT_DIR = os.path.join(BASE_DIR, "local_vault")
LOCAL_CATALOG_FILE = os.path.join(LOCAL_VAULT_DIR, "catalog.json")
CATALOG_PATH = "catalog.json"


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def guess_mime(filename):
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else "png"
    return {
        "svg": "image/svg+xml",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
    }.get(ext, "image/png")


def use_github():
    return bool(GITHUB_TOKEN)


def gh_headers():
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def gh_get_file(path):
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{path}?ref={GITHUB_BRANCH}"
    r = requests.get(url, headers=gh_headers(), timeout=15)
    if r.status_code == 200:
        data = r.json()
        return base64.b64decode(data["content"]), data["sha"]
    return None, None


def gh_put_file(path, content_bytes, commit_msg, sha=None):
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{path}"
    payload = {
        "message": commit_msg,
        "content": base64.b64encode(content_bytes).decode("utf-8"),
        "branch": GITHUB_BRANCH,
    }
    if sha:
        payload["sha"] = sha
    r = requests.put(url, headers=gh_headers(), json=payload, timeout=20)
    return r.status_code, r.text


def gh_delete_file(path, sha, commit_msg):
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{path}"
    payload = {"message": commit_msg, "sha": sha, "branch": GITHUB_BRANCH}
    r = requests.delete(url, headers=gh_headers(), json=payload, timeout=15)
    return r.status_code == 200


def load_catalog():
    if use_github():
        raw, sha = gh_get_file(CATALOG_PATH)
        if raw:
            try:
                return json.loads(raw.decode("utf-8")), sha
            except Exception:
                return [], sha
        return [], None

    os.makedirs(LOCAL_VAULT_DIR, exist_ok=True)
    if os.path.exists(LOCAL_CATALOG_FILE):
        with open(LOCAL_CATALOG_FILE, "r", encoding="utf-8") as f:
            return json.load(f), None
    return [], None


def save_catalog_with_entry(new_entry=None, delete_id=None):
    if use_github():
        for _ in range(2):
            catalog, sha = load_catalog()
            if delete_id:
                catalog = [x for x in catalog if x["id"] != delete_id]
            if new_entry:
                catalog = [x for x in catalog if x["id"] != new_entry["id"]]
                catalog.insert(0, new_entry)
            encoded = json.dumps(catalog, indent=2).encode("utf-8")
            status, text = gh_put_file(CATALOG_PATH, encoded, "Update Vortex Ghost logo catalog", sha=sha)
            if status in (200, 201):
                return True, ""
            if status != 409:
                return False, text
        return False, "Catalog conflict after retry"

    catalog, _ = load_catalog()
    if delete_id:
        catalog = [x for x in catalog if x["id"] != delete_id]
    if new_entry:
        catalog.insert(0, new_entry)
    os.makedirs(LOCAL_VAULT_DIR, exist_ok=True)
    with open(LOCAL_CATALOG_FILE, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2)
    return True, ""


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vortex Ghost Severe Weather Chasing and Research | Logo Vault</title>
    <style>
        :root {
            --bg: #090d14; --card: #121824; --border: #222c3f;
            --accent: #38bdf8; --accent-hover: #0284c7; --danger: #ef4444;
            --success: #10b981; --warn: #f59e0b; --text: #f1f5f9; --muted: #94a3b8;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        body { background: var(--bg); color: var(--text); padding-bottom: 60px; }
        header {
            background: #0e131d; border-bottom: 1px solid var(--border);
            padding: 18px 24px; display: flex; flex-wrap: wrap;
            justify-content: space-between; align-items: center; gap: 12px;
        }
        .brand h1 { font-size: 1.15rem; letter-spacing: 0.4px; color: #fff; }
        .brand span { font-size: 0.82rem; color: var(--accent); }
        .nav-actions { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
        .btn {
            background: var(--accent); color: #04080f; border: none; padding: 8px 14px;
            border-radius: 6px; font-weight: 600; font-size: 0.85rem; cursor: pointer;
            text-decoration: none; display: inline-flex; align-items: center; gap: 6px;
        }
        .btn:hover { background: var(--accent-hover); color: #fff; }
        .btn-outline { background: transparent; border: 1px solid var(--border); color: var(--text); }
        .btn-outline:hover { border-color: var(--accent); color: var(--accent); background: transparent; }
        .btn-danger { background: var(--danger); color: #fff; }
        .container { max-width: 1180px; margin: 24px auto; padding: 0 18px; }
        .flash {
            background: rgba(56, 189, 248, 0.14); border: 1px solid var(--accent);
            color: #e0f2fe; padding: 12px 16px; border-radius: 8px; margin-bottom: 20px; font-size: 0.9rem;
        }
        .admin-panel {
            background: var(--card); border: 1px solid var(--accent); border-radius: 10px;
            padding: 20px; margin-bottom: 28px;
        }
        .admin-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; flex-wrap: wrap; gap: 8px; }
        .admin-header h2 { font-size: 1.05rem; color: var(--accent); }
        .pill-ok { font-size: 0.75rem; background: rgba(16, 185, 129, 0.15); color: var(--success); padding: 4px 10px; border-radius: 20px; border: 1px solid rgba(16, 185, 129, 0.4); }
        .pill-local { font-size: 0.75rem; background: rgba(245, 158, 11, 0.15); color: var(--warn); padding: 4px 10px; border-radius: 20px; border: 1px solid rgba(245, 158, 11, 0.4); }
        .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; }
        label { display: block; font-size: 0.8rem; color: var(--muted); margin-bottom: 4px; }
        input, select {
            width: 100%; background: #090d14; border: 1px solid var(--border);
            color: var(--text); padding: 9px 11px; border-radius: 6px; font-size: 0.9rem;
        }
        .toolbar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 20px; }
        .filters { display: flex; flex-wrap: wrap; gap: 8px; }
        .filter-btn {
            background: var(--card); border: 1px solid var(--border); color: var(--muted);
            padding: 6px 14px; border-radius: 20px; font-size: 0.85rem; cursor: pointer;
        }
        .filter-btn.active, .filter-btn:hover { border-color: var(--accent); color: #fff; }
        .search-bg { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
        .search-bg input { width: 220px; padding: 7px 11px; font-size: 0.85rem; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(265px, 1fr)); gap: 18px; }
        .card {
            background: var(--card); border: 1px solid var(--border); border-radius: 10px;
            overflow: hidden; display: flex; flex-direction: column;
        }
        .preview-box {
            height: 195px; display: flex; align-items: center; justify-content: center; padding: 18px;
            border-bottom: 1px solid var(--border);
        }
        .preview-box.checker {
            background-color: #192130;
            background-image: linear-gradient(45deg, #121824 25%, transparent 25%),
                              linear-gradient(-45deg, #121824 25%, transparent 25%),
                              linear-gradient(45deg, transparent 75%, #121824 75%),
                              linear-gradient(-45deg, transparent 75%, #121824 75%);
            background-size: 20px 20px;
            background-position: 0 0, 0 10px, 10px -10px, -10px 0px;
        }
        .preview-box.dark { background: #06080d; }
        .preview-box.light { background: #f8fafc; }
        .preview-box img { max-width: 100%; max-height: 100%; object-fit: contain; }
        .card-body { padding: 14px; flex: 1; display: flex; flex-direction: column; justify-content: space-between; }
        .badge {
            display: inline-block; font-size: 0.72rem; font-weight: 700; text-transform: uppercase;
            background: rgba(56, 189, 248, 0.15); color: var(--accent); padding: 3px 8px;
            border-radius: 4px; margin-bottom: 6px;
        }
        .card-title { font-size: 1rem; font-weight: 600; margin-bottom: 4px; }
        .card-notes { font-size: 0.82rem; color: var(--muted); margin-bottom: 12px; }
        .card-meta { font-size: 0.74rem; color: #64748b; margin-bottom: 12px; word-break: break-all; }
        .card-actions { display: flex; flex-wrap: wrap; gap: 8px; }
        .card-actions .btn { flex: 1; justify-content: center; }
        .login-box {
            max-width: 380px; margin: 40px auto; background: var(--card);
            border: 1px solid var(--border); padding: 24px; border-radius: 10px;
        }
    </style>
</head>
<body>
<header>
    <div class="brand">
        <h1>Vortex Ghost Severe Weather Chasing and Research</h1>
        <span>Official Logo & Asset Vault</span>
    </div>
    <div class="nav-actions">
        <a href="{{ url_for('api_catalog') }}" class="btn btn-outline">JSON Feed</a>
        <a href="{{ url_for('download_all_zip') }}" class="btn btn-outline">Download All (.ZIP)</a>
        {% if is_admin %}
            <a href="{{ url_for('logout') }}" class="btn btn-danger">Exit Admin</a>
        {% else %}
            <a href="{{ url_for('login') }}" class="btn btn-outline">Admin Login</a>
        {% endif %}
    </div>
</header>

<div class="container">
    {% with messages = get_flashed_messages() %}
        {% if messages %}
            {% for msg in messages %}
                <div class="flash">{{ msg }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    {% if show_login %}
        <div class="login-box">
            <h2 style="margin-bottom: 12px; font-size: 1.1rem;">Admin Access</h2>
            <form method="POST" action="{{ url_for('login') }}">
                <label>Admin Password</label>
                <input type="password" name="password" placeholder="Enter admin password" required style="margin-bottom: 14px;">
                <div style="display: flex; gap: 8px;">
                    <button type="submit" class="btn" style="flex: 1; justify-content: center;">Unlock Controls</button>
                    <a href="{{ url_for('index') }}" class="btn btn-outline">Cancel</a>
                </div>
            </form>
        </div>
    {% else %}
        {% if is_admin %}
        <div class="admin-panel">
            <div class="admin-header">
                <h2>+ Upload New Logo</h2>
                {% if github_configured %}
                    <span class="pill-ok">GitHub Cloud Sync ({{ github_repo }})</span>
                {% else %}
                    <span class="pill-local">Local Preview Mode</span>
                {% endif %}
            </div>
            <form method="POST" action="{{ url_for('upload_logo') }}" enctype="multipart/form-data">
                <div class="form-grid">
                    <div>
                        <label>Logo Title</label>
                        <input type="text" name="title" placeholder="e.g. Primary Storm Emblem" required>
                    </div>
                    <div>
                        <label>Section</label>
                        <select name="division">
                            {% for div in divisions %}
                                <option value="{{ div }}">{{ div }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    <div>
                        <label>Notes (Optional)</label>
                        <input type="text" name="notes" placeholder="e.g. Transparent PNG for overlays">
                    </div>
                    <div>
                        <label>Logo File (PNG, SVG, JPG, WEBP • Max 10MB)</label>
                        <input type="file" name="logo_file" accept=".png,.svg,.jpg,.jpeg,.webp" required>
                    </div>
                </div>
                <div style="margin-top: 14px;">
                    <button type="submit" class="btn">Upload Logo</button>
                </div>
            </form>
        </div>
        {% endif %}

        <div class="toolbar">
            <div class="filters">
                <button class="filter-btn active" onclick="setDivision('ALL', this)">All ({{ logos|length }})</button>
                {% for div in divisions %}
                    <button class="filter-btn" onclick="setDivision('{{ div }}', this)">{{ div }}</button>
                {% endfor %}
            </div>
            <div class="search-bg">
                <input type="search" id="searchInput" placeholder="Search logos..." oninput="applyFilters()">
                <button class="filter-btn active" onclick="setBg('checker', this)">Checker</button>
                <button class="filter-btn" onclick="setBg('dark', this)">Dark</button>
                <button class="filter-btn" onclick="setBg('light', this)">Light</button>
            </div>
        </div>

        {% if logos %}
        <div class="grid" id="logoGrid">
            {% for logo in logos %}
            <div class="card"
                 data-division="{{ logo.division }}"
                 data-search="{{ (logo.title ~ ' ' ~ (logo.notes or '') ~ ' ' ~ logo.filename ~ ' ' ~ (logo.sha256 or '')[:12])|lower }}">
                <div class="preview-box checker">
                    <img src="{{ url_for('preview_logo', item_id=logo.id) }}" alt="{{ logo.title }}" loading="lazy">
                </div>
                <div class="card-body">
                    <div>
                        <span class="badge">{{ logo.division }}</span>
                        <div class="card-title">{{ logo.title }}</div>
                        {% if logo.notes %}<div class="card-notes">{{ logo.notes }}</div>{% endif %}
                        <div class="card-meta">
                            {{ logo.filename }} • Added {{ logo.uploaded_at }}
                            {% if logo.sha256 %}<br>SHA-256: {{ logo.sha256[:12] }}...{% endif %}
                        </div>
                    </div>
                    <div class="card-actions">
                        <a href="{{ url_for('download_logo', item_id=logo.id) }}" class="btn">Download</a>
                        <button type="button" class="btn btn-outline"
                                data-link="{{ logo.raw_url or url_for('preview_logo', item_id=logo.id, _external=True) }}"
                                onclick="copyLink(this)">Copy Link</button>
                        {% if is_admin %}
                            <form method="POST" action="{{ url_for('delete_logo', item_id=logo.id) }}" onsubmit="return confirm('Delete this logo?');">
                                <button type="submit" class="btn btn-danger">Delete</button>
                            </form>
                        {% endif %}
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>
        {% else %}
            <p style="color: var(--muted); text-align: center; padding: 45px 0;">
                No logos uploaded yet. Log in as Admin to upload your first logo.
            </p>
        {% endif %}
    {% endif %}
</div>

<script>
let activeDivision = 'ALL';
function setDivision(division, btn) {
    activeDivision = division;
    document.querySelectorAll('.filters .filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    applyFilters();
}
function applyFilters() {
    const q = (document.getElementById('searchInput')?.value || '').trim().toLowerCase();
    document.querySelectorAll('.card').forEach(card => {
        const divMatch = activeDivision === 'ALL' || card.dataset.division === activeDivision;
        const textMatch = !q || (card.dataset.search || '').includes(q);
        card.style.display = (divMatch && textMatch) ? 'flex' : 'none';
    });
}
function setBg(mode, btn) {
    document.querySelectorAll('.search-bg .filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.querySelectorAll('.preview-box').forEach(box => {
        box.classList.remove('checker', 'dark', 'light');
        box.classList.add(mode);
    });
}
function copyLink(btn) {
    const url = btn.dataset.link;
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(() => {
            const orig = btn.textContent;
            btn.textContent = 'Copied';
            setTimeout(() => { btn.textContent = orig; }, 1200);
        });
    } else {
        prompt('Copy asset link:', url);
    }
}
</script>
</body>
</html>
"""


@app.errorhandler(413)
def too_large(_e):
    flash("File too large. Maximum upload size is 10 MB.")
    return redirect(url_for("index"))


@app.route("/")
def index():
    logos, _ = load_catalog()
    return render_template_string(
        HTML_TEMPLATE, logos=logos, divisions=DIVISIONS,
        is_admin=session.get("is_admin", False), show_login=False,
        github_configured=use_github(), github_repo=GITHUB_REPO,
    )


@app.route("/api/catalog.json")
def api_catalog():
    catalog, _ = load_catalog()
    safe = [
        {
            "id": x["id"],
            "title": x["title"],
            "division": x["division"],
            "notes": x.get("notes", ""),
            "filename": x["filename"],
            "sha256": x.get("sha256", ""),
            "url": x.get("raw_url") or url_for("preview_logo", item_id=x["id"], _external=True),
            "uploaded_at": x.get("uploaded_at", ""),
        }
        for x in catalog
    ]
    return jsonify({"count": len(safe), "logos": safe})


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["is_admin"] = True
            flash("Admin mode unlocked.")
            return redirect(url_for("index"))
        flash("Incorrect admin password.")
    return render_template_string(
        HTML_TEMPLATE, logos=[], divisions=DIVISIONS, is_admin=False,
        show_login=True, github_configured=use_github(), github_repo=GITHUB_REPO,
    )


@app.route("/logout")
def logout():
    session.pop("is_admin", None)
    flash("Logged out of Admin mode.")
    return redirect(url_for("index"))


@app.route("/upload", methods=["POST"])
def upload_logo():
    if not session.get("is_admin"):
        flash("Unauthorized.")
        return redirect(url_for("index"))

    file = request.files.get("logo_file")
    title = request.form.get("title", "").strip()
    division = request.form.get("division", "Vortex Ghost Weather").strip()
    if division not in DIVISIONS:
        division = "Miscellaneous"
    notes = request.form.get("notes", "").strip()

    if not file or not file.filename or not title:
        flash("Provide both a title and a logo file.")
        return redirect(url_for("index"))

    if not allowed_file(file.filename):
        flash("Unsupported file type. Use PNG, SVG, JPG, JPEG, or WEBP.")
        return redirect(url_for("index"))

    clean_name = secure_filename(file.filename)
    file_bytes = file.read()
    if not file_bytes:
        flash("Uploaded file is empty.")
        return redirect(url_for("index"))

    file_sha256 = hashlib.sha256(file_bytes).hexdigest()
    existing_catalog, _ = load_catalog()
    if any(x.get("sha256") == file_sha256 for x in existing_catalog):
        flash("Warning: an identical logo file is already in the vault; added as a new entry.")

    item_id = str(int(time.time() * 1000))
    folder = division.replace(" ", "_")
    rel_path = f"logos/{folder}/{item_id}_{clean_name}"

    if use_github():
        status, err = gh_put_file(rel_path, file_bytes, f"Add logo: {title}")
        if status not in (200, 201):
            flash(f"GitHub upload error: {err[:140]}")
            return redirect(url_for("index"))
        raw_url = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{GITHUB_BRANCH}/{rel_path}"
    else:
        full_path = os.path.join(LOCAL_VAULT_DIR, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "wb") as f:
            f.write(file_bytes)
        raw_url = ""

    entry = {
        "id": item_id,
        "title": title,
        "division": division,
        "notes": notes,
        "filename": clean_name,
        "sha256": file_sha256,
        "repo_path": rel_path,
        "raw_url": raw_url,
        "uploaded_at": datetime.now().strftime("%Y-%m-%d"),
    }
    ok, err = save_catalog_with_entry(new_entry=entry)
    if not ok:
        flash(f"Catalog save failed: {err[:140]}")
    else:
        flash(f"Uploaded '{title}'.")
    return redirect(url_for("index"))


def fetch_item_bytes(item):
    if use_github() and item.get("raw_url"):
        r = requests.get(item["raw_url"], timeout=15)
        return r.content if r.status_code == 200 else None
    full_path = os.path.join(LOCAL_VAULT_DIR, item["repo_path"])
    if os.path.exists(full_path):
        with open(full_path, "rb") as f:
            return f.read()
    return None


@app.route("/preview/<item_id>")
def preview_logo(item_id):
    catalog, _ = load_catalog()
    item = next((x for x in catalog if x["id"] == item_id), None)
    if not item:
        return "Not found", 404
    data = fetch_item_bytes(item)
    if not data:
        return "Missing file", 404
    return send_file(io.BytesIO(data), mimetype=guess_mime(item["filename"]))


@app.route("/download/<item_id>")
def download_logo(item_id):
    catalog, _ = load_catalog()
    item = next((x for x in catalog if x["id"] == item_id), None)
    if not item:
        return "Not found", 404
    data = fetch_item_bytes(item)
    if not data:
        return "Missing file", 404
    return send_file(
        io.BytesIO(data),
        mimetype=guess_mime(item["filename"]),
        as_attachment=True,
        download_name=item["filename"],
    )


@app.route("/download-all-zip")
def download_all_zip():
    catalog, _ = load_catalog()
    if not catalog:
        flash("No logos available to export.")
        return redirect(url_for("index"))
    zip_buffer = io.BytesIO()
    skipped = 0
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for item in catalog:
            data = fetch_item_bytes(item)
            if data:
                folder = item["division"].replace(" ", "_")
                zf.writestr(f"{folder}/{item['filename']}", data)
            else:
                skipped += 1
    zip_buffer.seek(0)
    if skipped:
        flash(f"Exported ZIP with {skipped} missing file(s) skipped.")
    return send_file(zip_buffer, mimetype="application/zip", as_attachment=True, download_name="Vortex_Ghost_Logos.zip")


@app.route("/delete/<item_id>", methods=["POST"])
def delete_logo(item_id):
    if not session.get("is_admin"):
        return redirect(url_for("index"))
    catalog, _ = load_catalog()
    item = next((x for x in catalog if x["id"] == item_id), None)
    if item:
        if use_github():
            _, file_sha = gh_get_file(item["repo_path"])
            if file_sha:
                gh_delete_file(item["repo_path"], file_sha, f"Delete logo: {item['title']}")
        else:
            full_path = os.path.join(LOCAL_VAULT_DIR, item["repo_path"])
            if os.path.exists(full_path):
                os.remove(full_path)
        save_catalog_with_entry(delete_id=item_id)
        flash(f"Removed '{item['title']}'.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
