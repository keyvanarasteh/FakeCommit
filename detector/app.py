"""
Git Commit Forensics - Flask Web Panel
"""

from flask import Flask, render_template, request, jsonify
from analyzer import full_analysis
import os

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    repo_path = data.get("repo_path", "").strip()

    if not repo_path:
        return jsonify({"error": "Repo yolu belirtilmedi."}), 400

    repo_path = os.path.expanduser(repo_path)

    if not os.path.isdir(repo_path):
        return jsonify({"error": f"Klasör bulunamadı: {repo_path}"}), 400

    result = full_analysis(repo_path)

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
