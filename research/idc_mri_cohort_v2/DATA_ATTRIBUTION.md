# Data attribution

The 64 locked volumes come from public collections of the NCI Imaging Data Commons (IDC), data release v25. The licence is set per series. Anyone who uses, retrieves or redistributes these data must cite each source collection by its DOI and acknowledge IDC.

| Collection | Volumes | Licence | Source DOI |
|---|---:|---|---|
| cc_tumor_heterogeneity | 3 | CC BY 4.0 | [10.7937/erz5-qz59](https://doi.org/10.7937/erz5-qz59) |
| cmb_brca | 4 | CC BY 4.0 | [10.7937/dx22-8j71](https://doi.org/10.7937/dx22-8j71) |
| cmb_crc | 6 | CC BY 4.0 | [10.7937/djg7-gz87](https://doi.org/10.7937/djg7-gz87) |
| cmb_gec | 2 | CC BY 4.0 | [10.7937/e7kh-r486](https://doi.org/10.7937/e7kh-r486) |
| cmb_lca | 3 | CC BY 4.0 | [10.7937/3cx3-s132](https://doi.org/10.7937/3cx3-s132) |
| cmb_mml | 1 | CC BY 4.0 | [10.7937/szkb-sw39](https://doi.org/10.7937/szkb-sw39) |
| cmb_ov | 1 | CC BY 4.0 | [10.7937/4nx6-e061](https://doi.org/10.7937/4nx6-e061) |
| covid_19_ny_sbu | 1 | CC BY 4.0 | [10.7937/tcia.bbag-2923](https://doi.org/10.7937/tcia.bbag-2923) |
| cptac_ccrcc | 1 | CC BY 4.0 | [10.7937/k9/tcia.2018.oblamn27](https://doi.org/10.7937/k9/tcia.2018.oblamn27) |
| cptac_pda | 2 | CC BY 4.0 | [10.7937/k9/tcia.2018.sc20fo18](https://doi.org/10.7937/k9/tcia.2018.sc20fo18) |
| cptac_sar | 2 | CC BY 4.0 | [10.7937/tcia.2019.9bt23r95](https://doi.org/10.7937/tcia.2019.9bt23r95) |
| cptac_ucec | 4 | CC BY 4.0 | [10.7937/k9/tcia.2018.3r3juisw](https://doi.org/10.7937/k9/tcia.2018.3r3juisw) |
| eay131 | 2 | CC BY 4.0 | [10.7937/c5ke-yx42](https://doi.org/10.7937/c5ke-yx42) |
| tcga_blca | 7 | CC BY 3.0 | [10.7937/k9/tcia.2016.8lng8xdr](https://doi.org/10.7937/k9/tcia.2016.8lng8xdr) |
| tcga_cesc | 5 | CC BY 3.0 | [10.7937/k9/tcia.2016.sq4m8yp4](https://doi.org/10.7937/k9/tcia.2016.sq4m8yp4) |
| tcga_kich | 2 | CC BY 3.0 | [10.7937/k9/tcia.2016.yu3rbczn](https://doi.org/10.7937/k9/tcia.2016.yu3rbczn) |
| tcga_kirc | 2 | CC BY 3.0 | [10.7937/k9/tcia.2016.v6pbvtdr](https://doi.org/10.7937/k9/tcia.2016.v6pbvtdr) |
| tcga_kirp | 3 | CC BY 3.0 | [10.7937/k9/tcia.2016.acwogbef](https://doi.org/10.7937/k9/tcia.2016.acwogbef) |
| tcga_lihc | 2 | CC BY 3.0 | [10.7937/k9/tcia.2016.immqw8uq](https://doi.org/10.7937/k9/tcia.2016.immqw8uq) |
| tcga_prad | 4 | CC BY 3.0 | [10.7937/k9/tcia.2016.yxoglm4y](https://doi.org/10.7937/k9/tcia.2016.yxoglm4y) |
| tcga_ucec | 4 | CC BY 3.0 | [10.7937/k9/tcia.2016.gkj0zwac](https://doi.org/10.7937/k9/tcia.2016.gkj0zwac) |
| varepop_apollo | 3 | CC BY 4.0 | [10.7937/ghkn-md15](https://doi.org/10.7937/ghkn-md15) |

**Acknowledging IDC:** Fedorov A, et al. National Cancer Institute Imaging Data Commons: Toward Transparency, Reproducibility, and Scalability in Imaging Artificial Intelligence. *RadioGraphics* 43(12), 2023. https://doi.org/10.1148/rg.230180

**Generating citations:** full citations can be generated with idc-index, by passing the locked SeriesInstanceUIDs to `IDCClient().citations_from_selection(seriesInstanceUID=[...])`.

**Licences of derived records:** this folder's derived metadata records keep the attribution above. They carry no other data licence. The repository's code licence (Apache 2.0, `LICENSE` at the repository root) applies to the scripts.
