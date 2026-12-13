"""Project the existing dashboard's real UDP events into Gazebo Transport."""

from collections import deque
import fcntl
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

from scene import EDGES, EDGE_Z, HIDDEN, LETTER_Z, NODES, NODE_Z, PANEL, PARTITION, PULSE_Z, PULSES, WORLD, WORLD_FILE, edge_pose

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/gazebo'
API = 'http://127.0.0.1:8765/api'
os.environ['GZ_PARTITION'] = PARTITION


def api(path, body=None, timeout=2):
    data = json.dumps(body).encode() if body is not None else None
    request = Request(API + path, data=data, headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=timeout) as response:
        return json.load(response)


def write_state(path, data):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)


class Transport:
    def __init__(self):
        from gz.msgs10.boolean_pb2 import Boolean
        from gz.msgs10.pose_v_pb2 import Pose_V
        from gz.transport13 import Node

        self.boolean = Boolean
        self.pose_vector = Pose_V
        self.node = Node()
        self.positions = {}
        if not self.node.subscribe(Pose_V, f'/world/{WORLD}/pose/info', self.observe):
            raise RuntimeError('Could not subscribe to Gazebo poses')

    def observe(self, message):
        self.positions.update({pose.name: (pose.position.x, pose.position.y, pose.position.z)
                               for pose in message.pose})

    def write(self, poses):
        request = self.pose_vector()
        for name, (x, y, z, yaw) in poses.items():
            pose = request.pose.add(name=name)
            pose.position.x, pose.position.y, pose.position.z = x, y, z
            pose.orientation.w, pose.orientation.z = math.cos(yaw/2), math.sin(yaw/2)
        ok, reply = self.node.request(f'/world/{WORLD}/set_pose_vector', request,
                                      self.pose_vector, self.boolean, 1300)
        if not ok or not reply.data:
            raise RuntimeError('Gazebo set_pose_vector did not acknowledge the update')

    def matches(self, name, pose):
        position = self.positions.get(name)
        return position is not None and all(abs(a-b) < .002 for a, b in zip(position, pose[:3]))


class Projection:
    def __init__(self, transport):
        self.transport = transport
        self.previous = {}
        self.cursor = None
        self.generation = None
        self.pulses = {}
        self.pulse_counter = {'interest': 0, 'data': 0}
        self.displayed_ids = deque(maxlen=256)
        self.model = None
        self.last_edges = {}
        self.last_snapshot = 0.0
        self.startup_refresh_at = time.monotonic() + 3.0

    def model_selection(self, event):
        if not event or event.get('node') not in NODES:
            return None
        decision = event.get('model_output')
        if not isinstance(decision, int) or not 0 <= decision <= 5:
            return None
        return {'id': event['id'], 'node': event['node'], 'target': 'ABCDEF'[decision],
                'model_output': decision, 'model_prompt': event.get('model_prompt'),
                'inference_us': event.get('inference_us')}

    def consume(self, data, now):
        if self.generation != data['generation'] or (self.cursor is not None and data['cursor'] < self.cursor):
            self.generation = data['generation']
            self.pulses.clear()
            self.last_edges.clear()
            self.displayed_ids.clear()
            self.model = None
        if self.cursor is None:
            self.model = self.model_selection(data.get('model'))
            self.cursor = data['cursor']
            return
        for event in sorted(data['events'], key=lambda row: (row['time_ms'], row['id'])):
            if event['action'] == 'MODEL':
                self.model = self.model_selection(event)
            if event['action'] != 'WIRE_TX' or event.get('kind') not in ('Interest', 'Data'):
                continue
            face = event.get('face', -1)
            if event['node'] not in NODES or not 0 <= face < 5:
                continue
            receiver = 'ABCDE'[face]
            edge = ''.join(sorted((event['node'], receiver)))
            if edge not in EDGES:
                continue
            kind = event['kind'].lower()
            index = self.pulse_counter[kind] % PULSES
            self.pulse_counter[kind] += 1
            # The visible travel time is illustrative. Events and direction are real.
            when = now + max(0, event['time_ms'] - (data['now_ms']-120)) / 1000
            self.pulses[f'{kind}_{index}'] = (event['id'], event['node'], receiver, when)
            self.last_edges[edge] = (kind, now)
        self.cursor = data['cursor']

    def frame(self, data):
        now = time.monotonic()
        self.consume(data, now)
        alive = {name: bool(data['nodes'][name]['alive']) for name in NODES}
        refresh = self.startup_refresh_at is not None and now >= self.startup_refresh_at
        # The GUI can miss the first static pose change while it loads the scene.
        # Force a second visible pose change, then restore the normal Z on the next frame.
        refresh_height = .008 if refresh else 0.0
        if refresh:
            self.startup_refresh_at = None
        poses = {}
        for name, (x, y) in NODES.items():
            for key, active in [('up', alive[name]), ('down', not alive[name])]:
                z = NODE_Z if active else HIDDEN
                poses[f'node_{name}_{key}'] = (x+.123, y-.049, z + refresh_height, 0)
        decision_edge = ''.join(sorted((self.model['node'], self.model['target']))) if self.model else ''
        for edge in EDGES:
            x, y, yaw, _ = edge_pose(edge)
            active = all(alive[n] for n in edge)
            latest, stamp = self.last_edges.get(edge, ('', 0))
            layer = latest if active and now-stamp < 7.0 else 'active' if active else ''
            for key in ('active', 'interest', 'data', 'model'):
                visible = key == layer or (key == 'model' and edge == decision_edge and active and layer == 'active')
                z = EDGE_Z + (.008 if key == 'model' else 0) if visible else HIDDEN
                poses[f'edge_{edge}_{key}'] = (x, y, z + refresh_height, yaw)
        for slot, (x, y) in PANEL.items():
            value = (self.model['node' if slot == 'src' else 'target'] if self.model else None)
            for letter in NODES if slot == 'src' else 'ABCDEF':
                poses[f'model_{slot}_{letter}'] = (x, y, LETTER_Z if letter == value else HIDDEN, 0)
        for kind in ('interest', 'data'):
            for i in range(PULSES):
                name = f'{kind}_{i}'
                poses[name] = (0, 0, HIDDEN, 0)
                pulse = self.pulses.get(name)
                if pulse is None:
                    continue
                event_id, source, receiver, when = pulse
                progress = (now - when) / .85
                if progress > 1:
                    del self.pulses[name]
                elif progress >= 0:
                    x1, y1 = NODES[source]
                    x2, y2 = NODES[receiver]
                    poses[name] = (x1 + (x2-x1)*progress, y1 + (y2-y1)*progress, PULSE_Z, 0)
                    if event_id not in self.displayed_ids and self.transport.positions.get(name, (0, 0, HIDDEN))[2] > 0:
                        self.displayed_ids.append(event_id)
        changed = {name: pose for name, pose in poses.items() if self.previous.get(name) != pose}
        if changed:
            self.transport.write(changed)
        self.previous = poses
        if now-self.last_snapshot >= .18:
            observed_nodes = {node: next((color for color in ('up', 'down')
                              if self.transport.positions.get(f'node_{node}_{color}', (0, 0, HIDDEN))[2] > 0), None)
                              for node in NODES}
            observed_model = None
            if self.model and all(self.transport.matches(name, poses[name]) for name in poses if name.startswith('model_')):
                observed_model = self.model
            write_state(OUT/'live.json', {'updated_at': time.time(), 'nodes': observed_nodes,
                         'model': observed_model, 'packet_event_ids': list(self.displayed_ids),
                         'cursor': self.cursor, 'udp_totals': data['totals'], 'simulation': 'host UDP visualization'})
            self.last_snapshot = now


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, stop)

    with (OUT/'bridge.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        dashboard = None
        gz = None
        try:
            try:
                api('/state')
            except URLError:
                with (OUT/'dashboard.log').open('a') as log:
                    dashboard = subprocess.Popen(['python3', str(ROOT/'phase3/dashboard/server.py')],
                                                 stdout=log, stderr=subprocess.STDOUT)
            with (OUT/'gazebo.log').open('w') as log:
                gz = subprocess.Popen(['gz', 'sim', '-r', '-v', '3', str(WORLD_FILE)],
                                      stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            transport = Transport()
            deadline = time.monotonic() + 25
            while not stopping and time.monotonic() < deadline:
                if gz.poll() is not None:
                    raise RuntimeError('Gazebo GUI closed before startup')
                if 'Pico_2_W_A' in transport.positions:
                    break
                time.sleep(.1)
            else:
                if stopping:
                    return
                raise RuntimeError('Gazebo scene poses did not arrive')
            projection = Projection(transport)
            while not stopping and gz.poll() is None:
                try:
                    data = api(f'/state?after={projection.cursor or 0}')
                except URLError:
                    if dashboard and dashboard.poll() is not None:
                        break
                    time.sleep(.15)
                    continue
                projection.frame(data)
                time.sleep(.065)
        finally:
            if gz is not None and gz.poll() is None:
                os.killpg(gz.pid, signal.SIGTERM)
                try:
                    gz.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(gz.pid, signal.SIGKILL)
                    gz.wait()
            if dashboard is not None and dashboard.poll() is None:
                dashboard.terminate()
                dashboard.wait(timeout=8)


if __name__ == '__main__':
    main()
