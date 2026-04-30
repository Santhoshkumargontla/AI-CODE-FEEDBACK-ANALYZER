import os
import logging
from typing import List, Tuple

from models.project import FileEntry

logger = logging.getLogger(__name__)

# Extensions considered as source code / text files for line counting
TEXT_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs",
    ".cpp", ".cc", ".cxx", ".c", ".h", ".cs", ".rb", ".php",
    ".swift", ".kt", ".scala", ".r", ".html", ".htm", ".css",
    ".scss", ".sass", ".sql", ".sh", ".bash", ".yaml", ".yml",
    ".json", ".xml", ".md", ".toml", ".ini", ".txt", ".env",
    ".cfg", ".conf",
}


def count_files_lines(files: List[FileEntry], base_dir: str) -> Tuple[int, int]:
    """
    Count total files and total non-blank lines across all text files.
    Returns (total_files, total_lines).
    """
    total_files = len(files)
    total_lines = 0

    for entry in files:
        if entry.extension not in TEXT_EXTENSIONS:
            continue
        full_path = os.path.join(base_dir, entry.path)
        try:
            with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.strip():
                        total_lines += 1
        except (OSError, IOError) as e:
            logger.warning("Could not read file %s: %s", entry.path, e)

    return total_files, total_lines


def detect_readme(files: List[FileEntry], base_dir: str) -> Tuple[bool, str]:
    """
    Detect README file presence (case-insensitive, any extension).
    Returns (has_readme, readme_content_truncated_to_2000_chars).
    """
    for entry in files:
        filename = os.path.basename(entry.path)
        if filename.upper().startswith("README"):
            full_path = os.path.join(base_dir, entry.path)
            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read(2000)
                return True, content
            except (OSError, IOError) as e:
                logger.warning("Could not read README %s: %s", entry.path, e)
                return True, ""
    return False, ""


def map_directory_structure(base_dir: str, max_depth: int = 2) -> List[str]:
    """
    Traverse up to max_depth levels deep and return unique folder names.
    """
    folders: List[str] = []
    base_depth = base_dir.rstrip(os.sep).count(os.sep)

    for root, dirs, _files in os.walk(base_dir):
        current_depth = root.count(os.sep) - base_depth
        if current_depth >= max_depth:
            dirs.clear()
            continue
        for d in dirs:
            rel = os.path.relpath(os.path.join(root, d), base_dir)
            folders.append(rel.replace("\\", "/"))

    return sorted(set(folders))


def select_sample_files(
    files: List[FileEntry],
    base_dir: str,
    max_files: int = 10,
    max_lines: int = 300,
) -> List[dict]:
    """
    Select up to max_files source files, truncate each to max_lines lines.
    Returns list of dicts with 'path' and 'content'.
    """
    from pipeline.zip_processor import EXTENSION_LANGUAGE_MAP

    # Prefer files with known language extensions
    source_files = [f for f in files if f.extension in EXTENSION_LANGUAGE_MAP]
    # Fall back to all files if no source files found
    if not source_files:
        source_files = files

    samples: List[dict] = []
    for entry in source_files[:max_files]:
        full_path = os.path.join(base_dir, entry.path)
        try:
            with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            content = "".join(lines[:max_lines])
            samples.append({"path": entry.path, "content": content})
        except (OSError, IOError) as e:
            logger.warning("Could not read sample file %s: %s", entry.path, e)

    return samples
