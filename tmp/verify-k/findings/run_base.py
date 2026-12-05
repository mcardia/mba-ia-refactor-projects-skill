"""Run a baseline Flask app (cwd = scratch copy) on a given port without touching its source."""
import sys, os
sys.path.insert(0, os.getcwd())
sys.dont_write_bytecode = True
from app import app
app.run(host="127.0.0.1", port=int(sys.argv[1]), debug=False, use_reloader=False)
