# Data source notes

## Exam scores

- **Repository:** [sdgedfegw/du-lieu-diem-thi](https://github.com/sdgedfegw/du-lieu-diem-thi), branch `main`, MIT License.
- **Files used:** `du_lieu_diem_thi_2024.csv`, `du-lieu-diem-thi-2025-ct2018.csv`, `du_lieu_diem_thi_2026.csv`. They are stored with Git LFS; `scripts/01_collect_data.py` reads each LFS pointer (SHA-256 and size), downloads the file from `media.githubusercontent.com`, and checks both. The hashes of the copy used for this project are in `data/raw/collection_metadata.json`.
- **Unit:** one row per candidate: candidate number (`SBD`), province code (`Tinh`), foreign-language code (`MaMonNgoaiNgu`), one column per subject, and pre-computed block scores (`KhoiA`, `KhoiD`, ...). A blank cell means the candidate did not sit that subject.
- **Not used:** the 2025 file for independent candidates on the 2006 curriculum (`...-ct2006.csv`), the combined multi-year Kaggle bundle, and files for other years. Step 03 skips them unless asked (`--include-ct2006`, `--years`).
- **Privacy:** the raw files contain candidate numbers, so they are git-ignored and never published. Every exported file is aggregated to province or national level.

## Why not other 2026 sources

The 2026 scores published in the TruongThuHa and duongtrongnguyen123 repositories carry no license, their author asks that the data not be republished, and their format does not separate English from other foreign languages. Their total of 1,200,202 candidates is used only as a cross-check: our 2026 file has 1,208,863 candidates (0.7% more).

## Province codes

- 2024 and 2025 use the 63 pre-merger province codes (64 rows, including the former Hà Tây). `data/raw/province_codes_old63.csv` maps each to one of the 34 provinces created by the 2025 merger.
- 2026 uses the 34 new codes natively. `data/raw/province_codes_new34.csv` lists them.
- The names of the 34 new codes were inferred from the code list in the source README (each code matches the administrative code of the province that gives the merged province its name). A check in the data supports the mapping: for every province, 2026 candidates divided by 2025 candidates lies between 1.01 and 1.10, close to the national ratio of 1.06.

## Official figures

`data/raw/official_reference.csv` is for national figures published by the Ministry of Education and Training (for example the national mean in Mathematics each year). `scripts/verify.py` compares our numbers with every row in it. It holds the Ministry's Mathematics candidate counts and means for 2024–2026, as reported in the press, with their sources.