# Real VLM Evaluation Report — VISTA-Bench

## 1. Provider Configuration Status
- `OPENAI_API_KEY`: **Not configured**
- `GEMINI_API_KEY`: **Not configured**
- **Genuine Multimodal Evaluation Executed**: **No** (blocked by missing API credentials).

## 2. Setup Instructions for Live Evaluation
1. Copy `.env.example` to `.env` and add your key:
   ```env
   OPENAI_API_KEY=sk-...
   GEMINI_API_KEY=AIza...
   ```
2. Run offline pipeline verification with `MockVisionAdapter`:
   ```powershell
   py vista_cli.py demo --count 2 --seed 2026
   ```
