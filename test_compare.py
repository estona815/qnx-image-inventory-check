import unittest
from compare_probe import compare
from listing_probe import decode_listing

def sample(pre='', body='', root='---- ---- Root-dirent', mount='/'):
    return decode_listing(f"""Offset Size Name
10 20 Image-header mountpoint={mount}
{pre}
{root}
12 3 bin/demo
{body}
Checksums: image=0x1 startup=0x2""")

class Boundaries(unittest.TestCase):
    def test_paths_before_marker_are_not_inventory(self):
        self.assertEqual(compare(sample(),sample(pre="20 a boot/metadata"))["added"],[])
    def test_missing_and_duplicate_markers(self):
        for marker in ('','---- ---- Root-dirent\n---- ---- Root-dirent'):
            with self.assertRaisesRegex(ValueError,'Root-dirent'):
                compare(sample(),sample(root=marker))
    def test_root_links_and_files(self):
        a=sample(body="---- 4 tmp -> /abc\n200 3 name")
        b=sample(body="---- 4 tmp -> /xyz\n201 3 other")
        self.assertEqual(compare(a,b),dict(mountpoint='/',added=['other'],removed=['name'],size_or_link_changed=['tmp']))
    def test_repeated_names(self):
        with self.assertRaisesRegex(ValueError,'Duplicate path'):
            compare(sample(),sample(body='15 4 foo\n25 4 foo'))
    def test_mounts(self):
        for invalid in [sample(mount='/other'),sample(mount='/ mountpoint=/x'),sample(pre='2 3 Image-header mountpoint=/')]:
            with self.assertRaises(ValueError):
                compare(invalid,sample())
    def test_regular_file_named_like_boundary(self):
        self.assertEqual(compare(sample(),sample(body="23 a Root-dirent"))["added"],["Root-dirent"])

    def test_exact_final_field(self):
        for eol in ("\n", "\r\n"):
            with self.subTest(eol=eol):
                text = eol.join(["Offset Size Name", "10 20 Image-header mountpoint=/",
                    "---- ---- Root-dirent", "---- 5 tmp -> /abc ", "11 2 my name ",
                    "  Checksums: image=0x1 startup=0x2  ", ""])
                link, file = decode_listing(text).entries[-2:]
                self.assertEqual(link.link_target, "/abc ")
                self.assertEqual(file.name, "my name ")
