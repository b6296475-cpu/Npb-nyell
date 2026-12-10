#!/usr/bin/env python3
"""
Reassemble NPB_NYELL_UPDATE_v1.65.zip from base64-encoded chunk files.

This script reads all chunk files (parts/part_*.b64) in alphabetical order,
decodes each from base64, concatenates the decoded bytes, and writes the
result to NPB_NYELL_UPDATE_v1.65.zip. It then verifies the MD5 hash.

Usage:
    python3 reassemble.py

Output:
    NPB_NYELL_UPDATE_v1.65.zip  (the restored binary zip file)
"""

import base64
import glob
import hashlib
import os
import re
import sys

EXPECTED_MD5 = "5301015534e27b53b8bba7c0fe567d13"
OUTPUT_FILE = "NPB_NYELL_UPDATE_v1.65.zip"
CHUNKS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts")


def main():
    # Find all chunk files in alphabetical order
    pattern = os.path.join(CHUNKS_DIR, "part_*.b64")
    chunks = sorted(glob.glob(pattern))

    if not chunks:
        print("ERROR: No chunk files found in %s" % CHUNKS_DIR)
        print("Expected files matching: part_*.b64")
        sys.exit(1)

    print("Found %d chunk files." % len(chunks))

    # Reassemble
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), OUTPUT_FILE)
    md5 = hashlib.md5()
    total_bytes = 0

    with open(output_path, "wb") as out:
        for i, chunk_path in enumerate(chunks, 1):
            with open(chunk_path, "r") as f:
                b64_data = re.sub(r"\s+", "", f.read())
            decoded = base64.b64decode(b64_data)
            out.write(decoded)
            md5.update(decoded)
            total_bytes += len(decoded)
            print("  [%2d/%2d] %s -> %d bytes" % (i, len(chunks), os.path.basename(chunk_path), len(decoded)))

    actual_md5 = md5.hexdigest()
    print()
    print("Reassembly complete.")
    print("  Output file: %s" % output_path)
    print("  Total size:  %d bytes (%.1f KB)" % (total_bytes, total_bytes / 1024.0))
    print("  MD5 (actual):   %s" % actual_md5)
    print("  MD5 (expected): %s" % EXPECTED_MD5)

    if actual_md5 == EXPECTED_MD5:
        print()
        print("SUCCESS: MD5 hash matches. The file is correctly reassembled.")
    else:
        print()
        print("WARNING: MD5 hash does NOT match! The file may be corrupted.")
        sys.exit(2)


if __name__ == "__main__":
    main()
