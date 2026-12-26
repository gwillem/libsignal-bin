import unittest
from unittest.mock import patch

from check_update import resolve, select

LOCK = "v0.9.9 " + "a" * 40


def release(tag, prerelease=False):
    return {"tag_name": tag, "prerelease": prerelease, "draft": False}


class SelectionTest(unittest.TestCase):
    def test_numeric_version_order_and_no_downgrades(self):
        new = select(LOCK, release("v0.10.0"), lambda tag: "b" * 40)
        self.assertEqual(new, ("v0.10.0", "b" * 40, True))
        self.assertEqual(select(LOCK, release("v0.8.8")), select(LOCK))
        self.assertEqual(select(LOCK, release("v0.9.9"), lambda tag: "a" * 40), select(LOCK))

    def test_reject_retagged_and_unstable_releases(self):
        for candidate in [release("v0.9.9"), release("v0.10.0", True),
                          release("v0.10.0-rc1"), release("v1.0.0\nchanged=true")]:
            with self.assertRaises(ValueError):
                select(LOCK, candidate, lambda tag: "b" * 40)
        with self.assertRaises(ValueError):
            select(LOCK, release("v1.0.0"), lambda tag: "not-a-sha")

    @patch("check_update.subprocess.check_output")
    def test_lightweight_and_annotated_tags(self, output):
        output.return_value = "a" * 40 + "\trefs/tags/v1.0.0\n"
        self.assertEqual(resolve("v1.0.0"), "a" * 40)
        output.return_value += "b" * 40 + "\trefs/tags/v1.0.0^{}\n"
        self.assertEqual(resolve("v1.0.0"), "b" * 40)
