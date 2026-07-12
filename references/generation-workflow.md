# Generation and QA workflow

## Registered character generation

Create a work canvas that repeats the same source subject at identical scale and coordinates. Ask the image model to change only the motion regions declared in MotionSpec.

Prompt invariants explicitly:

- same face, hair, clothing, proportions, linework, and palette;
- locked camera, crop, head center, torso center, and scale;
- no text, watermark, or added objects;
- small changes between adjacent frames;
- exact panel count and reading order.

Generate large effects separately. A model-generated gutter is not a boundary guarantee.

## Subject stability

Prefer one registered generation batch. Do not mix complete character frames from unrelated runs.

After accepting the sequence:

1. identify the alpha component containing the subject anchor;
2. preserve it as the immutable subject layer;
3. store effects as separate layers;
4. never use a broad yellow, white, or skin-color erase rule on the subject;
5. verify that locked subject pixels did not become transparent.

If the source has a complex opaque background, isolate the subject before animation or lock the background independently. Transparent and flat-background stickers are the most reliable mode.

## Effect layers and overscan

Create one effect layer per frame. Use an oversized canvas when the effect travels outside the nominal cell during generation.

Record the logical origin of an overscan layer. The compositor crops the alpha bounding box, scales only when necessary, and applies the smallest translation that fits the complete effect inside the safe rectangle.

Do not accept a fitted effect when it visibly detaches from the hand, mouth, impact point, or other trigger. Regenerate a smaller effect or shorten its travel path.

## Local repair hierarchy

Use this order:

1. change only the effect layer;
2. patch only the malformed hand, mouth, or moving region;
3. replace one failing in-between using the same master references;
4. regenerate the whole sequence only when the action topology itself is wrong.

When one pose violates a curve, holding the previous accepted pose with a changed effect can be better than adding an unnatural intermediate.

## Visual QA checklist

- Exact frame count and order.
- Natural action causality and declared MotionSpec curves.
- No unplanned camera, root, head, or torso movement.
- Stable identity, anatomy, clothing, and line style.
- Effects appear across enough frames to communicate the primary event.
- No effect is clipped, detached, or assigned to a neighboring frame.
- First-to-last transition matches loop policy.
- GIF playback looks stable at actual duration, not only as a contact sheet.

## Failure interpretations

- Stable numeric anchor but visible jitter: likely scale, head-to-torso geometry, or mixed-generation drift.
- Transparent hole in hair or skin: destructive color extraction damaged the subject.
- Effect visible in the previous cell: effect was generated on the combined sheet rather than fitted as an independent layer.
- Arm extends, bends, then extends before impact: the drive curve or event ordering is wrong.
- Excessive smoothness: too many literal intermediate poses replaced natural holds or impact timing.
