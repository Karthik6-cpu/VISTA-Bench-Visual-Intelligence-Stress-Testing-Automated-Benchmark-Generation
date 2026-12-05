# Model Comparison & Failure Analysis — VISTA-Bench

## 1. Model Comparison
| Model | Provider | Status | Exact Match Accuracy |
| :--- | :--- | :--- | :--- |
| `mock-vision-v1` | `mock` | Verified (Offline) | 76.5% (17 demo Qs) |
| `gpt-4o` | `openai` | Blocked (No `OPENAI_API_KEY`) | N/A |
| `gemini-2.5-flash` | `gemini` | Blocked (No `GEMINI_API_KEY`) | N/A |

## 2. Failure Taxonomy (Implemented in `evaluator.py`)
- `miscounting`
- `localization_error` (> 25px Euclidean distance)
- `spatial_relationship_error`
- `fine_grained_classification_error`
- `invalid_format`
