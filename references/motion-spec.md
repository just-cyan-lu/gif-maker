# MotionSpec reference

## Purpose

Represent the intended animation as independent numeric channels plus events. Constraints are selected for the current action instead of hard-coded by action name.

## Minimal schema

```json
{
  "version": 1,
  "frame_count": 9,
  "loop": true,
  "grid": {
    "columns": 3,
    "rows": 3,
    "effect_safe_margin": 12
  },
  "events": [
    {"name": "impact", "frame": 5}
  ],
  "frames": [
    {
      "index": 1,
      "phase": "anticipation",
      "duration_ms": 100,
      "channels": {
        "root_x": 0.5,
        "root_y": 0.8,
        "primary_joint": 0.1,
        "effect_intensity": 0.0
      }
    }
  ],
  "constraints": [
    {
      "channel": "primary_joint",
      "type": "monotonic_nondecreasing",
      "frames": [1, 5],
      "tolerance": 0.02
    },
    {
      "channel": "root_x",
      "type": "hold",
      "frames": [1, 9],
      "tolerance": 0.01
    }
  ],
  "relations": [
    {"type": "event_before_phase", "event": "impact", "phase": "recoil"}
  ]
}
```

Frame indices are one-based and contiguous. Channel values are normalized when possible so values can be compared across resolutions.

## Curve types

The validator supports:

- `hold`: maximum minus minimum remains within tolerance;
- `monotonic_nondecreasing`: values never decrease beyond tolerance;
- `monotonic_nonincreasing`: values never increase beyond tolerance;
- `single_peak`: values rise toward one peak and then fall;
- `return_to_start`: first and last selected values differ by at most tolerance;
- `bounded`: every value lies between `min` and `max`.

Use model and visual review for curves that are difficult to infer numerically, such as expressive arcs or anatomical correctness.

## Action topology examples

### Impulse action

Examples: finger gun, punch, button press.

Phases: anticipation -> drive -> impact event -> recoil -> rebound or recovery.

The drive channel may be monotonic, but only before impact. Recoil cannot precede impact.

### Periodic action

Examples: waving, shaking, nodding.

Use bounded oscillation with explicit peaks and direction changes. Do not impose a global monotonic constraint.

### Ballistic action

Examples: jump, hop, thrown object.

Use a single peak for vertical displacement, stable takeoff and landing positions, and an event at the apex or landing when needed.

### Accumulation and release

Examples: charging energy, inflating, holding a sneeze.

Use slow monotonic accumulation followed by a fast event and decay.

## Planning rules

1. Identify the primary action channel.
2. Identify event frames.
3. Declare which channels stay locked.
4. Choose a curve per channel and phase.
5. Allocate more frames to the primary action than decorative secondary motion.
6. Check causal order before generating images.
7. Keep the first and last states close only when a loop is requested.

Do not force numerical smoothness when a natural hold or sharp impact is intended.
