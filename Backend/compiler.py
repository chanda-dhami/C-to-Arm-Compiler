import os
import sys
import time
import argparse
import platform
import subprocess as sp

# ── Path setup ────────────────────────────────────────────────────────────────
# script_dir = Backend/   (where this file lives)
script_dir = os.path.dirname(os.path.abspath(__file__))

# FIX 3: add Backend/modules/ to sys.path ONCE, then use bare module names
# everywhere — do NOT mix "modules.cparser" with bare imports.
modules_dir = os.path.join(script_dir, "modules")
if modules_dir not in sys.path:
    sys.path.insert(0, modules_dir)

# ── Module imports ─────────────────────────────────────────────────────────────
# FIX 3: was "from modules.cparser import Parser" — wrong when sys.path already
#         points inside modules/.  Use the same bare-name style as the other imports.
from cparser import Parser
from scanner import Scanner, SymbolTableManager
from semantic_analyser import SemanticAnalyser
from code_gen import CodeGen, MemoryManager
from ir_to_armv8 import main as genARM  # FIX 4: if this file is missing, see README note below

# ── Memory limit (Linux only) ─────────────────────────────────────────────────
MAX_VIRTUAL_MEMORY = 50 * 1024 * 1024  # 50 MB

def limit_virtual_memory():
    # FIX: resource module is Unix-only; guard it so Windows doesn't crash on import
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (MAX_VIRTUAL_MEMORY, MAX_VIRTUAL_MEMORY))
    except ImportError:
        pass   # Windows — skip silently


# ── Ensure output/errors directories exist ────────────────────────────────────
# FIX 5/6: create the directories compiler.py writes into so file-open never
#           raises FileNotFoundError regardless of how the project was cloned.
for _dir in [os.path.join(script_dir, "output"),
             os.path.join(script_dir, "errors"),
             os.path.join(script_dir, "input")]:
    os.makedirs(_dir, exist_ok=True)


def compile(args):
    flag_lex = False
    flag_syn = False
    flag_sem = False
    print("Compiling", args.source_file)

    SymbolTableManager.init()
    MemoryManager.init()

    parser = Parser(args.source_file)

    start = time.time()
    parser.parse()
    elapsed = time.time() - start
    print(f"Compilation took {elapsed:.6f} s")

    # Optionally save auxiliary outputs
    if args.abstract_syntax_tree:
        parser.save_parse_tree()
    if args.symbol_table:
        parser.scanner.save_symbol_table()
    if args.tokens:
        parser.scanner.save_tokens()
    if args.error_files:
        parser.save_syntax_errors()
        parser.scanner.save_lexical_errors()
        parser.semantic_analyzer.save_semantic_errors()

    parser.code_generator.save_output()

    # Collect error strings
    lexical_errors  = parser.scanner.lexical_errors.strip()
    syntax_errors   = parser.syntax_errors.strip()
    semantic_errors = parser.semantic_analyzer.semantic_errors.strip()

    if lexical_errors  != "There is no lexical errors.":
        flag_lex = True
    if syntax_errors   != "There is no syntax error.":
        flag_syn = True
    if semantic_errors != "The input program is semantically correct.":
        flag_sem = True

    has_errors = bool(flag_lex or flag_sem or flag_syn)

    if has_errors:
        print("Compilation failed due to the following errors:\n")
        if flag_lex:
            print("Lexical Errors:\n" + lexical_errors)
        if flag_syn:
            print("Syntax Errors:\n" + syntax_errors)
        if flag_sem:
            print("Semantic Errors:\n" + semantic_errors)

        # Write errors to the ARM output file so app.py can read and display them
        output_path = os.path.join(script_dir, "armv8_output.s")
        with open(output_path, "w") as f:
            if flag_lex:
                f.write("Lexical Errors:\n" + lexical_errors + "\n\n")
            if flag_syn:
                f.write("Syntax Errors:\n" + syntax_errors + "\n\n")
            if flag_sem:
                f.write("Semantic Errors:\n" + semantic_errors + "\n")

        # Exit with non-zero so app.py knows compilation failed
        sys.exit(1)

    else:
        print("Compilation successful!")
        genARM()

    # Optionally execute the compiled program
    if args.run:
        print("Executing compiled program")
        plat = platform.system()

        if plat == "Windows":
            tester_file = os.path.join(script_dir, "interpreter", "tester_Windows.exe")
        elif plat == "Linux":
            tester_file = os.path.join(script_dir, "interpreter", "tester_Linux.out")
        elif plat == "Darwin":
            tester_file = os.path.join(script_dir, "interpreter", "tester_Mac.out")
        else:
            raise RuntimeError("Unsupported operating system!")

        output_file = os.path.join(script_dir, "output", "output.txt")
        output_dir  = os.path.dirname(output_file)

        if os.path.exists(output_file):
            preexec_fn = limit_virtual_memory if plat == "Linux" else None
            stderr     = sp.PIPE if not args.verbose else None

            try:
                start = time.time()
                tester_output = sp.check_output(
                    tester_file,
                    cwd=output_dir,
                    stderr=stderr,
                    timeout=10,
                    preexec_fn=preexec_fn
                ).decode("utf-8")
                elapsed = time.time() - start

                if not args.verbose:
                    tester_output = "\n".join([
                        line.replace("PRINT", "").strip()
                        for line in tester_output.splitlines()
                        if line.startswith("PRINT")
                    ])
                print(f"Execution took {elapsed:.6f} s")
                print("Program output:")
                print(tester_output)
            except sp.TimeoutExpired:
                print("RuntimeError: Execution timed out!")


if __name__ == "__main__":
    arg_parser = argparse.ArgumentParser(description='Simple C Compiler written in Python')
    arg_parser.add_argument("source_file",   help="Path to C source file.")
    arg_parser.add_argument('-r',   '--run',                  action='store_true')
    arg_parser.add_argument('-v',   '--verbose',              action='store_true')
    arg_parser.add_argument('-ef',  '--error-files',          action='store_true')
    arg_parser.add_argument('-ast', '--abstract-syntax-tree', action='store_true')
    arg_parser.add_argument('-st',  '--symbol-table',         action='store_true')
    arg_parser.add_argument('-t',   '--tokens',               action='store_true')

    args = arg_parser.parse_args()

    if not os.path.isabs(args.source_file):
        args.source_file = os.path.abspath(args.source_file)

    compile(args)