"""webapp.py

A tiny Flask web front-end for the prompt generator.

Run:
  pip install -r requirements.txt
  python webapp.py

Open http://127.0.0.1:5000/ in a browser.
"""
from __future__ import annotations

import json
from flask import Flask, render_template, request, jsonify, make_response
from prompt_generator import (
    generate_prompt,
    preview_tags,
    load_templates,
    add_template,
    load_history,
    append_history,
    clear_history,
)

app = Flask(__name__)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/api/generate", methods=["POST"])
def api_generate():
    data = request.get_json() or request.form or request.args
    try:
        num_tags = int(data.get("num_tags", 6))
        limit = int(data.get("limit", 100))
        only_explicit = data.get("only_explicit") in ("true", "1", "on", True)
        safe = data.get("safe") in ("true", "1", "on", True)
        tags = data.get("tags") or None
        template = data.get("template") or None
        strict = data.get("strict") in ("true", "1", "on", True)
    except Exception as e:
        return jsonify({"error": f"Invalid input: {e}"}), 400

    try:
        prompt = generate_prompt(
            num_tags=num_tags,
            limit=limit,
            only_explicit=only_explicit,
            safe=safe,
            tags=tags,
            template=template,
            strict=strict,
        )
        # Record in history
        entry = {
            "prompt": prompt,
            "timestamp": int(__import__("time").time()),
            "options": {
                "num_tags": num_tags,
                "limit": limit,
                "only_explicit": only_explicit,
                "safe": safe,
                "tags": tags,
                "template": template,
                "strict": strict,
            },
        }
        append_history(entry)
        return jsonify({"prompt": prompt})
    except Exception as e:
        return jsonify({"error": str(e)}), 400




@app.route("/api/preview", methods=["POST"])
def api_preview():
    data = request.get_json() or request.form or request.args
    try:
        num_tags = int(data.get("num_tags", 6))
        limit = int(data.get("limit", 100))
        only_explicit = data.get("only_explicit") in ("true", "1", "on", True)
        safe = data.get("safe") in ("true", "1", "on", True)
        tags = data.get("tags") or None
        strict = data.get("strict") in ("true", "1", "on", True)
    except Exception as e:
        return jsonify({"error": f"Invalid input: {e}"}), 400

    try:
        picked = preview_tags(
            num_tags=num_tags,
            limit=limit,
            only_explicit=only_explicit,
            safe=safe,
            tags=tags,
            strict=strict,
        )
        return jsonify({"tags": picked})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/templates", methods=["GET"])
def api_templates_get():
    return jsonify({"templates": load_templates()})


@app.route("/api/templates", methods=["POST"])
def api_templates_post():
    data = request.get_json() or {}
    tpl = data.get("template")
    if not tpl or not isinstance(tpl, str):
        return jsonify({"error": "Missing or invalid 'template' field"}), 400
    templates = add_template(tpl)
    return jsonify({"templates": templates})


@app.route("/api/history", methods=["GET"])
def api_history_get():
    return jsonify({"history": load_history()})


@app.route("/api/clear-history", methods=["POST"])
def api_clear_history():
    clear_history()
    return jsonify({"ok": True})


@app.route("/api/download-history", methods=["GET"])
def api_download_history():
    h = load_history()
    body = json.dumps(h, ensure_ascii=False, indent=2)
    resp = make_response(body)
    resp.headers["Content-Type"] = "application/json; charset=utf-8"
    resp.headers["Content-Disposition"] = "attachment; filename=prompt_history.json"
    return resp


@app.route("/api/shutdown", methods=["POST"])
def api_shutdown():
    # Allow only local shutdowns for safety
    remote = request.remote_addr
    if remote not in ("127.0.0.1", "::1", "localhost"):
        return jsonify({"error": "Forbidden"}), 403
    func = request.environ.get("werkzeug.server.shutdown")
    if func is None:
        return jsonify({"error": "Not running with the Werkzeug Server"}), 500
    func()
    return jsonify({"ok": True, "message": "Server shutting down..."})


if __name__ == "__main__":
    app.run(debug=True)
