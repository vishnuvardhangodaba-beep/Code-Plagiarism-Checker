"""Flask interface for the Code Plagiarism Checker."""

from datetime import datetime, timezone
import json
import os
import secrets

from flask import Flask, Response, flash, redirect, render_template, request, url_for
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.utils import secure_filename

from analyzer import compare_many
from report_generator import generate_csv, generate_pdf
from tokenizer import SUPPORTED_EXTENSIONS

MAX_FILE_BYTES = 1 * 1024 * 1024
MAX_FILES = 8
ALLOWED_EXTENSIONS = set(SUPPORTED_EXTENSIONS)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
report_serializer = URLSafeTimedSerializer(app.secret_key, salt="plagiarism-report-export")
app.config.update(MAX_CONTENT_LENGTH=MAX_FILE_BYTES * MAX_FILES + 64 * 1024,
                  MAX_FILE_BYTES=MAX_FILE_BYTES, MAX_FILES=MAX_FILES)


@app.route("/")
def home():
    return render_template("index.html", max_file_mb=MAX_FILE_BYTES // (1024 * 1024),
                           max_files=MAX_FILES, extensions=sorted(ALLOWED_EXTENSIONS))


@app.route("/check", methods=["POST"])
def check():
    uploads = request.files.getlist("files")
    # Backward compatibility for clients of the original two-input form.
    if not uploads:
        uploads = [request.files.get("file1"), request.files.get("file2")]
    uploads = [item for item in uploads if item and item.filename]
    if len(uploads) < 2:
        flash("Choose at least two source files to compare.", "error")
        return redirect(url_for("home"))
    if len(uploads) > MAX_FILES:
        flash(f"You can compare up to {MAX_FILES} files at once.", "error")
        return redirect(url_for("home"))

    files = []
    seen_names = set()
    for item in uploads:
        safe_name = secure_filename(item.filename)
        if not safe_name or "." not in safe_name:
            flash("One or more filenames are invalid.", "error")
            return redirect(url_for("home"))
        extension = "." + safe_name.rsplit(".", 1)[-1].lower()
        if extension not in ALLOWED_EXTENSIONS:
            flash(f"Unsupported file type: {safe_name}. Supported types: {', '.join(sorted(ALLOWED_EXTENSIONS))}.", "error")
            return redirect(url_for("home"))
        if safe_name.lower() in seen_names:
            flash("Each uploaded file must have a unique filename.", "error")
            return redirect(url_for("home"))
        seen_names.add(safe_name.lower())
        raw = item.stream.read(MAX_FILE_BYTES + 1)
        item.close()
        if len(raw) > MAX_FILE_BYTES:
            flash(f"{safe_name} exceeds the {MAX_FILE_BYTES // (1024 * 1024)} MB per-file limit.", "error")
            return redirect(url_for("home"))
        try:
            source = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            flash(f"{safe_name} must be a UTF-8 text source file.", "error")
            return redirect(url_for("home"))
        files.append((safe_name, source))

    try:
        results = compare_many(files)
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("home"))
    analysis_date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    report_token = report_serializer.dumps({"results": results, "analysis_date": analysis_date})
    return render_template("result.html", results=results, analysis_date=analysis_date,
                           report_token=report_token)


def _report_payload():
    try:
        payload = report_serializer.loads(request.form.get("report_token", ""), max_age=3600)
        results = payload["results"]
        if not isinstance(results, list) or not results or len(results) > MAX_FILES * (MAX_FILES - 1) // 2:
            raise ValueError
        for result in results:
            if (not isinstance(result, dict) or not isinstance(result.get("similarity"), (int, float))
                    or not 0 <= result["similarity"] <= 100
                    or not isinstance(result.get("matches", []), list)):
                raise ValueError
            for match in result.get("matches", []):
                if (not isinstance(match, dict)
                        or not all(isinstance(match.get(key), int) for key in
                                   ("line1_start", "line1_end", "line2_start", "line2_end"))
                        or not all(isinstance(match.get(key, ""), str) for key in ("code1", "code2"))):
                    raise ValueError
        return results
    except (ValueError, TypeError, KeyError, BadSignature, json.JSONDecodeError):
        return None


@app.post("/report/<kind>")
def download_report(kind):
    if kind not in {"csv", "pdf"}:
        return "Not found", 404
    results = _report_payload()
    if results is None:
        return "Invalid report data", 400
    try:
        date = report_serializer.loads(request.form.get("report_token", ""), max_age=3600)["analysis_date"]
    except (BadSignature, KeyError, TypeError):
        date = ""
    if not date:
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if kind == "csv":
        return Response(generate_csv(results, date), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=plagiarism-analysis.csv"})
    return Response(generate_pdf(results, date), mimetype="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=plagiarism-analysis.pdf"})


@app.errorhandler(413)
def too_large(_error):
    return render_template("index.html", max_file_mb=MAX_FILE_BYTES // (1024 * 1024),
                           max_files=MAX_FILES, extensions=sorted(ALLOWED_EXTENSIONS),
                           upload_error="The upload is too large. Each file must be at most 1 MB.",
                           ), 413


@app.errorhandler(500)
def internal_error(_error):
    app.logger.exception("Unhandled application error")
    return render_template("error.html"), 500


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
