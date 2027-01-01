"""Builds the guide-line mod package (out/ats_reverse_overlay.scs).

Every model, texture and material is generated here from the dimensions
below; no model file is read as input. Two shapes are used:

  strip   reverse lines: a low bar with a flat top and all four sides sloped,
          like a painted kerb. The runtime lays one every 0.25 m, and the
          strips overlap into a continuous line.
  ribbon  forward line: one flat rectangle. It is see-through, so it has no
          sides, and pieces and parallel strips meet edge to edge. The runtime
          lays several for wider lines, since instances cannot be scaled.

The small square tiles used by plugins 0.2.0 - 0.3.0 stay in the package so
those plugins keep working with this mod.

    python3 -I tools/make_assets.py [scs|workshop|all] [ats|ets2]
      scs       stage files in out/mod_stage (ETS2: out/mod_stage_ets2), zipped
                by tools/pack_scs.ps1
      workshop  write the uploader layout to workshop/<game>/upload
The models are the same for both games; only the name, icon and Workshop
item differ.
"""
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODEL_DIR = 'model/rto_guides'
TOP_HEIGHT = 0.05  # metres, top surface of every shape above its origin

# Reverse strip, metres. The flat top must stay longer than
# GuideOptions::spacing in src/core/guides.hpp, or the line gets notches.
STRIP_BASE = (0.14, 0.34)  # width, length at the bottom
STRIP_TOP = (0.10, 0.30)   # width, length at the top

# Forward ribbon, metres; must match ForwardOptions::piece_width and
# ForwardOptions::spacing in src/core/forward.hpp.
FORWARD_SIZE = (0.15, 1.0)
FORWARD_COLOURS = {'blue': (110, 185, 255)}
FORWARD_OPACITY = 0.75  # from the texture alpha, with the alpha-blended .over effect

DOT_TILE = 0.12  # forward dot tile edge, for plugins 0.2.0 - 0.3.0
DOT_COLOURS = ('red', 'green')  # left, right

# Glow at night: (luminance_night, luminance_output). The forward line is on
# screen all the time while driving, so it glows less.
REVERSE_LUMINANCE = (3.5, 550.0)
FORWARD_LUMINANCE = (2.0, 250.0)

# name -> sRGB colour. Texture and material diffuse multiply; the diffuse is
# the linear equivalent, which keeps the colours saturated.
COLOURS = {
    'red': (235, 45, 35),
    'yellow': (255, 196, 0),
    'green': (40, 215, 80),
}


# --- shapes ------------------------------------------------------------------
# A shape is a list of flat quads. Each quad is (corners, normal), with the
# corners in order around the quad. X is right, Y up, Z along the line.

def quad(corners):
    """Quad with an upward or outward normal, wound the way the game expects.

    The game's front faces are clockwise, so the right-hand cross product of
    the first two edges points against the normal.
    """
    a, b, c = corners[:3]
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    size = math.sqrt(sum(k * k for k in n))
    n = [k / size for k in n]
    # All shapes sit around the vertical axis, so "outward" is up or away from it.
    middle = [sum(p[i] for p in corners) / 4 for i in range(3)]
    if n[0] * middle[0] + n[1] * TOP_HEIGHT + n[2] * middle[2] > 0:
        corners = corners[::-1]
    else:
        n = [-k for k in n]
    return corners, tuple(n)


def ring(size, height):
    x, z = size[0] / 2, size[1] / 2
    return [(-x, height, -z), (x, height, -z), (x, height, z), (-x, height, z)]


def ribbon(size):
    return [quad(ring(size, TOP_HEIGHT))]


def strip(base, top):
    low, high = ring(base, 0.0), ring(top, TOP_HEIGHT)
    sides = [quad([low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]]) for i in range(4)]
    return [quad(high)] + sides


# --- Prism3D files -----------------------------------------------------------

def token(name):
    """Prism name token: up to 12 characters packed in base 38."""
    digits = '0123456789abcdefghijklmnopqrstuvwxyz_'
    value = 0
    for c in reversed(name):
        value = value * 38 + digits.index(c) + 1
    return value


def make_pmg(shape):
    """Geometry file, format version 0x15: one part holding one static piece."""
    header_size, part_size, piece_size, stride = 112, 24, 100, 36
    vertices, indices = b'', []
    for corners, normal in shape:
        first = len(vertices) // stride
        for corner, uv in zip(corners, ((0, 0), (1, 0), (1, 1), (0, 1))):
            vertices += struct.pack('<3f3f4B2f', *corner, *normal, 128, 128, 128, 255, *uv)
        indices += [first + k for k in (0, 1, 2, 0, 2, 3)]
    points = [p for corners, _ in shape for p in corners]
    low = [min(p[i] for p in points) for i in range(3)]
    high = [max(p[i] for p in points) for i in range(3)]
    centre = [(l + h) / 2 for l, h in zip(low, high)]
    radius = max(math.dist(centre, p) for p in points)
    bounds = struct.pack('<10f', *centre, radius, *low, *high)

    parts = header_size
    pieces = parts + part_size
    vertex_pool = pieces + piece_size
    index_pool = vertex_pool + len(vertices)
    index_data = struct.pack(f'<{len(indices)}H', *indices)

    header = struct.pack('<B3s', 0x15, b'gmP')
    # pieces, parts, bones, weights per vertex, locators, skeleton hash
    header += struct.pack('<5iQ', 1, 1, 0, 0, 0, 0)
    header += bounds
    # offsets: skeleton, parts, locators, pieces (no skeleton or locators)
    header += struct.pack('<4i', parts, parts, pieces, pieces)
    # offset and size of the string, vertex and index pools
    header += struct.pack('<6i', vertex_pool, 0, vertex_pool, len(vertices),
                          index_pool, len(index_data))
    # name, piece count, first piece, locator count, first locator
    part = struct.pack('<Q4i', token('defaultpart'), 1, 0, 0, 0)
    # indices, vertices, UV mapping (texture 0 -> channel 0), UV channels, material
    piece = struct.pack('<2iI2i', len(indices), len(vertices) // stride, 0xFFFFFFF0, 1, 0)
    piece += bounds
    # stride, then pool offsets: position, normal, UV, colour; the second
    # colour, tangent, bone indices and bone weights are absent
    piece += struct.pack('<9i', stride, vertex_pool, vertex_pool + 12, vertex_pool + 28,
                         vertex_pool + 24, -1, -1, -1, -1)
    piece += struct.pack('<i', index_pool)
    assert (len(header), len(part), len(piece)) == (header_size, part_size, piece_size)
    return header + part + piece + vertices + index_data


def make_pmd(material_path):
    """Model descriptor, version 4: one look, one variant, one material."""
    material = material_path.encode() + b'\0'
    looks = 64
    variants = looks + 8
    part_attributes = variants + 8
    attributes = part_attributes + 8
    attribute_values = attributes + 16
    material_offsets = attribute_values + 4
    materials = material_offsets + 4
    # version, materials, looks, pieces (unused), variants, parts, attributes,
    # bytes of attribute values, bytes of material paths
    data = struct.pack('<9I', 4, 1, 1, 0, 1, 1, 1, 4, len(material))
    data += struct.pack('<7I', looks, variants, part_attributes, attribute_values,
                        attributes, material_offsets, materials)
    data += struct.pack('<2Q', token('default'), token('default'))
    data += struct.pack('<2I', 0, 1)  # the part owns attributes [0, 1)
    data += struct.pack('<Q2I', token('visible'), 0, 0)  # integer, at value offset 0
    data += struct.pack('<I', 1)  # visible
    data += struct.pack('<I', materials)
    assert len(data) == materials
    return data + material


def make_dds(rgb, alpha=255):
    """Uncompressed single-colour 32-bit texture."""
    size = 8
    caps, height, width, pitch, pixel_format = 0x1, 0x2, 0x4, 0x8, 0x1000
    header = b'DDS ' + struct.pack('<7I', 124, caps | height | width | pitch | pixel_format,
                                   size, size, size * 4, 0, 0)
    header += bytes(44)
    header += struct.pack('<8I', 32, 0x41, 0, 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000)
    header += struct.pack('<5I', 0x1000, 0, 0, 0, 0)
    r, g, b = rgb
    return header + bytes([b, g, r, alpha]) * (size * size)


def make_tobj(dds_path):
    """Texture object: a plain 2D texture with linear filtering and clamping."""
    path = dds_path.encode()
    data = struct.pack('<I', 0x70B10A01) + bytes(16)
    data += struct.pack('<I', 1)
    # type 2D; mag and min filter linear, mip filter default; address u, v, w
    data += struct.pack('<H3BB3B', 2, 1, 1, 2, 0, 2, 2, 0)
    data += bytes(4) + b'\x01' + bytes(2)
    assert len(data) == 40
    return data + struct.pack('<Q', len(path)) + path


def srgb_to_linear(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def make_material(rgb, tobj_path, luminance, effect):
    diffuse = ' , '.join(f'{srgb_to_linear(c):.4f}' for c in rgb)
    night, output = luminance
    return f'''effect : "{effect}.rfx" {{
\ttexture : "texture_base" {{
\t\tsource : "{tobj_path}"
\t}}
\tdiffuse : {{ {diffuse} }}
\tspecular : {{ 0.0 , 0.0 , 0.0 }}
\tshininess : 1.0
\treflection : 0.0
\tadditional_ambient : 1.0
\tluminance_output : {output:.1f}
\tluminance_night : {night:.1f}
}}
'''.encode()


VERSION = (ROOT / 'VERSION').read_text().strip()

GAMES = {
    'ats': {'display_name': 'Backing & Lane Prediction - ATS', 'stage': 'mod_stage'},
    'ets2': {'display_name': 'Backing & Lane Prediction - ETS2', 'stage': 'mod_stage_ets2'},
}


def workshop_dir(game):
    return ROOT / 'workshop' / game


def icon_path(game):
    return workshop_dir(game) / 'mod_icon.jpg'  # 276x162 JPEG, supplied by hand


def manifest(game, workshop, with_icon):
    # The Workshop uploader manages display_name and compatible_versions
    # (from the item title and versions.sii); they must not be in the manifest.
    lines = ['SiiNunit', '{', 'mod_package : .package_name {',
             f' package_version: "{VERSION}"']
    if not workshop:
        lines.append(f' display_name: "{GAMES[game]["display_name"]}"')
    lines += [' author: "Telemichus"', ' category[]: "interior"']
    if with_icon:
        lines.append(' icon: "mod_icon.jpg"')
    lines.append(' description_file: "description.txt"')
    if not workshop:
        lines += [' compatible_versions[]: "1.61.*"', ' compatible_versions[]: "1.62.*"']
    lines += ['}', '}', '']
    return '\n'.join(lines).encode()


def description(game):
    name = GAMES[game]['display_name']
    return f'''{name} (v{VERSION})

Backup-camera style guide lines shown on the ground while reversing:
red, yellow and green by distance, visible in every camera and the mirrors.
In a forward gear, a light blue line runs from the front axle along the
path the truck will take, to help with lane position.

Ctrl+Shift+F9 cycles what is shown: forward line only, reverse lines only,
both, nothing. The choice is remembered.

SUBSCRIBING ALONE SHOWS NOTHING. This package contains only the models.
They are drawn by the ats_reverse_overlay.dll plugin, which must be
installed separately: download it from the GitHub releases page linked on
the Workshop page ({name}), exit the game and run
Install.bat.
'''.encode()


def model_files():
    files = {}

    def add_colour(name, rgb, opacity, luminance, effect):
        """Texture and material; returns the material path."""
        path = f'/{MODEL_DIR}/paint_{name}'
        files[f'{path}.dds'[1:]] = make_dds(rgb, round(opacity * 255))
        files[f'{path}.tobj'[1:]] = make_tobj(f'{path}.dds')
        # Materials sit next to the models. /automat/ is reserved for files named
        # by their content hash; the Workshop uploader rejects anything else there.
        files[f'{path}.mat'[1:]] = make_material(rgb, f'{path}.tobj', luminance, effect)
        return f'{path}.mat'

    def add_model(name, material, shape):
        files[f'{MODEL_DIR}/{name}.pmd'] = make_pmd(material)
        files[f'{MODEL_DIR}/{name}.pmg'] = make_pmg(shape)

    for name, rgb in COLOURS.items():
        material = add_colour(name, rgb, 1.0, REVERSE_LUMINANCE, 'eut2.dif.lum')
        add_model(f'line_{name}', material, strip(STRIP_BASE, STRIP_TOP))
        if name in DOT_COLOURS:
            add_model(f'dot_{name}', material, ribbon((DOT_TILE, DOT_TILE)))
    for name, rgb in FORWARD_COLOURS.items():
        material = add_colour(name, rgb, FORWARD_OPACITY, FORWARD_LUMINANCE, 'eut2.dif.lum.over')
        add_model(f'line_{name}', material, ribbon(FORWARD_SIZE))
    return files


def package_files(game, workshop):
    icon = icon_path(game).read_bytes() if icon_path(game).exists() else None
    files = model_files()
    files['manifest.sii'] = manifest(game, workshop, icon is not None)
    files['description.txt'] = description(game)
    if icon is not None:
        files['mod_icon.jpg'] = icon
    return files, icon is not None


def write_tree(root, files):
    import shutil
    if root.exists():
        shutil.rmtree(root)
    for path, data in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


VERSIONS_SII = '''SiiNunit
{
package_version_info : .universal {
 package_name: "universal"
}
}
'''


def build_scs_stage(game):
    # tools/pack_scs.ps1 zips this with .NET's ZipFile (deflate); the game
    # rejects stored zip entries.
    stage = ROOT / 'out' / GAMES[game]['stage']
    files, _ = package_files(game, workshop=False)
    write_tree(stage, files)
    print(f'staged {len(files)} files in {stage}')


def build_workshop(game):
    # Uploader layout: the selected folder may contain only versions.sii and
    # version packages. One universal package serves every game version.
    upload = workshop_dir(game) / 'upload'
    files, has_icon = package_files(game, workshop=True)
    write_tree(upload / 'universal', files)
    (upload / 'versions.sii').write_text(VERSIONS_SII)
    print(f'wrote {upload} ({len(files)} files in universal/)')
    if not has_icon:
        print(f'WARNING: {icon_path(game).relative_to(ROOT)} is missing; the uploader requires a '
              '276x162 JPEG icon. Add it and run this again.')


def main():
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else 'scs'
    game = sys.argv[2] if len(sys.argv) > 2 else 'ats'
    if game not in GAMES:
        sys.exit(f'unknown game {game!r}; use one of {", ".join(GAMES)}')
    if target in ('scs', 'all'):
        build_scs_stage(game)
    if target in ('workshop', 'all'):
        build_workshop(game)


if __name__ == '__main__':
    main()
