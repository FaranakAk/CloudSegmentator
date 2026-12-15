# Evaluation strategy for the anatomical classification

This replaces the earlier, larger proposal with two readers and an image sample.

| | Step 2B.1c: interpretation audit | Final cohort quality control |
|---|---|---|
| Question | Would another reader interpret the same metadata differently, and is there a pattern? | Does the series show the inferred region, and how completely? |
| Material | 150 distinct metadata combinations | Images of the selected cohort |
| Reader | Language model in one Temporary ChatGPT session, blinded to our result | To be decided |
| Result | List of systematic disagreements for human review | Verified coverage |
| Status | Completed: [conclusions](../02B1c_interpretation_audit/audit_conclusions.md) | Deferred |

**What the audit can show:** term rules that misread text, collection rules that another reader would not follow, and conventions that are unclear.

**What it cannot show:** whether the anatomy is right. If the metadata are wrong, both readers can be wrong in the same way. Agreement is therefore not reported as accuracy.

**Earlier image access** is considered only if the audit points to a specific problem that text cannot settle.

**Independence:** TotalSegmentator, MRSegmentator, VIBESegmentator and IMPACT-Seg are not used to define or check regions, now or in quality control.

Selection, files and instructions: [Step 2B.1c README](../02B1c_interpretation_audit/README.md).
