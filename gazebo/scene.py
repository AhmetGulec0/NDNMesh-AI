"""Static NDN workbench geometry and named Gazebo overlay models."""

from pathlib import Path
import math
import xml.etree.ElementTree as ET

WORLD = 'ndnmesh_bench'
WORLD_FILE = Path(__file__).with_name('ndnmesh.sdf')
PARTITION = 'ndnmesh_gazebo_bench_v1'
NODES = {'A': (-1.16, .06), 'B': (-.63, .57), 'C': (-.63, -.47),
         'D': (.14, .06), 'E': (1.02, .06)}
EDGES = ('AB', 'AC', 'BD', 'CD', 'DE')
HIDDEN = -.28
NODE_Z = .083
EDGE_Z = .025
PULSE_Z = .091
LETTER_Z = .042
PULSES = 24
PANEL = {'src': (.02, -.77), 'dst': (.36, -.77)}
GLYPHS = {
    'A': ('010','101','111','101','101'), 'B': ('110','101','110','101','110'),
    'C': ('111','100','100','100','111'), 'D': ('110','101','101','101','110'),
    'E': ('111','100','110','100','111'), 'F': ('111','100','110','100','100'),
    'I': ('111','010','010','010','111'), 'L': ('100','100','100','100','111'),
    'M': ('101','111','111','101','101'), '>': ('100','010','001','010','100'),
}
PALETTE = {'up': '.02 .82 .14 1', 'down': '.92 .06 .12 1', 'data': '1 .80 .21 1',
           'interest': '.24 .84 1 1', 'model': '.78 .53 1 1'}


def child(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, tag, attrs)
    if text is not None:
        el.text = str(text)
    return el


def model(world, name, xyz, yaw=0):
    el = child(world, 'model', name=name)
    child(el, 'static', 'true')
    child(el, 'pose', f'{xyz[0]} {xyz[1]} {xyz[2]} 0 0 {yaw}')
    return child(el, 'link', name='body')


def visual(link, name, xyz, size, color, *, ball=False, glow=False):
    el = child(link, 'visual', name=name)
    child(el, 'pose', f'{xyz[0]} {xyz[1]} {xyz[2]} 0 0 0')
    geometry = child(el, 'geometry')
    if ball:
        child(child(geometry, 'sphere'), 'radius', size)
    else:
        child(child(geometry, 'box'), 'size', ' '.join(map(str, size)))
    material = child(el, 'material')
    child(material, 'ambient', color)
    child(material, 'diffuse', color)
    if glow:
        child(material, 'emissive', color)


def word(link, text, xyz, pitch, color):
    x, y, z = xyz
    for i, letter in enumerate(text):
        for row, pixels in enumerate(GLYPHS[letter]):
            for col, pixel in enumerate(pixels):
                if pixel == '1':
                    visual(link, f'g_{i}_{row}_{col}', (x+(i*4+col)*pitch, y-row*pitch, z),
                           (pitch*.85, pitch*.85, .005), color, glow=True)


def edge_pose(edge):
    x1, y1 = NODES[edge[0]]
    x2, y2 = NODES[edge[1]]
    return (x1+x2)/2, (y1+y2)/2, math.atan2(y2-y1, x2-x1), math.hypot(x2-x1, y2-y1)


def generate():
    sdf = ET.Element('sdf', version='1.9')
    world = child(sdf, 'world', name=WORLD)
    for system, cls in [('physics', 'Physics'), ('user-commands', 'UserCommands'),
                        ('scene-broadcaster', 'SceneBroadcaster')]:
        child(world, 'plugin', filename=f'gz-sim-{system}-system', name=f'gz::sim::systems::{cls}')
    scene = child(world, 'scene')
    child(scene, 'ambient', '.72 .76 .82 1')
    child(scene, 'background', '.10 .13 .17 1')
    child(scene, 'shadows', 'false')
    child(scene, 'grid', 'false')
    light = child(world, 'light', name='desk_light', type='directional')
    child(light, 'diffuse', '.85 .93 1 1')
    child(light, 'direction', '.2 .2 -1')
    gui = child(world, 'gui')
    camera = child(gui, 'plugin', name='NDNMesh AI', filename='MinimalScene')
    child(camera, 'engine', 'ogre2')
    child(camera, 'scene', 'scene')
    child(camera, 'camera_pose', '0 -1.13 2.60 0 1.13 1.5707963')
    for plugin, name in [('MinimalScene', 'NDNMesh AI'), ('GzSceneManager', 'Scene Manager'),
                         ('InteractiveViewControl', 'View Control')]:
        element = camera if plugin == 'MinimalScene' else child(gui, 'plugin', filename=plugin, name=name)
        properties = child(element, 'gz-gui')
        child(properties, 'property', 'false', key='showTitleBar', type='bool')
        if plugin != 'MinimalScene':
            child(properties, 'property', '0', key='width', type='double')
            child(properties, 'property', '0', key='height', type='double')
    table = model(world, 'ndn_workbench', (0, 0, -.04))
    visual(table, 'surface', (0, 0, 0), (2.98, 1.93, .08), '.13 .18 .25 1')
    for name, (x, y) in NODES.items():
        board = model(world, f'Pico_2_W_{name}', (x, y, .028))
        visual(board, 'pcb', (0, 0, 0), (.33, .21, .047), '.05 .35 .28 1')
        word(board, name, (-.041, .060, .028), .032, '.94 .99 1 1')
        for side in (-1, 1):
            for i in range(7):
                visual(board, f'pin_{side}_{i}', (-.132+i*.044, side*.083, .028),
                       (.015, .015, .009), '.83 .63 .25 1')
        for key in ('up', 'down'):
            # The demo starts with five running nodes. Put the green lamps in
            # the initial GUI scene so they do not rely on an early pose update.
            z = NODE_Z if key == 'up' else HIDDEN
            lamp = model(world, f'node_{name}_{key}', (x+.123, y-.049, z))
            visual(lamp, 'lamp', (0, 0, 0), .044, PALETTE[key], ball=True, glow=True)
    for edge in EDGES:
        x, y, yaw, length = edge_pose(edge)
        base = model(world, f'link_{edge}', (x, y, .011), yaw)
        visual(base, 'trace', (0, 0, 0), (length, .022, .012), '.25 .31 .37 1')
        for key, color in [('active', '.34 .50 .62 1'), ('interest', PALETTE['interest']),
                           ('data', PALETTE['data']), ('model', PALETTE['model'])]:
            layer = model(world, f'edge_{edge}_{key}', (x, y, HIDDEN), yaw)
            visual(layer, 'trace', (0, 0, 0), (length- .15, .026, .010), color, glow=True)
    for key in ('interest', 'data'):
        for i in range(PULSES):
            packet = model(world, f'{key}_{i}', (0, 0, HIDDEN))
            visual(packet, 'packet', (0, 0, 0), .045, PALETTE[key], ball=True, glow=True)
    display = model(world, 'LLM_and_packet_legend', (0, 0, 0))
    visual(display, 'llm_screen', (0, -.763, .016), (1.02, .23, .031), '.046 .059 .10 1')
    word(display, 'LLM', (-.43, -.71, LETTER_Z), .027, PALETTE['model'])
    for index, (tag, key, x) in enumerate([('I','interest', -.83), ('D','data', .77)]):
        marker = model(world, f'{key}_legend', (x, -.77, .043))
        visual(marker, 'legend', (-.07, 0, 0), .025, PALETTE[key], ball=True, glow=True)
        word(marker, tag, (-.018, .05, 0), .022, PALETTE[key])
    arrow = model(world, 'LLM_arrow', (.18, -.77, .043))
    word(arrow, '>', (-.027, .05, 0), .023, PALETTE['model'])
    for slot, (x, y) in PANEL.items():
        for value in NODES if slot == 'src' else 'ABCDEF':
            glyph = model(world, f'model_{slot}_{value}', (x, y, HIDDEN))
            word(glyph, value, (-.030, .052, 0), .026, PALETTE['model'])
    ET.indent(sdf, space='  ')
    ET.ElementTree(sdf).write(WORLD_FILE, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    generate()
