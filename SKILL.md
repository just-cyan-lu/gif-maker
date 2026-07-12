---
name: animate-gif-meme
description: Create looping GIF meme animations from one character image, a motion description, and a user-selected frame count. Use when Codex needs to extend a still PNG, JPEG, or WebP into stable consecutive frames; plan action timing; preserve character identity and screen position; generate a clean N-cell sprite sheet; isolate and fit effects; assemble a GIF; or diagnose drift, malformed limbs, discontinuity, and cross-cell overflow.
---

# Animate GIF Meme

Turn a still character into a short, stable animation while keeping action planning, image generation, effects, and deterministic assembly separate.

## Agent-terminal behavior

Treat natural language as the product interface. The user supplies an image, an action description, and a frame count; the agent performs planning, image generation, script execution, validation, and file handling internally.

Do not ask the user to run Python, install an IDE, create JSON, split frames, or execute shell commands. Ask only for a genuinely missing creative choice that would materially change the animation. Explain results in visual terms and return the finished artifacts.

## Required inputs

Collect or infer:

- source image;
- action description;
- frame count;
- loop preference, defaulting to a seamless loop;
- source-frame role, defaulting to the middle keyframe when the user asks to extend motion before and after the source;
- background policy: preserve, solid color, or transparent.

Use left-to-right, top-to-bottom frame order. Auto-layout near square. Keep an incomplete final row left-aligned and leave unused slots transparent. Do not create a numbered preview sheet unless requested.

## Non-negotiable rules

1. Keep the subject identity, scale, crop, camera, and locked body anchors stable unless the action explicitly moves them.
2. Do not repair a good sequence by mixing full-character frames from different generation runs.
3. Treat the accepted subject layer as immutable during post-processing.
4. Generate or extract effects as independent per-frame layers. Never destructively remove broad color ranges from the subject.
5. Fit every effect inside its own frame safe box before composing the sprite sheet.
6. Derive motion constraints from the current action. Never apply one action's joint rule globally.
7. Prefer a local repair over regenerating an accepted sequence.

## Workflow

### 1. Inspect and lock invariants

Load the source image at original detail. Record face, hair, clothing, proportions, line style, palette, camera, crop, and background. Choose a stable anchor:

- face animation: eye midpoint or nose;
- upper body: neck base or sternum;
- standing body: foot contact center;
- seated body: seat contact;
- nonhuman subject: main-body center or contact point.

Separate planned root motion from accidental drift. A jump may move; a hand gesture normally must not move the torso.

### 2. Build a MotionSpec

Read [motion-spec.md](references/motion-spec.md). Convert the request into phases, events, independent channels, numeric frame values, and declared constraints.

Use action topology rather than literal one-pose-per-phrase prompting. Allocate more adjacent frames to the primary action. Overlap secondary motion only when it improves the result.

Validate the MotionSpec internally before image generation:

```bash
python scripts/animation_pipeline.py validate \
  --motion-spec <motion-spec.json> \
  --frames-dir <registered-character-frames>
```

### 3. Generate registered character frames

Use the built-in image generation/edit tool and follow the installed image-generation skill.

For short animations, create a registered work sheet by repeating the same source subject in every cell, then edit only declared moving regions. Generate character motion without large projectile effects so effects cannot contaminate adjacent cells.

For longer or complex animations, generate a small set of keyframes, approve them, then add in-betweens. Always reference the original identity and stable keyframes. Never chain each frame only from the previous frame.

Split the work sheet immediately into independent RGBA frames. Keep the best accepted sequence as the sole master.

```bash
python scripts/animation_pipeline.py split \
  --sheet <registered-work-sheet.png> \
  --frame-count <N> \
  --columns <columns> \
  --rows <rows> \
  --out-dir <subject-frames>
```

### 4. Freeze the subject layer

After accepting the character motion, do not color-key or broadly erase the character. Preserve the connected alpha component containing the body anchor as the immutable subject layer.

If an effect is already present and disconnected, treat non-subject components as candidate effects. If an effect touches the subject and cannot be separated safely, regenerate an effect-only layer or use an explicit mask.

### 5. Generate effects independently

Read [generation-workflow.md](references/generation-workflow.md). Create each effect on its own transparent or chroma-key canvas. Overscan canvases are allowed and preferred for traveling effects.

Record each overscan layer's logical origin, for example:

```json
{
  "frame-006.png": [-64, 0]
}
```

The deterministic compositor fits the complete effect into the frame safe box. If fitting moves an effect too far from its trigger point, regenerate a smaller effect instead of accepting a detached effect.

### 6. Compose the deliverables

Name subject frames and effect layers `frame-001.png`, `frame-002.png`, and so on.

```bash
python scripts/animation_pipeline.py compose \
  --motion-spec <motion-spec.json> \
  --frames-dir <subject-frames> \
  --effects-dir <effect-layers> \
  --effect-origins <origins.json> \
  --out-frames-dir <output/frames> \
  --out-sheet <output/sprite-sheet.png> \
  --out-gif <output/animation.gif> \
  --report <output/composition-report.json>
```

Omit effect arguments when no independent effects exist.

### 7. Validate and repair

Run validation again on the composed frames. When a locked subject plate and mask exist, pass them to detect accidental subject changes:

```bash
python scripts/animation_pipeline.py validate \
  --motion-spec <motion-spec.json> \
  --frames-dir <output/frames> \
  --locked-reference <subject-reference.png> \
  --locked-mask <locked-region-mask.png>
```

Also inspect the GIF visually at actual playback speed. Reject:

- unplanned subject translation, scale change, or head-to-torso deformation;
- malformed hands, limbs, face, or clothing;
- a channel that violates its declared curve;
- effect timing that violates event causality;
- an effect touching or crossing a frame boundary;
- a loop with an unplanned first-to-last jump.

Repair only the failing region or layer. Preserve accepted poses and timing.

## Deliverables

Return:

- clean sprite sheet;
- individual RGBA frames;
- looping GIF;
- MotionSpec JSON;
- composition report when effects were fitted.

Report saved paths, frame order, and any non-default assumptions.

## Resources

- [motion-spec.md](references/motion-spec.md): generic action topology, channel curves, schema, and examples.
- [generation-workflow.md](references/generation-workflow.md): registered generation, immutable subject layers, effects, repair, and QA.
- `scripts/animation_pipeline.py`: split registered sheets, validate MotionSpec files, fit effect layers, compose frames, create sheets/GIFs, and verify locked subject regions.
