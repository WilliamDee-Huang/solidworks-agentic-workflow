# Assembly Acceptance

An assembly is accepted only when its relationships are proven in assembly context. Components that merely look aligned in a screenshot are not assembled.

## Required Evidence

- Native `.SLDASM` plus every referenced native component.
- All required components resolved, not suppressed or lightweight when inspected.
- Component count and referenced file paths.
- Real Mate features under the assembly MateGroup.
- Mate type, entity pair, alignment, distance/angle, and error code.
- Intended fixed component and intended remaining degrees of freedom.
- Rebuild result after reopening the saved assembly.
- Isometric/front/top/right previews.
- Interference or clearance result when interfaces carry load or locate parts.

## Stable Mate Sequence

1. Insert the datum or flange component first and fix only that component.
2. Resolve each added component before retrieving faces or features.
3. Retrieve part entities, then map them into assembly context with `GetCorresponding()`.
4. Use concentric mates for axes, coincident mates for seating faces, and distance mates only when a real offset is required.
5. Check selected-entity count before calling `AddMate5`.
6. Check the returned Mate feature and error code.
7. Rebuild, save, close, reopen, and enumerate Mate features again.

## Common False Positives

- Components were inserted at matching XYZ coordinates but have no mates.
- Part-document faces were selected directly instead of assembly-context entities.
- A concentric mate exists, but seating faces are separated or inverted.
- Everything is fixed, hiding a missing mate and destroying intended motion.
- A screenshot from one view hides an axial gap.
- A derived STEP looks correct while the native assembly has broken references.

For motion assemblies, prove the intended free rotation or translation. For load-carrying assemblies, prove the complete contact path before downstream simulation.
