"""Development-only EPUBCheck runner. Requires Java and an internet connection.

The toolkit itself is offline. This explicit validation command downloads a
versioned W3C EPUBCheck release, verifies its checksum, and runs it in a temp dir.
"""

import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request
from zipfile import ZipFile

URL = "https://github.com/w3c/epubcheck/releases/download/v5.3.0/epubcheck-5.3.0.zip"
SHA256 = "6c07e68584b2e2ce2f89fe06e1246dfead3eb36b46b340e7d93524f29dcff6c5"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epub", type=Path)
    parser.add_argument("--archive", type=Path, help="Use an already downloaded EPUBCheck ZIP")
    args = parser.parse_args()
    java = shutil.which("java")
    if java is None:
        parser.error("Java is required for EPUBCheck; install a JRE/JDK first")
    if not args.epub.is_file():
        parser.error("EPUB file does not exist")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        archive = args.archive or root / "epubcheck.zip"
        if not args.archive:
            urllib.request.urlretrieve(URL, archive)
        if sha256(archive.read_bytes()).hexdigest() != SHA256:
            raise ValueError("EPUBCheck ZIP checksum mismatch")
        with ZipFile(archive) as package:
            package.extractall(root)
        return subprocess.run([java, "-jar", str(root / "epubcheck-5.3.0" / "epubcheck.jar"),
                               str(args.epub.resolve()), "--failonwarnings"]).returncode


if __name__ == "__main__":
    raise SystemExit(main())
