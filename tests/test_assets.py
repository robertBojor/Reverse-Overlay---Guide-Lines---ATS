"""Checks the generated model files: python3 -I tests/test_assets.py"""
import importlib.util
import math
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('make_assets', ROOT / 'tools' / 'make_assets.py')
assets = importlib.util.module_from_spec(spec)
spec.loader.exec_module(assets)


def read_pmg(data):
    """Reads positions, normals and triangles by following the file's offsets."""
    assert data[:4] == b'\x15gmP'
    pieces, parts = struct.unpack_from('<2i', data, 4)
    assert (pieces, parts) == (1, 1)
    bounds = struct.unpack_from('<10f', data, 0x20)
    piece = struct.unpack_from('<i', data, 0x54)[0]
    index_count, vertex_count = struct.unpack_from('<2i', data, piece)
    assert struct.unpack_from('<10f', data, piece + 20) == bounds
    stride, position, normal, uv, colour = struct.unpack_from('<5i', data, piece + 60)
    index_start = struct.unpack_from('<i', data, piece + 96)[0]
    assert index_start + index_count * 2 == len(data)
    assert position + vertex_count * stride == index_start
    at = lambda start, i, n: struct.unpack_from(f'<{n}f', data, start + i * stride)
    positions = [at(position, i, 3) for i in range(vertex_count)]
    normals = [at(normal, i, 3) for i in range(vertex_count)]
    indices = struct.unpack_from(f'<{index_count}H', data, index_start)
    triangles = [indices[i:i + 3] for i in range(0, index_count, 3)]
    return bounds, positions, normals, triangles


class Assets(unittest.TestCase):
    def setUp(self):
        self.files = assets.model_files()

    def test_expected_models(self):
        # Names used by the current plugin, and by 0.2.0 - 0.3.0 (dots).
        for name in ('line_red', 'line_yellow', 'line_green', 'line_blue', 'dot_red', 'dot_green'):
            for ext in ('pmd', 'pmg'):
                self.assertIn(f'model/rto_guides/{name}.{ext}', self.files)

    def test_geometry(self):
        for name, data in self.files.items():
            if not name.endswith('.pmg'):
                continue
            with self.subTest(name):
                bounds, positions, normals, triangles = read_pmg(data)
                centre, radius, low, high = bounds[:3], bounds[3], bounds[4:7], bounds[7:]
                for p in positions:
                    self.assertLessEqual(math.dist(p, centre), radius + 1e-6)
                    for i in range(3):
                        self.assertTrue(low[i] <= p[i] <= high[i])
                for a, b, c in triangles:
                    u = [positions[b][i] - positions[a][i] for i in range(3)]
                    v = [positions[c][i] - positions[a][i] for i in range(3)]
                    n = normals[a]
                    cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
                             u[0] * v[1] - u[1] * v[0])
                    self.assertLess(sum(x * y for x, y in zip(cross, n)), 0)  # clockwise
                    self.assertAlmostEqual(math.hypot(*n), 1.0, places=5)
                    self.assertGreater(n[1], 0)  # every face is visible from above

    def test_sizes_match_the_plugin(self):
        guides = (ROOT / 'src/core/guides.hpp').read_text()
        forward = (ROOT / 'src/core/forward.hpp').read_text()
        value = lambda text, name: float(re.search(rf'double {name} = ([0-9.]+);', text)[1])
        self.assertGreater(assets.STRIP_TOP[1], value(guides, 'spacing'))
        self.assertEqual(assets.FORWARD_SIZE,
                         (value(forward, 'piece_width'), value(forward, 'spacing')))

    def test_references_resolve(self):
        for name, data in self.files.items():
            with self.subTest(name):
                if name.endswith('.pmd'):
                    start = struct.unpack_from('<I', data, 0x3C)[0]
                    size = struct.unpack_from('<I', data, 0x20)[0]
                    self.assertEqual(start + size, len(data))
                    self.assertIn(data[start + 1:-1].decode(), self.files)
                elif name.endswith('.mat'):
                    self.assertIn(re.search(r'source : "/(.+)"', data.decode())[1], self.files)
                elif name.endswith('.tobj'):
                    self.assertEqual(struct.unpack_from('<Q', data, 0x28)[0], len(data) - 0x30)
                    self.assertIn(data[0x31:].decode(), self.files)
                elif name.endswith('.dds'):
                    self.assertEqual(len(data), 128 + 8 * 8 * 4)


if __name__ == '__main__':
    unittest.main()
