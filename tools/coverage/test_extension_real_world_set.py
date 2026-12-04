import json
import pathlib
import tempfile
import unittest

from extension_real_world_set import generate


class RealWorldExtensionTest(unittest.TestCase):
    def test_generated_inputs_match_proven_inputs(self):
        coverage = pathlib.Path(__file__).resolve().parents[2] / 'coverage'
        for build in ('8.3.27.2214', '8.5.1.1150', '8.5.1.1529'):
            with self.subTest(build=build), tempfile.TemporaryDirectory(dir=coverage.parent) as work:
                expected = coverage / build / 'extensions/combined-real-world/input'
                generated = pathlib.Path(work) / 'fixture'
                generate(coverage / build, generated)
                actual = generated / 'input'
                # Source-manifest paths are relative to the destination, so
                # only the provenance locator depends on this temporary root.
                values = lambda tree: json.loads((tree / 'values.json').read_text(encoding='utf-8'))
                want = values(expected)
                got = values(actual)
                self.assertEqual(want['sources'][0]['manifest_sha256'], got['sources'][0]['manifest_sha256'])
                want.pop('sources')
                got.pop('sources')
                self.assertEqual(want, got)
                def files(tree):
                    return {p.relative_to(tree).as_posix(): p.read_bytes()
                            for p in tree.rglob('*') if p.is_file() and p.name != 'values.json'}
                self.assertEqual(files(expected), files(actual))


if __name__ == '__main__':
    unittest.main()
