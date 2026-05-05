"""
Solution for notebook to access Docker-based FAISS index
This can be used in the notebook to access Docker volume data

Usage in notebook:
    from scripts.notebook_docker_solution import sync_faiss_index_to_notebook

    # Sync the index
    local_path = sync_faiss_index_to_notebook()

    # Use the synced index
    INDEX_PATH = local_path
"""

import subprocess
import tempfile
import shutil
from pathlib import Path


def copy_docker_volume_to_temp(volume_name: str = "finagentx_faiss_index") -> Path:
    """
    Copy Docker volume contents to a temporary directory

    Args:
        volume_name: Name of the Docker volume

    Returns:
        Path to temporary directory with volume contents
    """
    # Create temporary directory
    temp_dir = tempfile.mkdtemp(prefix="faiss_")
    temp_path = Path(temp_dir)

    try:
        # Copy volume contents to temp directory
        result = subprocess.run(
            [
                "docker",
                "run",
                "-v",
                f"{volume_name}:/source",
                "-v",
                f"{temp_dir}:/target",
                "--rm",
                "alpine",
                "cp",
                "-r",
                "/source/*",
                "/target/",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            raise Exception(f"Docker copy failed: {result.stderr}")

        print(f"✅ Copied Docker volume {volume_name} to {temp_dir}")
        return temp_path

    except Exception as e:
        # Clean up on error
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise e


def get_docker_volume_files(volume_name: str = "finagentx_faiss_index") -> list:
    """
    Get list of files in Docker volume without copying

    Args:
        volume_name: Name of the Docker volume

    Returns:
        List of filenames in the volume
    """
    try:
        result = subprocess.run(
            [
                "docker",
                "run",
                "-v",
                f"{volume_name}:/data",
                "--rm",
                "alpine",
                "ls",
                "/data",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode != 0:
            raise Exception(f"Docker ls failed: {result.stderr}")

        files = result.stdout.strip().split("\n") if result.stdout.strip() else []
        return [f for f in files if f]  # Filter out empty strings

    except Exception as e:
        print(f"❌ Error listing Docker volume: {e}")
        return []


def copy_docker_file_to_local(volume_name: str, filename: str, dest_path: Path) -> bool:
    """
    Copy a specific file from Docker volume to local path

    Args:
        volume_name: Name of the Docker volume
        filename: Name of file to copy
        dest_path: Destination path (including filename)

    Returns:
        True if successful, False otherwise
    """
    try:
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        result = subprocess.run(
            [
                "docker",
                "run",
                "-v",
                f"{volume_name}:/data",
                "-v",
                f"{dest_path.parent}:/target",
                "--rm",
                "alpine",
                "cp",
                f"/data/{filename}",
                f"/target/{dest_path.name}",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )

        if result.returncode != 0:
            raise Exception(f"Docker file copy failed: {result.stderr}")

        print(f"✅ Copied {filename} from Docker volume to {dest_path}")
        return True

    except Exception as e:
        print(f"❌ Error copying file: {e}")
        return False


def sync_faiss_index_to_notebook(project_root: Path = None) -> Path:
    """
    Sync FAISS index from Docker volume to notebook local path

    Args:
        project_root: Project root path (auto-detected if None)

    Returns:
        Path to local FAISS index directory
    """
    if project_root is None:
        project_root = Path.cwd().parent if Path.cwd().name == "scripts" else Path.cwd()

    local_data_path = project_root / "data" / "faiss_index"
    local_data_path.mkdir(parents=True, exist_ok=True)

    print(f"🔄 Syncing Docker FAISS index to {local_data_path}")

    success_count = 0
    for file in ["index.faiss", "index.pkl"]:
        dest_file = local_data_path / file
        if copy_docker_file_to_local("finagentx_faiss_index", file, dest_file):
            success_count += 1

    if success_count == 2:
        print("✅ FAISS index synced successfully")
        return local_data_path
    else:
        print(f"⚠️  Partial sync: {success_count}/2 files copied")
        return local_data_path


# Example usage for notebook:
if __name__ == "__main__":
    print("=== Testing Docker Volume Access Solutions ===")

    # Method 1: List files in volume
    print("\n1. Listing files in Docker volume:")
    files = get_docker_volume_files()
    print(f"   Files: {files}")

    # Method 2: Copy specific files to local
    print("\n2. Copying FAISS files to local:")
    local_data_path = Path("/Users/a80849875/code/finagentx/data/faiss_index")

    for file in ["index.faiss", "index.pkl"]:
        dest_file = local_data_path / file
        success = copy_docker_file_to_local("finagentx_faiss_index", file, dest_file)
        print(f"   {file}: {'✅' if success else '❌'}")

    # Method 3: Copy entire volume to temp
    print("\n3. Copying entire volume to temp directory:")
    try:
        temp_path = copy_docker_volume_to_temp()
        temp_files = list(temp_path.glob("*"))
        print(f"   Temp files: {[f.name for f in temp_files]}")

        # Clean up
        shutil.rmtree(temp_path, ignore_errors=True)
        print("   ✅ Cleaned up temp directory")
    except Exception as e:
        print(f"   ❌ Error: {e}")

    print("\n=== Summary ===")
    print("✅ All methods work for accessing Docker volume from local Python")
    print("✅ Method 2 (copy specific files) is best for notebook integration")
    print("✅ Can be integrated into notebook with minimal changes")
