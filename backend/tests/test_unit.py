"""
Unit and Integration Tests for hackathon-project-evaluator backend.
"""
import os
import sys
import zipfile
import tempfile
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from auth.utils import hash_password, verify_password, create_jwt, decode_jwt
from pipeline.zip_processor import extract_zip, catalogue_files, detect_languages
from pipeline.code_analyzer import count_files_lines, detect_readme
from pipeline.ai_evaluator import parse_ai_response
from pipeline.scoring_engine import compute_scores, clamp
from models.project import AIEvaluation, CodeAnalysis, LanguageStat, FileEntry


# ---------------------------------------------------------------------------
# Auth utils unit tests
# ---------------------------------------------------------------------------

def test_hash_password_not_plaintext():
    hashed = hash_password("mypassword")
    assert hashed != "mypassword"


def test_verify_password_correct():
    hashed = hash_password("correct_password")
    assert verify_password("correct_password", hashed) is True


def test_verify_password_wrong():
    hashed = hash_password("correct_password")
    assert verify_password("wrong_password", hashed) is False


def test_create_and_decode_jwt():
    token = create_jwt("user123")
    assert decode_jwt(token) == "user123"


def test_decode_invalid_jwt():
    assert decode_jwt("not.a.valid.token") is None


def test_decode_tampered_jwt():
    token = create_jwt("user123")
    tampered = token[:-5] + "XXXXX"
    assert decode_jwt(tampered) is None


# ---------------------------------------------------------------------------
# ZIP Processor unit tests
# ---------------------------------------------------------------------------

def test_extract_zip_success():
    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = os.path.join(tmpdir, "test.zip")
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("main.py", "print('hello')")
            zf.writestr("README.md", "# Test")

        extract_dir = os.path.join(tmpdir, "extracted")
        extract_zip(zip_path, extract_dir)
        assert os.path.exists(os.path.join(extract_dir, "main.py"))
        assert os.path.exists(os.path.join(extract_dir, "README.md"))


def test_extract_zip_corrupt_raises():
    with tempfile.TemporaryDirectory() as tmpdir:
        bad_zip = os.path.join(tmpdir, "bad.zip")
        with open(bad_zip, "wb") as f:
            f.write(b"this is not a zip file")
        with pytest.raises(ValueError, match="corrupt"):
            extract_zip(bad_zip, os.path.join(tmpdir, "out"))


def test_catalogue_files():
    with tempfile.TemporaryDirectory() as tmpdir:
        with open(os.path.join(tmpdir, "main.py"), "w") as f:
            f.write("code")
        with open(os.path.join(tmpdir, "style.css"), "w") as f:
            f.write("body {}")
        entries = catalogue_files(tmpdir)
        assert len(entries) == 2
        exts = {e.extension for e in entries}
        assert ".py" in exts
        assert ".css" in exts


def test_detect_languages_empty():
    entries = [FileEntry(path="file.xyz", extension=".xyz", size_bytes=10)]
    stats = detect_languages(entries)
    assert stats == []


def test_detect_languages_known():
    entries = [
        FileEntry(path="a.py", extension=".py", size_bytes=10),
        FileEntry(path="b.py", extension=".py", size_bytes=10),
        FileEntry(path="c.js", extension=".js", size_bytes=10),
    ]
    stats = detect_languages(entries)
    langs = {s.language: s.file_count for s in stats}
    assert langs["Python"] == 2
    assert langs["JavaScript"] == 1


# ---------------------------------------------------------------------------
# Code Analyzer unit tests
# ---------------------------------------------------------------------------

def test_count_files_lines_blank_lines():
    with tempfile.TemporaryDirectory() as tmpdir:
        fpath = os.path.join(tmpdir, "code.py")
        with open(fpath, "w") as f:
            f.write("line1\n\n\nline2\n")
        entries = [FileEntry(path="code.py", extension=".py", size_bytes=10)]
        total_files, total_lines = count_files_lines(entries, tmpdir)
        assert total_files == 1
        assert total_lines == 2  # blank lines excluded


def test_detect_readme_found():
    with tempfile.TemporaryDirectory() as tmpdir:
        fpath = os.path.join(tmpdir, "README.md")
        with open(fpath, "w") as f:
            f.write("# My Project\nThis is a test.")
        entries = [FileEntry(path="README.md", extension=".md", size_bytes=30)]
        found, content = detect_readme(entries, tmpdir)
        assert found is True
        assert "My Project" in content


def test_detect_readme_not_found():
    with tempfile.TemporaryDirectory() as tmpdir:
        fpath = os.path.join(tmpdir, "main.py")
        with open(fpath, "w") as f:
            f.write("code")
        entries = [FileEntry(path="main.py", extension=".py", size_bytes=4)]
        found, content = detect_readme(entries, tmpdir)
        assert found is False
        assert content == ""


def test_detect_readme_case_insensitive():
    with tempfile.TemporaryDirectory() as tmpdir:
        fpath = os.path.join(tmpdir, "readme.txt")
        with open(fpath, "w") as f:
            f.write("lowercase readme")
        entries = [FileEntry(path="readme.txt", extension=".txt", size_bytes=16)]
        found, _ = detect_readme(entries, tmpdir)
        assert found is True


# ---------------------------------------------------------------------------
# AI Evaluator unit tests
# ---------------------------------------------------------------------------

def test_parse_ai_response_complete():
    raw = {
        "project_summary": "A great project",
        "features_implemented": ["auth", "dashboard"],
        "missing_features": ["export"],
        "strengths": ["clean code"],
        "weaknesses": ["no tests"],
    }
    result = parse_ai_response(raw)
    assert result.project_summary == "A great project"
    assert result.features_implemented == ["auth", "dashboard"]
    assert result.missing_features == ["export"]
    assert result.strengths == ["clean code"]
    assert result.weaknesses == ["no tests"]


def test_parse_ai_response_missing_fields():
    result = parse_ai_response({})
    assert result.project_summary == "No summary provided"
    assert result.features_implemented == []
    assert result.missing_features == []
    assert result.strengths == []
    assert result.weaknesses == []


def test_parse_ai_response_null_fields():
    raw = {
        "project_summary": None,
        "features_implemented": None,
        "missing_features": None,
        "strengths": None,
        "weaknesses": None,
    }
    result = parse_ai_response(raw)
    assert result.project_summary == "No summary provided"
    assert result.features_implemented == []


# ---------------------------------------------------------------------------
# Scoring Engine unit tests
# ---------------------------------------------------------------------------

def test_clamp_within_range():
    assert clamp(50.0) == 50.0


def test_clamp_below_min():
    assert clamp(-10.0) == 0.0


def test_clamp_above_max():
    assert clamp(150.0) == 100.0


def test_compute_scores_all_zeros():
    ai_eval = AIEvaluation(
        project_summary="test",
        features_implemented=[],
        missing_features=[],
        strengths=[],
        weaknesses=[],
    )
    analysis = CodeAnalysis(
        total_files=0,
        total_lines=0,
        languages=[],
        has_readme=False,
        readme_content="",
        directory_structure=[],
        top_files=[],
    )
    scores = compute_scores(ai_eval, analysis, "problem")
    assert scores.total == 0.0
    assert 0 <= scores.problem_match <= 100


def test_compute_scores_perfect():
    ai_eval = AIEvaluation(
        project_summary="excellent",
        features_implemented=["f1", "f2", "f3", "f4", "f5"],
        missing_features=[],
        strengths=["s1", "s2", "s3", "s4"],
        weaknesses=[],
    )
    analysis = CodeAnalysis(
        total_files=50,
        total_lines=5000,
        languages=[LanguageStat(language=f"L{i}", file_count=5) for i in range(5)],
        has_readme=True,
        readme_content="x" * 2000,
        directory_structure=[f"d{i}" for i in range(5)],
        top_files=[FileEntry(path="config.json", extension=".json", size_bytes=100)],
    )
    scores = compute_scores(ai_eval, analysis, "problem")
    assert scores.problem_match == 100.0
    assert scores.total > 70.0
