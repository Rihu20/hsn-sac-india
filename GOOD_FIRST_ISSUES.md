# Good First Issues

1. **Import the full official master** — run `scripts/update_dataset.py` on the
   GST portal HSN/SAC Excel, review the diff, update `dataset_meta.json`, open a PR.

2. **Hindi keywords** — add Hindi/Hinglish keywords (e.g. "chawal", "kapda",
   "joota") to common codes so searches in Hindi work.

3. **Verify one rate file entry per PR** — pick 5 codes from
   `data/rates/gst_rates_2025-09-22.json`, check them against Notification
   9/2025-CT(Rate), fix and cite the entry number.

4. **8-digit rates for chapter 61/62 apparel** — model the value-based slab
   (`condition`) as structured data (`max_value_per_piece`) and use it in `get_rate`.

5. **`search()` ranking tests** — add 20 real-world queries with expected
   codes and tune scoring in `core.search`.
