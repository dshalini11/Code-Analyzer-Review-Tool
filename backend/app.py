from flask import Flask, jsonify, request

from gemini_client import GeminiAnalyzer, GeminiClientError


app = Flask(__name__)
analyzer = GeminiAnalyzer()


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/models", methods=["GET"])
def models():
    api_key = (request.args.get("gemini_api_key") or "").strip()
    model_override = (request.args.get("model_override") or "").strip()
    if not api_key:
        return jsonify({"error": "gemini_api_key is required"}), 400

    try:
        chosen = analyzer.choose_latest_model(
            api_key=api_key, model_override=model_override
        )
        listed = analyzer.list_models(api_key=api_key)
        candidate_names = [
            m.get("name", "").split("/")[-1]
            for m in listed
            if analyzer._is_candidate_model(m)  # pylint: disable=protected-access
        ]
        return jsonify({"selected_model": chosen, "candidates": candidate_names})
    except GeminiClientError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/analyze", methods=["POST", "OPTIONS"])
def analyze():
    if request.method == "OPTIONS":
        return ("", 204)

    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip()
    language = (data.get("language") or "").strip()
    filename = (data.get("filename") or "").strip()
    api_key = (data.get("gemini_api_key") or "").strip()
    model_override = (data.get("model_override") or "").strip()

    if not code:
        return jsonify({"error": "code is required"}), 400
    if not api_key:
        return jsonify({"error": "gemini_api_key is required"}), 400
    if len(code) > 250000:
        return jsonify({"error": "code too large; max 250000 chars"}), 400

    try:
        result = analyzer.analyze_code(
            api_key=api_key,
            code=code,
            language=language,
            filename=filename,
            model_override=model_override,
        )
        return jsonify(result)
    except GeminiClientError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Unexpected server error: {exc}"}), 500


if __name__ == "__main__":
    port = 5000
    app.run(host="0.0.0.0", port=port, debug=True)
