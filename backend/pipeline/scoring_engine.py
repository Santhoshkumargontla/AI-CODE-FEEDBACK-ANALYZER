from models.project import AIEvaluation, CodeAnalysis, Scores

CONFIG_EXTENSIONS = {".json", ".yaml", ".yml", ".toml", ".ini", ".env", ".cfg", ".config"}


def clamp(value: float, min_val: float = 0.0, max_val: float = 100.0) -> float:
    """Clamp a float value to [min_val, max_val]."""
    return max(min_val, min(max_val, value))


def compute_problem_match(ai_eval: AIEvaluation) -> float:
    """
    Problem Match (30%): ratio of implemented features to total features.
    features_ratio = len(implemented) / max(len(implemented) + len(missing), 1)
    """
    implemented = len(ai_eval.features_implemented)
    missing = len(ai_eval.missing_features)
    total = max(implemented + missing, 1)
    features_ratio = implemented / total
    return clamp(features_ratio * 100)


def compute_code_quality(ai_eval: AIEvaluation, analysis: CodeAnalysis) -> float:
    """
    Code Quality (20%): language diversity + line volume - weakness penalty.
    language_score = min(len(languages) * 15, 60)
    line_score     = min(total_lines / 50, 30)
    weakness_penalty = min(len(weaknesses) * 5, 30)
    """
    language_score = min(len(analysis.languages) * 15, 60)
    line_score = min(analysis.total_lines / 50, 30)
    weakness_penalty = min(len(ai_eval.weaknesses) * 5, 30)
    return clamp(language_score + line_score - weakness_penalty)


def compute_execution_structure(analysis: CodeAnalysis) -> float:
    """
    Execution/Structure (25%): directory depth + file count + config file bonus.
    dir_score    = min(len(directory_structure) * 10, 40)
    file_score   = min(total_files * 2, 40)
    config_score = 20 if any config file present else 0
    """
    dir_score = min(len(analysis.directory_structure) * 10, 40)
    file_score = min(analysis.total_files * 2, 40)
    has_config = any(
        f.extension in CONFIG_EXTENSIONS for f in analysis.top_files
    )
    config_score = 20 if has_config else 0
    return clamp(dir_score + file_score + config_score)


def compute_documentation(analysis: CodeAnalysis) -> float:
    """
    Documentation (10%): README presence + length.
    0 if no README; 30 (presence) + min(len(readme_content) / 20, 70) otherwise.
    """
    if not analysis.has_readme:
        return 0.0
    readme_length_score = min(len(analysis.readme_content) / 20, 70)
    return clamp(30 + readme_length_score)


def compute_innovation(ai_eval: AIEvaluation) -> float:
    """
    Innovation (15%): strength count - weakness penalty.
    strength_score   = min(len(strengths) * 20, 80)
    weakness_penalty = min(len(weaknesses) * 10, 40)
    """
    strength_score = min(len(ai_eval.strengths) * 20, 80)
    weakness_penalty = min(len(ai_eval.weaknesses) * 10, 40)
    return clamp(strength_score - weakness_penalty)


def compute_scores(
    ai_eval: AIEvaluation,
    analysis: CodeAnalysis,
    problem_statement: str,
) -> Scores:
    """
    Orchestrate all five category computations and compute the weighted total.
    total = pm*0.30 + cq*0.20 + es*0.25 + doc*0.10 + inn*0.15
    """
    problem_match = compute_problem_match(ai_eval)
    code_quality = compute_code_quality(ai_eval, analysis)
    execution_structure = compute_execution_structure(analysis)
    documentation = compute_documentation(analysis)
    innovation = compute_innovation(ai_eval)

    total = round(
        problem_match * 0.30
        + code_quality * 0.20
        + execution_structure * 0.25
        + documentation * 0.10
        + innovation * 0.15,
        1,
    )

    return Scores(
        problem_match=round(problem_match, 1),
        code_quality=round(code_quality, 1),
        execution_structure=round(execution_structure, 1),
        documentation=round(documentation, 1),
        innovation=round(innovation, 1),
        total=total,
    )
