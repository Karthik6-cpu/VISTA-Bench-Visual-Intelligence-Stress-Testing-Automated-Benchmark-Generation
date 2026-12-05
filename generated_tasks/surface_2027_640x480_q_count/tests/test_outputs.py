import json
from pathlib import Path

def test_visual_answer():
    expected = json.loads(Path('/tests/expected.json').read_text())
    ans_path = Path('/app/answer.txt')
    assert ans_path.is_file(), 'Missing /app/answer.txt'
    raw = ans_path.read_text().strip()
    ref = expected['reference_answer']
    if expected['answer_type'] == 'int':
        assert int(raw) == int(ref)
    elif expected['answer_type'] == 'coord':
        pred = json.loads(raw)
        dist = ((pred[0] - ref[0]) ** 2 + (pred[1] - ref[1]) ** 2) ** 0.5
        assert dist <= 25.0, f'Coordinate error {dist:.1f}px > 25px'
    else:
        assert raw.lower() == str(ref).lower()
