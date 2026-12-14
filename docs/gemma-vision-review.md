# Gemma Vision Review Lane

Sentinari uses the installed Gemma 4 26B A4B Q4_0 package through a separate,
on-demand llama.cpp server. The package contains both:

- `gemma-4-26B_q4_0-it.gguf`
- `gemma-4-26B-it-mmproj.gguf`

The matching projector is required for image input. The server runs on port
8103 by default and is started only for image review, so normal R&D reports do
not wait for or consume the vision worker.

## Engineering use

Vision reviews may produce observations about photographs, PCB diagrams, CAD
renders, drawings, and prototype assemblies. The response is stored as
observation-only evidence. It must not be treated as an exact measurement,
calibration result, IP rating, safety approval, or manufacturing release.

## API

- `GET /api/patterns/vision/status`
- `POST /api/patterns/vision/start`
- `POST /api/patterns/vision/stop`
- `POST /api/patterns/257/vision/review` with an image upload and optional prompt

The default prompt asks for visible components, likely functions, uncertainties,
and evidence still required. A human or approved engineering rule must then
decide whether an observation becomes part of the design specification.

