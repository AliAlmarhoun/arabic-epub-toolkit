# Contributing

Open an issue with the smallest manuscript that reproduces a problem, the command
you ran, Python/OS versions, and the expected output. Only share text you have
permission to publish; synthetic examples are ideal.

For changes, install the package with `python -m pip install -e .`, add a regression
test for changed behavior, and run `python -m unittest discover -s tests -v`.
Keep reading text separate from lossy search normalization and preserve source
metadata. Core utilities should remain dependency-free and work offline.

EPUB changes should pass EPUBCheck and be inspected in a reader. Explain any
unsupported Markdown syntax clearly rather than silently dropping content.
