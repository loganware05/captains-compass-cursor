"""Allocate an empty repository directory for the lifetime of a test case."""

import tempfile
import unittest
from pathlib import Path


def temporary_repo(case: unittest.TestCase, prefix: str) -> Path:
    directory = tempfile.TemporaryDirectory(prefix=prefix)
    case.addCleanup(directory.cleanup)
    return Path(directory.name)
