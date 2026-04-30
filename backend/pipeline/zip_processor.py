import os
import zipfile
import logging
from typing import List
from collections import defaultdict

from models.project import FileEntry, LanguageStat

logger = logging.getLogger(__name__)

EXTENSION_LANGUAGE_MAP: dict[str, str] = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".go": "Go",
    ".rs": "Rust",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".c": "C",
    ".h": "C",
    ".cs": "C#",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".scala": "Scala",
    ".r": "R",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "CSS",
    ".sass": "CSS",
    ".sql": "SQL",
    ".sh": "Shell",
    ".bash": "Shell",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".json": "JSON",
    ".xml": "XML",
    ".md": "Markdown",
    ".toml": "TOML",
    ".ini": "INI",
}


def extract_zip(file_path: str, dest_dir: str) -> None:
    """
    Extract a ZIP archive to dest_dir.
    Raises ValueError for corrupt or password-protected ZIPs.
    """
    os.makedirs(dest_dir, exist_ok=True)
    try:
        with zipfile.ZipFile(file_path, "r") as zf:
            # Check for encrypted files
            for info in zf.infolist():
                if info.flag_bits & 0x1:
                    raise ValueError(
                        "ZIP archive is password-protected. Please provide an unencrypted archive."
                    )
            zf.extractall(dest_dir)
    except zipfile.BadZipFile as e:
        raise ValueError(f"ZIP archive is corrupt or invalid: {e}") from e


def catalogue_files(base_dir: str) -> List[FileEntry]:
    """
    Traverse all files in base_dir recursively.
    Returns a list of FileEntry with relative path, extension, and size.
    """
    entries: List[FileEntry] = []
    for root, _dirs, files in os.walk(base_dir):
        for filename in files:
            full_path = os.path.join(root, filename)
            rel_path = os.path.relpath(full_path, base_dir)
            _, ext = os.path.splitext(filename)
            try:
                size_bytes = os.path.getsize(full_path)
            except OSError:
                size_bytes = 0
            entries.append(FileEntry(
                path=rel_path.replace("\\", "/"),
                extension=ext.lower(),
                size_bytes=size_bytes,
            ))
    return entries


def detect_languages(files: List[FileEntry]) -> List[LanguageStat]:
    """
    Map file extensions to language names using EXTENSION_LANGUAGE_MAP.
    Returns a list of LanguageStat sorted by file_count descending.
    """
    counts: dict[str, int] = defaultdict(int)
    for entry in files:
        lang = EXTENSION_LANGUAGE_MAP.get(entry.extension)
        if lang:
            counts[lang] += 1

    return [
        LanguageStat(language=lang, file_count=count)
        for lang, count in sorted(counts.items(), key=lambda x: -x[1])
    ]
