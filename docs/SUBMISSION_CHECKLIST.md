# Submission Checklist — VISTA-Bench

- [x] Upstream `pallets/click` cloned & preserved (`08b803cf32ceb2ae6a772c62d5da42757a897d44`)
- [x] 4 synthetic image families implemented (`surface`, `pcb`, `assembly`, `inventory`)
- [x] 5 visual question families implemented
- [x] Independent ground-truth & mutation validator implemented
- [x] 31/31 automated tests passing (`py -m pytest backend/tests/ -v`)
- [x] 17 Harbor v0.25.x task packages generated & structurally validated
- [ ] Harbor container execution (Blocked: Docker / Harbor CLI not installed on host)
- [ ] Live VLM evaluation (Blocked: OpenAI `429 Too Many Requests`, Gemini key not set)
