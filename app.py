import io
import os
import shutil
import time
import uuid
import zipfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file, session

from answer_filler import apply_answers, build_answer_lookup
from config import CORRECT_ANSWER_SUFFIX, EXAM_TEMPLATE_SUFFIX, TAGS_SUFFIX
from loader import load_answers, load_main, load_mapping
from merger import apply_lookup, build_lookup
from writer import write_output

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24))
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB

TEMP_BASE = Path(__file__).parent / "temp_sessions"
TEMP_BASE.mkdir(exist_ok=True)
SESSION_TTL = 2 * 60 * 60  # 2 hours

ALL_SUFFIXES = (EXAM_TEMPLATE_SUFFIX, TAGS_SUFFIX, CORRECT_ANSWER_SUFFIX)


def extract_base(filename: str) -> str:
    stem = Path(filename).stem
    for suffix in ALL_SUFFIXES:
        if stem.endswith(suffix):
            return stem[: -len(suffix)]
    return stem


def cleanup_old_sessions():
    now = time.time()
    for d in TEMP_BASE.iterdir():
        if d.is_dir() and (now - d.stat().st_mtime) > SESSION_TTL:
            shutil.rmtree(d, ignore_errors=True)


def get_session_dir() -> Path:
    if "sid" not in session:
        session["sid"] = str(uuid.uuid4())
        cleanup_old_sessions()
    d = TEMP_BASE / session["sid"]
    d.mkdir(exist_ok=True)
    return d


def list_xlsx(directory: Path) -> list:
    if not directory.exists():
        return []
    return sorted(
        [f for f in directory.iterdir() if f.suffix == ".xlsx" and not f.name.startswith("~$")],
        key=lambda f: f.name,
    )


def build_stems(directory: Path) -> dict:
    result = {}
    for f in list_xlsx(directory):
        base = extract_base(f.name)
        if base not in result:
            result[base] = f
    return result


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    file_type = request.form.get("type")
    if file_type not in ("exam", "tags", "answer"):
        return jsonify({"error": "Invalid type"}), 400
    if "files" not in request.files:
        return jsonify({"error": "No files provided"}), 400

    dest = get_session_dir() / file_type
    dest.mkdir(exist_ok=True)

    uploaded = []
    for f in request.files.getlist("files"):
        name = Path(f.filename).name
        if not name.endswith(".xlsx") or name.startswith("~$"):
            continue
        f.save(dest / name)
        uploaded.append({"filename": name, "base": extract_base(name)})

    return jsonify({"uploaded": uploaded})


@app.route("/remove/<file_type>/<filename>", methods=["DELETE"])
def remove_file(file_type, filename):
    if file_type not in ("exam", "tags", "answer"):
        return jsonify({"error": "Invalid type"}), 400
    target = get_session_dir() / file_type / Path(filename).name
    if target.exists():
        target.unlink()
    return jsonify({"ok": True})


@app.route("/process", methods=["POST"])
def process():
    session_dir = get_session_dir()
    exam_dir    = session_dir / "exam"
    tags_dir    = session_dir / "tags"
    answer_dir  = session_dir / "answer"
    output_dir  = session_dir / "output"
    output_dir.mkdir(exist_ok=True)

    exam_stems = build_stems(exam_dir)
    if not exam_stems:
        return jsonify({"error": "No exam template files uploaded."}), 400

    tags_stems   = build_stems(tags_dir)
    answer_stems = build_stems(answer_dir)

    results = []
    for base, exam_path in sorted(exam_stems.items()):
        item = {
            "base": base, "exam": exam_path.name,
            "tags": None, "answers": None, "output": None,
            "rows": 0, "status": "ok", "warnings": [],
        }
        try:
            template_df, main_df, sheet_names = load_main(str(exam_path))
            item["rows"] = len(main_df)

            if base in answer_stems:
                answers_df, answer_col = load_answers(str(answer_stems[base]))
                main_df = apply_answers(main_df, build_answer_lookup(answers_df, answer_col))
                item["answers"] = answer_stems[base].name
            else:
                item["warnings"].append("No correct answer file — iscorrect columns unchanged")

            if base in tags_stems:
                tags_df = load_mapping(str(tags_stems[base]))
                main_df, unmatched = apply_lookup(main_df, build_lookup(tags_df))
                item["tags"] = tags_stems[base].name
                if unmatched:
                    item["warnings"].append(f"No TOPIC match for Question No.: {sorted(unmatched)}")
            else:
                item["warnings"].append("No tags file — metadata columns left blank")

            out_name = f"{base}_completed.xlsx"
            write_output(template_df, main_df, sheet_names, str(output_dir / out_name))
            item["output"] = out_name

        except Exception as exc:
            item["status"] = "error"
            item["error"] = str(exc)

        results.append(item)

    return jsonify({"results": results})


@app.route("/download/<filename>")
def download(filename):
    path = get_session_dir() / "output" / Path(filename).name
    if not path.exists():
        return "File not found", 404
    return send_file(
        str(path),
        as_attachment=True,
        download_name=path.name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route("/download-all")
def download_all():
    output_dir = get_session_dir() / "output"
    files = [f for f in output_dir.iterdir() if f.suffix == ".xlsx"] if output_dir.exists() else []
    if not files:
        return "No files to download", 404

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            zf.write(f, f.name)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="completed_files.zip", mimetype="application/zip")


@app.route("/clear", methods=["POST"])
def clear():
    shutil.rmtree(get_session_dir(), ignore_errors=True)
    session.clear()
    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
