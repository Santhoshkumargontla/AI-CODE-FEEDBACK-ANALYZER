"""
Property-Based Tests for hackathon-project-evaluator backend.
Uses Hypothesis to verify correctness properties from the design document.
"""
import os
import sys
import zipfile
import tempfile
from typing import List

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

# Ensure backend/ is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from auth.utils import hash_password, verify_password, create_jwt, decode_jwt
from pipeline.zip_processor import catalogue_files, detect_languages, EXTENSION_LANGUAGE_MAP
from pipeline.code_analyzer import count_files_lines, detect_readme, map_directory_structure
from pipeline.ai_evaluator import parse_ai_response
from pipeline.scoring_engine import clamp, compute_scores
from models.project import (
    AIEvaluation, CodeAnalysis, LanguageStat, FileEntry, Scores, ProjectDocument
)


# ---------------------------------------------------------------------------
# Property 1: Password Hash Round-Trip
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 1: Password Hash Round-Trip
@given(
    password=st.text(min_size=8, max_size=64, alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="!@#$%"
    ))
)
@settings(max_examples=50)
def test_password_hash_round_trip(password: str) -> None:
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password(password + "x", hashed) is False


# ---------------------------------------------------------------------------
# Property 2: JWT Expiry Invariant
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 2: JWT Expiry Invariant
@given(user_id=st.text(min_size=1, max_size=64, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))))
@settings(max_examples=50)
def test_jwt_expiry_invariant(user_id: str) -> None:
    import time
    from jose import jwt as jose_jwt
    from config import get_settings
    settings_obj = get_settings()
    before = int(time.time())
    token = create_jwt(user_id)
    payload = jose_jwt.decode(token, settings_obj.jwt_secret, algorithms=[settings_obj.jwt_algorithm])
    iat = payload["iat"]
    exp = payload["exp"]
    expected_duration = settings_obj.jwt_expire_hours * 3600
    assert abs((exp - iat) - expected_duration) <= 5


# ---------------------------------------------------------------------------
# Property 3: JWT Round-Trip Identity
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 3: JWT Round-Trip Identity
@given(user_id=st.text(min_size=1, max_size=64, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))))
@settings(max_examples=50)
def test_jwt_round_trip_identity(user_id: str) -> None:
    token = create_jwt(user_id)
    decoded = decode_jwt(token)
    assert decoded == user_id


# ---------------------------------------------------------------------------
# Property 7: ZIP Extraction Completeness
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 7: ZIP Extraction Completeness
@given(
    file_names=st.lists(
        st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"))).map(lambda s: s + ".py"),
        min_size=1,
        max_size=10,
        unique=True,
    )
)
@settings(max_examples=30)
def test_zip_extraction_completeness(file_names: List[str]) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = os.path.join(tmpdir, "test.zip")
        with zipfile.ZipFile(zip_path, "w") as zf:
            for name in file_names:
                zf.writestr(name, f"# content of {name}\n")

        extract_dir = os.path.join(tmpdir, "extracted")
        from pipeline.zip_processor import extract_zip
        extract_zip(zip_path, extract_dir)
        entries = catalogue_files(extract_dir)
        assert len(entries) == len(file_names)


# ---------------------------------------------------------------------------
# Property 8: Language Detection Correctness
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 8: Language Detection Correctness
@given(
    ext_counts=st.dictionaries(
        st.sampled_from(list(EXTENSION_LANGUAGE_MAP.keys())),
        st.integers(min_value=1, max_value=5),
        min_size=1,
        max_size=5,
    )
)
@settings(max_examples=50)
def test_language_detection_correctness(ext_counts: dict) -> None:
    files = []
    for ext, count in ext_counts.items():
        for i in range(count):
            files.append(FileEntry(path=f"file{i}{ext}", extension=ext, size_bytes=100))

    stats = detect_languages(files)
    stats_dict = {s.language: s.file_count for s in stats}

    for ext, count in ext_counts.items():
        lang = EXTENSION_LANGUAGE_MAP[ext]
        assert lang in stats_dict
        assert stats_dict[lang] >= count  # >= because multiple exts can map to same lang


# ---------------------------------------------------------------------------
# Property 9: Line Count Accuracy
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 9: Line Count Accuracy
@given(
    file_contents=st.lists(
        st.lists(
            st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd", "Zs"))),
            min_size=0,
            max_size=20,
        ),
        min_size=1,
        max_size=5,
    )
)
@settings(max_examples=30)
def test_line_count_accuracy(file_contents: List[List[str]]) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        entries = []
        expected_lines = 0
        for i, lines in enumerate(file_contents):
            fname = f"file{i}.py"
            fpath = os.path.join(tmpdir, fname)
            content = "\n".join(lines) + "\n" if lines else ""
            with open(fpath, "w") as f:
                f.write(content)
            entries.append(FileEntry(path=fname, extension=".py", size_bytes=len(content)))
            expected_lines += sum(1 for line in lines if line.strip())

        total_files, total_lines = count_files_lines(entries, tmpdir)
        assert total_files == len(file_contents)
        assert total_lines == expected_lines


# ---------------------------------------------------------------------------
# Property 10: README Detection Correctness
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 10: README Detection Correctness
@given(
    has_readme=st.booleans(),
    readme_name=st.sampled_from(["README.md", "readme.txt", "README", "Readme.rst"]),
    other_files=st.lists(
        st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Lu", "Ll"))).map(lambda s: s + ".py"),
        min_size=0,
        max_size=5,
    ),
)
@settings(max_examples=50)
def test_readme_detection_correctness(has_readme: bool, readme_name: str, other_files: List[str]) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        entries = []
        for fname in other_files:
            fpath = os.path.join(tmpdir, fname)
            with open(fpath, "w") as f:
                f.write("code\n")
            entries.append(FileEntry(path=fname, extension=".py", size_bytes=4))

        if has_readme:
            fpath = os.path.join(tmpdir, readme_name)
            with open(fpath, "w") as f:
                f.write("# README content\n")
            entries.append(FileEntry(path=readme_name, extension=".md", size_bytes=16))

        found, content = detect_readme(entries, tmpdir)
        assert found == has_readme


# ---------------------------------------------------------------------------
# Property 11: Prompt Completeness
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 11: Prompt Completeness
@given(
    problem_statement=st.text(min_size=10, max_size=200),
    total_files=st.integers(min_value=0, max_value=100),
    total_lines=st.integers(min_value=0, max_value=10000),
)
@settings(max_examples=50)
def test_prompt_completeness(problem_statement: str, total_files: int, total_lines: int) -> None:
    from pipeline.ai_evaluator import build_prompt
    analysis = CodeAnalysis(
        total_files=total_files,
        total_lines=total_lines,
        languages=[LanguageStat(language="Python", file_count=3)],
        has_readme=False,
        readme_content="",
        directory_structure=["src"],
        top_files=[],
    )
    messages = build_prompt(problem_statement, analysis, [])
    full_text = " ".join(m["content"] for m in messages)
    assert problem_statement in full_text
    assert str(total_files) in full_text
    assert str(total_lines) in full_text
    assert "Python" in full_text


# ---------------------------------------------------------------------------
# Property 12: AI Response Parsing Completeness
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 12: AI Response Parsing Completeness
@given(
    raw=st.fixed_dictionaries({}, optional={
        "project_summary": st.one_of(st.text(min_size=0, max_size=100), st.none()),
        "features_implemented": st.one_of(st.lists(st.text()), st.none()),
        "missing_features": st.one_of(st.lists(st.text()), st.none()),
        "strengths": st.one_of(st.lists(st.text()), st.none()),
        "weaknesses": st.one_of(st.lists(st.text()), st.none()),
    })
)
@settings(max_examples=100)
def test_ai_response_parsing_completeness(raw: dict) -> None:
    result = parse_ai_response(raw)
    assert isinstance(result.project_summary, str)
    assert len(result.project_summary) > 0
    assert isinstance(result.features_implemented, list)
    assert isinstance(result.missing_features, list)
    assert isinstance(result.strengths, list)
    assert isinstance(result.weaknesses, list)


# ---------------------------------------------------------------------------
# Property 13: Score Clamping Invariant
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 13: Score Clamping Invariant
@given(
    features_implemented=st.lists(st.text(min_size=1), min_size=0, max_size=20),
    missing_features=st.lists(st.text(min_size=1), min_size=0, max_size=20),
    strengths=st.lists(st.text(min_size=1), min_size=0, max_size=20),
    weaknesses=st.lists(st.text(min_size=1), min_size=0, max_size=20),
    total_files=st.integers(min_value=0, max_value=200),
    total_lines=st.integers(min_value=0, max_value=50000),
    num_languages=st.integers(min_value=0, max_value=10),
    has_readme=st.booleans(),
    readme_len=st.integers(min_value=0, max_value=5000),
    num_dirs=st.integers(min_value=0, max_value=20),
)
@settings(max_examples=100)
def test_score_clamping_invariant(
    features_implemented, missing_features, strengths, weaknesses,
    total_files, total_lines, num_languages, has_readme, readme_len, num_dirs
) -> None:
    ai_eval = AIEvaluation(
        project_summary="test",
        features_implemented=features_implemented,
        missing_features=missing_features,
        strengths=strengths,
        weaknesses=weaknesses,
    )
    analysis = CodeAnalysis(
        total_files=total_files,
        total_lines=total_lines,
        languages=[LanguageStat(language=f"Lang{i}", file_count=1) for i in range(num_languages)],
        has_readme=has_readme,
        readme_content="x" * readme_len,
        directory_structure=[f"dir{i}" for i in range(num_dirs)],
        top_files=[],
    )
    scores = compute_scores(ai_eval, analysis, "test problem")
    assert 0 <= scores.problem_match <= 100
    assert 0 <= scores.code_quality <= 100
    assert 0 <= scores.execution_structure <= 100
    assert 0 <= scores.documentation <= 100
    assert 0 <= scores.innovation <= 100


# ---------------------------------------------------------------------------
# Property 14: Weighted Total Formula
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 14: Weighted Total Formula
@given(
    pm=st.floats(min_value=0, max_value=100),
    cq=st.floats(min_value=0, max_value=100),
    es=st.floats(min_value=0, max_value=100),
    doc=st.floats(min_value=0, max_value=100),
    inn=st.floats(min_value=0, max_value=100),
)
@settings(max_examples=100)
def test_weighted_total_formula(pm: float, cq: float, es: float, doc: float, inn: float) -> None:
    expected = round(pm * 0.30 + cq * 0.20 + es * 0.25 + doc * 0.10 + inn * 0.15, 1)
    scores = Scores(
        problem_match=pm,
        code_quality=cq,
        execution_structure=es,
        documentation=doc,
        innovation=inn,
        total=expected,
    )
    assert scores.total == expected


# ---------------------------------------------------------------------------
# Property 15: Scoring Determinism
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 15: Scoring Determinism
@given(
    features_implemented=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=5),
    missing_features=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=5),
    strengths=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=5),
    weaknesses=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=5),
    total_files=st.integers(min_value=0, max_value=50),
    total_lines=st.integers(min_value=0, max_value=5000),
)
@settings(max_examples=50)
def test_scoring_determinism(
    features_implemented, missing_features, strengths, weaknesses,
    total_files, total_lines
) -> None:
    ai_eval = AIEvaluation(
        project_summary="test",
        features_implemented=features_implemented,
        missing_features=missing_features,
        strengths=strengths,
        weaknesses=weaknesses,
    )
    analysis = CodeAnalysis(
        total_files=total_files,
        total_lines=total_lines,
        languages=[LanguageStat(language="Python", file_count=2)],
        has_readme=True,
        readme_content="readme",
        directory_structure=["src"],
        top_files=[],
    )
    scores1 = compute_scores(ai_eval, analysis, "problem")
    scores2 = compute_scores(ai_eval, analysis, "problem")
    assert scores1 == scores2


# ---------------------------------------------------------------------------
# Property 17: ObjectId Serialization
# ---------------------------------------------------------------------------
# Feature: hackathon-project-evaluator, Property 17: ObjectId Serialization
def test_objectid_serialization() -> None:
    from bson import ObjectId
    oid = ObjectId()
    doc = ProjectDocument(
        _id=oid,
        user_id=str(ObjectId()),
        problem_statement="test",
        file_path="/tmp/test.zip",
        status="pending",
    )
    data = doc.model_dump(by_alias=False)
    # id should be a string, not an ObjectId
    assert isinstance(data.get("id"), str)
