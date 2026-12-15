# Targeted visual review

Only the cases that the AI-assisted screening could not settle are included here. Each row of `targeted_review.csv` gives the reason, the AI observations, the frozen criterion that applies, a recommended disposition and the sheets to look at. The AI observations are screening evidence. They are not expert anatomical validation, and the recommendations are not decisions.

For each row:

1. Look at the listed sheets in `images/`. Open the NIfTI file if a sheet is not enough.
2. Fill in `researcher_decision` (`accept`, `reject` or `uncertain`) and `researcher_reason`.

The criteria come from the frozen protocol, section 5:
- **Region:** the images show the intended region. Reject another region or a dedicated prostate examination.
- **Coverage:** at least one qualifying structure has meaningful coverage.
- **Pair:** a qualifying structure has meaningful coverage in both volumes.
- **Quality:** the volume is not technically unusable.

Moderate artefacts, partial coverage, a narrow field of view, pathology, surgical changes and unusual anatomy are not reasons to reject.

A pair stands or falls with its two volumes. A rejected volume is replaced by the frozen replacement order only after you decide.
