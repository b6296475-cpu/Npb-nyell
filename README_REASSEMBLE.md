# NPB_NYELL_UPDATE_v1.65.zip

Binary file `NPB_NYELL_UPDATE_v1.65.zip` (213 KB, MD5: `5301015534e27b53b8bba7c0fe567d13`).

Because GitHub's file API cannot store raw binary content directly through the MCP integration, the zip is stored as 32 base64-encoded text chunks inside the `parts/` directory.

## How to restore the zip file

Run the included Python script:

```bash
python3 reassemble.py
```

This will:
1. Read every file in `parts/` (named `part_aa.b64`, `part_ab.b64`, ..., `part_bf.b64`)
2. Decode each from base64
3. Concatenate the decoded bytes in alphabetical order
4. Write the result to `NPB_NYELL_UPDATE_v1.65.zip`
5. Verify the MD5 hash matches `5301015534e27b53b8bba7c0fe567d13`

Requirements: Python 3 (standard library only, no extra packages needed).

## One-liner alternative (no Python)

If you prefer a shell one-liner using standard Unix tools:

```bash
cat parts/part_*.b64 | base64 -d > NPB_NYELL_UPDATE_v1.65.zip
md5sum NPB_NYELL_UPDATE_v1.65.zip
# expected: 5301015534e27b53b8bba7c0fe567d13
```

## File listing

- `reassemble.py`           - Python reassembly script (run this)
- `README_REASSEMBLE.md`    - This file
- `parts/part_aa.b64`       - chunk 1 of 32
- `parts/part_ab.b64`       - chunk 2 of 32
- ... (32 chunks total)
- `parts/part_bf.b64`       - chunk 32 of 32
