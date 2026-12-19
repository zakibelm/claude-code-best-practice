# MOS v4.1-RC1 — Architecture

## Pipeline Overview

```mermaid
flowchart TD
    Notion["Notion DB\n(Content briefs)"]
    Sync["Notion Sync\n(every 5 min)"]
    Script["Script Agent\n(OpenRouter LLM)"]
    RAG["RAG Context\n(video_memory_notion)"]
    ComfyUI["ComfyUI\n(SDXL reference image)"]
    BlotatoDesign["Blotato Design\n(carousel & designs)"]
    ExplainerVideo["explainer-video\n(Three.js / WebGL)"]
    Blotato["Blotato\n(schedule & publish)"]
    KPI["KPI Ingest\n(engagement metrics)"]
    Loop["Learning Loop\n(upsert_video_memory)"]

    Notion -->|"new/updated record"| Sync
    Sync -->|"script_approved"| Script
    RAG -->|"context injection"| Script
    Script -->|"format=carousel\nprompt_comfyui"| ComfyUI
    Script -->|"format=explainer_video\nscript+style"| ExplainerVideo
    ComfyUI -->|"reference_image_url"| BlotatoDesign
    BlotatoDesign -->|"design_url"| Blotato
    ExplainerVideo -->|"mp4_url"| Blotato
    Blotato -->|"published"| KPI
    KPI -->|"engagement_rate"| Loop
    Loop -->|"updated weights"| RAG
```

## Three Operational Modes

### Novice
- Use ComfyUI + Blotato Design for full AI generation (image → carousel/design)
- n8n workflows handle all automation end-to-end
- No code required — configure via `.env` and Notion

### Standard
- Bring your own reference images (skip ComfyUI)
- Plug in any Blotato Design template via `BLOTATO_TEMPLATE_ID`
- Customize the script agent prompt in `prompts/video-script-agent.md`

### Expert
- Fork the migrations and add custom tables/RPCs
- Wire additional n8n workflows using the established patterns
- Contribute new Blotato Design adapters in `MOS-v4.1-Blotato-Design.json`

## Tech Stack

| Layer | Technology |
|---|---|
| Database | PostgreSQL 17 via Supabase |
| Orchestration | n8n (self-hosted or cloud) |
| Image generation | ComfyUI + SDXL base |
| Design generation | Blotato Design (carousels, slideshows) |
| Explainer video | explainer-video (Three.js / WebGL / Canvas) |
| Script generation | OpenRouter (Claude, GPT-4, etc.) |
| Publishing | Blotato |
| Content source | Notion |
| Storage | Supabase Storage (`mos-images` bucket) |

## Key Design Decisions

- **Supabase as pipeline bus**: every state transition is recorded via Postgres RPCs, making the pipeline auditable and restartable
- **Dual completion path** for Blotato Design: polling (fast path) + sweeper every 30 min (safety net), both idempotent
- **Processing locks** with TTL prevent concurrent duplicate jobs per client
- **Dead letter + exponential backoff**: failed jobs retry 3× before escalating to `dead_letter` status
- **Learning Loop closes the feedback cycle**: KPI data updates `video_memory_notion` weights, improving future script generation
