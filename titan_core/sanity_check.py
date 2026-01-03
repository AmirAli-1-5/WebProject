import sys
import os

# Add titan_core to path
sys.path.append(os.getcwd())

try:
    from titan_core.app.main import app
    from titan_core.app.db.models import Client
    print("Imports successful. Syntax looks good.")
except Exception as e:
    print(f"Import failed: {e}")
    sys.exit(1)
