import unittest
from image_inventory import parse_buildfile

class TestBootPrefix(unittest.TestCase):
    def test_attribute_drives_implicit_path(self):
        for mode in ("virtual", "physical"):
            for label in ("boot", ".bootstrap", "my_boot"):
                with self.subTest(mode=mode, label=label):
                    header=f"[{mode}=x86_64,bios] {label} = {{\n}}\n"
                    places, skipped=parse_buildfile(header+"esh=esh\n/bin/ls=ls")
                    self.assertEqual(list(places), ["/proc/boot/esh","/bin/ls"])
                    self.assertEqual(skipped,[(1,"bootstrap")])

    def test_explicit_prefix_and_inline_body(self):
        header="[virtual=x86_64,bios] .bootstrap = {\n}\n"
        for prefix,want in [('""','/esh'),('tools','/tools/esh')]:
            places,_=parse_buildfile(header+f"[prefix={prefix}]\nesh=esh")
            self.assertEqual(list(places),[want])
        places,skipped=parse_buildfile(".bootstrap = {\n}\nesh=esh")
        self.assertEqual(list(places),["/esh"])
        self.assertEqual(skipped,[(1,"inline_body")])

    def test_ambiguous_mode_fails_closed(self):
        h="[virtual=x86_64,bios] .bootstrap = {\n}\n"
        for text in ("esh=esh\n"+h,h+h,"[physical=x virtual=y] .bootstrap = {\n}",
                     "[virtual=] .bootstrap = {\n}"):
            with self.assertRaises(ValueError):
                parse_buildfile(text)
