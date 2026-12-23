"""Writes the model suite into Tests/suites/DrakesItemShop-Models (run: python gen_models_suite.py).
The bells, the trade counter and the post box: their moving parts move and settle back. Run with -Screenshots Always for pictures."""
import json, os, shutil

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'suites', 'DrakesItemShop-Models')


def H(name, **args):
    return {'do': 'hook', 'name': name, **({'args': args} if args else {})}


def wait(s):
    return {'do': 'wait', 'seconds': s}


def spawn(prefab, dz=3):
    return [{'do': 'spawn', 'prefab': prefab, 'dz': dz, 'dx': 0, 'as': 'it'}, wait(0.8)]


def shot(name, **view):
    return [H('model.view', target='it', **view), wait(0.4), {'do': 'screenshot', 'name': name, 'clean': True}]


def moved(part, label, **limit):
    return {'do': 'check', 'check': 'hook', 'name': 'model.moved', 'args': {'target': 'it', 'part': part}, 'label': label, **limit}


tests = {}


def T(tid, title, steps):
    tests[tid] = {'name': f'{tid} {title}', 'timeout': 90, 'steps': [*steps, H('model.viewOff')], 'asserts': [{'check': 'noErrors', 'source': 'DrakesItemShop'}]}


# yaw 0 looks at the +Z side: the counter's shop side, the post box's public side
T('M-01', 'desk bell', [*spawn('Drake_DeskBell'), *shot('desk-bell', yaw=30, focus=0.06, dist=0.55, pitch=25), moved('bell', 'still', max=0.1)])
T('M-02', 'door bell', [*spawn('Drake_DoorBell'), *shot('door-bell', yaw=125, focus=0.0, dist=1.1, pitch=12), *shot('door-bell-low', yaw=150, focus=0.0, dist=1.0, pitch=-8)])
T('M-03', 'trade counter', [*spawn('Drake_TradeCounter', 6), *shot('counter-customer', yaw=205, focus=0.6, dist=2.3, pitch=22), *shot('counter-shop', yaw=-25, focus=0.6, dist=2.3, pitch=24),
                            moved('gold_drawer', 'cash drawer shut', max=0.1), H('model.view', target='it', yaw=-30, focus=0.95, dist=1.4, pitch=30), H('model.ringTill', target='it'), wait(1.0), {'do': 'screenshot', 'name': 'counter-sale', 'clean': True}, moved('gold_drawer', 'cash drawer out', min=16, max=18),
                            moved('till_flag', 'coin flag up', min=8, max=9), wait(4), moved('gold_drawer', 'cash drawer shut again', max=0.1)])
T('M-04', 'post box', [*spawn('Drake_Mailbox', 6), *shot('post-front', yaw=28, focus=0.95, dist=2.6, pitch=12), *shot('post-back', yaw=205, focus=0.95, dist=2.6, pitch=12), *shot('post-close', yaw=25, focus=1.35, dist=1.5, pitch=15),
                       H('model.mailFlap', target='it', open=True), wait(1), moved('Flap', 'flap open', min=60), *shot('post-flap', yaw=25, focus=1.35, dist=1.2, pitch=10), H('model.mailFlap', target='it', open=False), wait(1), moved('Flap', 'flap shut', max=0.1)])

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
for tid, t in tests.items():
    json.dump(t, open(os.path.join(OUT, tid + '.json'), 'w'), indent=2)
json.dump({'name': 'DrakesItemShop-Models', 'description': 'Bells, trade counter and post box: moving parts and pictures.', 'requireMods': [{'guid': 'com.drakemods.itemshop', 'minVersion': '0.4.0'}],
           'setup': {'timeOfDay': 0.5, 'freezeTime': 1, 'god': 1, 'hideUnlockPopups': 1}, 'resetBetweenTests': True}, open(os.path.join(OUT, 'suite.json'), 'w'), indent=2)
