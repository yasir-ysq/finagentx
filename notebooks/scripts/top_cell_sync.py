# =============================================================================
# 🔄 DOCKER FAISS INDEX SYNC - Top Cell for Jupyter Notebook
# =============================================================================
#
# Add this cell to the TOP of your Jupyter notebook to:
# 1. Sync the FAISS index from Docker volumes to the local path
# 2. Handle any additional sync operations
# 3. Set up correct paths for the notebook to work
#
# =============================================================================
import sys
from pathlib import Path

# Add project root to Python path
PROJECT_ROOT = Path.cwd().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Add src/ to path for imports
src_path = PROJECT_ROOT / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

print("🔄 Setting up notebook environment...")
print(f"   Project root: {PROJECT_ROOT}")

# =============================================================================
# STEP 1: Sync Docker FAISS Index
# =============================================================================
try:
    from notebooks.scripts.notebook_docker_solution import sync_faiss_index_to_notebook

    print("\n1️⃣ Syncing FAISS index from Docker volume...")
    local_faiss_path = sync_faiss_index_to_notebook(PROJECT_ROOT)

    print(f"✅ FAISS index synced to: {local_faiss_path}")

    # Set the INDEX_PATH for the notebook
    INDEX_PATH = local_faiss_path

except ImportError as e:
    print(f"❌ Could not import Docker sync function: {e}")
    print("   Make sure notebooks/scripts/notebook_docker_solution.py exists")

    # Fallback path
    INDEX_PATH = PROJECT_ROOT / "data" / "faiss_index"
    if INDEX_PATH.exists():
        print(f"✅ Using existing local FAISS index: {INDEX_PATH}")
    else:
        print(f"❌ Local FAISS index not found at: {INDEX_PATH}")

except Exception as e:
    print(f"❌ Error syncing FAISS index: {e}")
    INDEX_PATH = PROJECT_ROOT / "data" / "faiss_index"

# =============================================================================
# STEP 2: Additional Sync Operations (if sync_docker_index.py exists)
# =============================================================================
try:
    # Try to import and run additional sync if it exists
    import importlib.util

    sync_docker_index_path = (
        PROJECT_ROOT / "notebooks" / "scripts" / "sync_docker_index.py"
    )
    if sync_docker_index_path.exists():
        print("\n2️⃣ Running additional sync operations...")

        # Load the module dynamically
        spec = importlib.util.spec_from_file_location(
            "sync_docker_index", sync_docker_index_path
        )
        sync_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sync_module)

        # Look for a sync function
        if hasattr(sync_module, "sync_docker_index"):
            sync_module.sync_docker_index(PROJECT_ROOT)
            print("✅ Additional sync completed")
        elif hasattr(sync_module, "main"):
            sync_module.main()
            print("✅ Additional sync completed")
        else:
            print("⚠️  sync_docker_index.py found but no sync function detected")
    else:
        print("\n2️⃣ No additional sync script found (sync_docker_index.py)")

except ImportError as e:
    print(f"\n2️⃣ Could not import additional sync: {e}")
except Exception as e:
    print(f"\n2️⃣ Error in additional sync: {e}")

# =============================================================================
# STEP 3: Verify Setup
# =============================================================================
print("\n🎯 Notebook Setup Complete!")
print(f"   INDEX_PATH: {INDEX_PATH}")
print(f"   Path exists: {INDEX_PATH.exists()}")

if INDEX_PATH.exists():
    files = list(INDEX_PATH.glob("*"))
    print(f"   Files: {[f.name for f in files]}")
else:
    print("   ⚠️  FAISS index not found at expected path")

print("\n" + "=" * 60)
print("🚀 Ready to explore FAISS index!")
print("=" * 60)

# =============================================================================
# Continue with your regular notebook imports below this cell...
# =============================================================================

# Example of how to use the synced index:
# from langchain_community.vectorstores import FAISS
# from embeddings import get_embeddings
#
# if INDEX_PATH.exists():
#     embeddings = get_embeddings()
#     vector_store = FAISS.load_local(str(INDEX_PATH), embeddings)
#     print(f"✅ Loaded FAISS index with {vector_store.index.ntotal} vectors")
# else:
#     print("❌ No FAISS index available")
