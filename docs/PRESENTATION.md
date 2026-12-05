# VISTA-Bench — 12-Slide Presentation Outline

1. **Title**: VISTA-Bench — *Beyond Seeing: Measuring What Vision Models Truly Understand.*
2. **Real-World Problem**: Industrial QA requires detecting hairline cracks, missing PCB components, and misplaced assemblies.
3. **Research Gap**: Static VQA datasets lack independent ground-truth verification and reproducible sandboxes.
4. **VISTA-Bench Solution**: End-to-end Visual Task Factory built on `pallets/click` (`08b803c`).
5. **Four Synthetic Image Families**: Surface Inspection, PCB Inspection, Mechanical Assembly, Inventory Arrangement.
6. **Question Taxonomy**: Counting, Fine-Grained Classification, Comparative Reasoning, Visual Localization, Absence Detection.
7. **Independent Ground-Truth Engine**: Pre-render `SceneAnnotation` + mutation-tested evidence validator.
8. **Harbor v0.25.x Packaging**: 17 standardized, leak-free containerized task packages.
9. **Controlled Experimental Harness**: Contrast, Occlusion, Resolution, and Density studies (`experiments.csv`).
10. **Verification & Results**: 31/31 pytest passing; `MockVisionAdapter` pipeline baseline (`76.5%` demo).
11. **Live Demo**: FastAPI + SPA Dashboard (`http://127.0.0.1:8000`).
12. **Limitations & Future Work**: Live VLM quota/keys (`429` on OpenAI) & Docker/Harbor host execution.
