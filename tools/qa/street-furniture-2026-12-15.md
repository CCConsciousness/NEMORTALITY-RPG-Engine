# Street furniture candidate review — 2026-12-15

Run 49525248955, artifact 16870078295, extraction commit 7ca3f469f82d200e22b4f5642efdae7c6730c8b0. Downloaded actual ZIP and inspected eight PNGs composited on gray at native size.

- Gold bench (130x103): no obvious detached fragments.
- Green bench (141x100): detached fragments at right and bottom.
- Stone bench (133x100): green fragments at left edge.
- Wood bench (162x100): detached fragments below feet.
- Bicycle pair (160x113): right wheel appears clipped at crop edge; blue fragment at lower right. Revisit source bounding box before masking.
- Bicycle rack (58x84): independently visible, small fragments around feet require source comparison.
- Bus shelter (214x132): largely intact; isolated speck above roof.
- Stone picnic set (147x114): no obvious detached fragments; retain grouped furniture.

No approval granted: source completeness and RGB fidelity not checked in this review. Next: compare bicycle crop to original atlas, expand only if source permits, then localized fragment masks for benches and shelter. No original art or live rendering changes.
