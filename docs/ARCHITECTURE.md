# VISTA-Bench System Architecture

```text
[Procedural Generators: surface, pcb, assembly, inventory]
        │
        ▼ (SceneAnnotation + PNG)
[Question Factory] ──► [Independent Ground-Truth & Evidence Validator]
        │                               │
        ▼                               ▼
[Harbor v0.25.x Packager]      [Model Evaluation Engine]
 (generated_tasks/)             (MockVisionAdapter / OpenAIVisionAdapter)
        │                               │
        └──────────────┬────────────────┘
                       ▼
        [FastAPI Backend + SPA Dashboard]
```
