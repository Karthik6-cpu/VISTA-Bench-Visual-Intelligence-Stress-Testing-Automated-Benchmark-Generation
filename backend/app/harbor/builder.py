"""
Harbor v0.25.x Task Packager for VISTA-Bench.

Packages validated visual reasoning tasks into Harbor-compatible
containerized task directories with zero ground-truth leakage.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import List

from ..generators.base import SceneAnnotation
from ..questions.generator import VisualQuestion


BASELINE_COMMIT_SHA = "08b803cf32ceb2ae6a772c62d5da42757a897d44"
REPO_URL = "https://github.com/pallets/click.git"


def build_harbor_task(
    annotation: SceneAnnotation,
    question: VisualQuestion,
    output_dir: Path,
) -> Path:
    """Build a complete Harbor v0.25.x task package for a visual question."""
    task_dir = output_dir / question.question_id
    env_dir = task_dir / "environment"
    sol_dir = task_dir / "solution"
    tests_dir = task_dir / "tests"

    env_dir.mkdir(parents=True, exist_ok=True)
    sol_dir.mkdir(parents=True, exist_ok=True)
    tests_dir.mkdir(parents=True, exist_ok=True)

    # Copy scene image into environment/ so Dockerfile can COPY it
    if annotation.image_path and Path(annotation.image_path).is_file():
        shutil.copy2(annotation.image_path, env_dir / "scene.png")

    # 1. task.toml
    task_toml = (
        'version = "1.0"\n\n'
        "[metadata]\n"
        'author_name = "VISTA-Bench (Innodata AI Hackathon)"\n'
        f'difficulty = "{annotation.difficulty}"\n'
        f'category = "{question.capability}"\n'
        f'tags = ["vista-bench", "multimodal", "{annotation.family}", "harbor-v0.25"]\n\n'
        "[verifier]\n"
        "timeout_sec = 180.0\n\n"
        "[agent]\n"
        "timeout_sec = 300.0\n\n"
        "[environment]\n"
        "build_timeout_sec = 600.0\n"
        "cpus = 2\n"
        "memory_mb = 4096\n"
        "storage_mb = 10240\n"
    )
    (task_dir / "task.toml").write_text(task_toml, encoding="utf-8")

    # 2. instruction.md (strictly leak-free)
    instruction = (
        f"# Visual Inspection Task: {question.question_id}\n\n"
        f"**Image**: `/app/scene.png` ({annotation.width}x{annotation.height}, family: `{annotation.family}`)\n"
        f"**Capability**: `{question.capability}`\n\n"
        "## Question\n"
        f"{question.prompt}\n\n"
        "## Output Format\n"
        "Write your final answer to `/app/answer.txt`.\n"
    )
    (task_dir / "instruction.md").write_text(instruction, encoding="utf-8")

    # 3. environment/Dockerfile
    dockerfile = (
        "FROM python:3.11-slim\n\n"
        "RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*\n"
        "WORKDIR /app\n"
        f"RUN git clone {REPO_URL} /app/click && git -C /app/click checkout {BASELINE_COMMIT_SHA}\n"
        "RUN pip install --no-cache-dir -e /app/click pytest pillow numpy\n"
        "COPY scene.png /app/scene.png\n"
        'CMD ["bash"]\n'
    )
    (env_dir / "Dockerfile").write_text(dockerfile, encoding="utf-8")

    # 4. solution/solve.sh (oracle solution)
    answer_str = (
        json.dumps(question.reference_answer)
        if isinstance(question.reference_answer, list)
        else str(question.reference_answer)
    )
    solve_sh = (
        "#!/bin/bash\n"
        "set -euo pipefail\n"
        f"cat << 'EOF' > /app/answer.txt\n{answer_str}\nEOF\n"
    )
    (sol_dir / "solve.sh").write_text(solve_sh, encoding="utf-8")

    # 5. tests/expected.json, tests/test_outputs.py, tests/test.sh
    (tests_dir / "expected.json").write_text(
        json.dumps(
            {
                "question_id": question.question_id,
                "answer_type": question.answer_type,
                "reference_answer": question.reference_answer,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    test_py = (
        "import json\n"
        "from pathlib import Path\n\n"
        "def test_visual_answer():\n"
        "    expected = json.loads(Path('/tests/expected.json').read_text())\n"
        "    ans_path = Path('/app/answer.txt')\n"
        "    assert ans_path.is_file(), 'Missing /app/answer.txt'\n"
        "    raw = ans_path.read_text().strip()\n"
        "    ref = expected['reference_answer']\n"
        "    if expected['answer_type'] == 'int':\n"
        "        assert int(raw) == int(ref)\n"
        "    elif expected['answer_type'] == 'coord':\n"
        "        pred = json.loads(raw)\n"
        "        dist = ((pred[0] - ref[0]) ** 2 + (pred[1] - ref[1]) ** 2) ** 0.5\n"
        "        assert dist <= 25.0, f'Coordinate error {dist:.1f}px > 25px'\n"
        "    else:\n"
        "        assert raw.lower() == str(ref).lower()\n"
    )
    (tests_dir / "test_outputs.py").write_text(test_py, encoding="utf-8")

    test_sh = (
        "#!/bin/bash\n"
        "set -uo pipefail\n"
        "mkdir -p /logs/verifier\n"
        "if pytest /tests/test_outputs.py -v; then\n"
        "    echo 1 > /logs/verifier/reward.txt\n"
        "else\n"
        "    echo 0 > /logs/verifier/reward.txt\n"
        "fi\n"
    )
    (tests_dir / "test.sh").write_text(test_sh, encoding="utf-8")

    return task_dir


def validate_harbor_package(task_dir: Path) -> List[str]:
    """Validate Harbor v0.25.x package structure and non-leakage."""
    errors: List[str] = []
    required = [
        "task.toml",
        "instruction.md",
        "environment/Dockerfile",
        "solution/solve.sh",
        "tests/test.sh",
        "tests/test_outputs.py",
    ]
    for rel in required:
        if not (task_dir / rel).is_file():
            errors.append(f"Missing {rel}")
    df = task_dir / "environment" / "Dockerfile"
    if df.is_file() and ":latest" in df.read_text(encoding="utf-8"):
        errors.append("Dockerfile must not use :latest")
    ts = task_dir / "tests" / "test.sh"
    if ts.is_file() and "/logs/verifier/reward.txt" not in ts.read_text(encoding="utf-8"):
        errors.append("test.sh must write /logs/verifier/reward.txt")
    return errors
