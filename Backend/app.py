from flask import Flask, request, jsonify
import subprocess
import os
import sys                    # FIX 1: needed for sys.executable
import uuid
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

BASE_DIR    = os.path.abspath(os.path.dirname(__file__))
INPUT_DIR   = os.path.join(BASE_DIR, "input")
OUTPUT_FILE = os.path.join(BASE_DIR, "armv8_output.s")   # matches compiler.py

# FIX 5/6: ensure required directories exist at startup, not just input/
for _dir in [INPUT_DIR,
             os.path.join(BASE_DIR, "output"),
             os.path.join(BASE_DIR, "errors")]:
    os.makedirs(_dir, exist_ok=True)


@app.route('/compile', methods=['POST'])
def compile_code():
    print("Received a request at /compile")

    data = request.get_json()
    if not data:
        return jsonify({"output": "No JSON body received.", "success": False}), 400

    code = data.get('code', '').strip()
    if not code:
        return jsonify({"output": "No code provided.", "success": False}), 400

    print("Request JSON data:", data)

    # Write the C source to a uniquely-named temp file
    temp_filename = f"input_temp_{uuid.uuid4().hex}.c"
    temp_filepath = os.path.join(INPUT_DIR, temp_filename)

    try:
        with open(temp_filepath, 'w') as f:
            f.write(code)
        print(f"Saved input code to {temp_filepath}")
    except Exception as e:
        return jsonify({"output": f"Failed to save input file: {e}", "success": False}), 500

    # FIX 1: use sys.executable so the subprocess inherits the active venv's Python
    # FIX 2: set cwd=BASE_DIR so relative imports inside compiler.py resolve correctly
    compiler_path = os.path.join(BASE_DIR, "compiler.py")
    cmd = [sys.executable, compiler_path, temp_filepath]
    print(f"Running command: {' '.join(cmd)}")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=BASE_DIR          # FIX 2: working directory is Backend/
            # NOTE: no check=True — we handle returncode ourselves for better error messages
        )
        print("Compiler stdout:", result.stdout)
        print("Compiler stderr:", result.stderr)
    except Exception as e:
        _cleanup(temp_filepath)
        return jsonify({"output": f"Failed to launch compiler: {e}", "success": False}), 500
    finally:
        _cleanup(temp_filepath)

    if result.returncode != 0:
        # Surface the real Python traceback to the frontend — invaluable for debugging
        error_detail = result.stderr.strip() or result.stdout.strip() or "Unknown error."
        print(f"Compilation failed (exit {result.returncode}):\n{error_detail}")
        return jsonify({"output": f"Compilation failed:\n{error_detail}", "success": False}), 400

    # Read the ARM assembly output written by compiler.py
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, 'r') as f:
                output_asm = f.read()
            print(f"Read output file {OUTPUT_FILE}")
        except Exception as e:
            output_asm = f"Failed to read output file: {e}"
            print(output_asm)
            return jsonify({"output": output_asm, "success": False}), 500
    else:
        msg = (
            "ARM output file not found after compilation.\n"
            f"Expected: {OUTPUT_FILE}\n"
            f"Compiler stdout:\n{result.stdout}"
        )
        print(msg)
        return jsonify({"output": msg, "success": False}), 500

    return jsonify({"output": output_asm, "success": True})


def _cleanup(path):
    try:
        if os.path.exists(path):
            os.remove(path)
            print(f"Deleted temp file {path}")
    except Exception as e:
        print(f"Warning: could not delete temp file {path}: {e}")


if __name__ == "__main__":
    print(f"Flask using Python: {sys.executable}")
    print(f"BASE_DIR: {BASE_DIR}")
    app.run(host="0.0.0.0", port=5000, debug=True)