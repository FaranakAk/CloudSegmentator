# SNOMED mapping (build context, git-ignored except this file)

Optional. If supplied, place exactly one `snomed_mapping_impact_seg*.csv`, its `snomed_mapping_status.json`
(`sha256`, `status` PROVISIONAL or APPROVED, `source`) and, only when approved, `snomed_mapping_approval.json`.
The Dockerfile checks these rules; nb2 bundles the files at the Boundary-B root. Without them nb3 refuses delivery
unless `snomedMappingPath` provides a mapping and an approval record. The table format is in `../README.md`.
