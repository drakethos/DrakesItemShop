"""Writes the apron suite into Tests/suites/DrakesItemShop-Apron (run: python gen_apron_suite.py).
The aprons are worn meshes the game attaches itself: these check they get on the body's own bones, are cut for both bodies, are let
out over armour, and leave screenshots (run with -Screenshots Always) to look at."""
import json, os, shutil

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'suites', 'DrakesItemShop-Apron')


def H(name, **args):
    return {'do': 'hook', 'name': name, **({'args': args} if args else {})}


def check(name, label, expect):
    return {'do': 'check', 'check': 'hook', 'name': name, 'label': label, 'expect': expect}


def wear(prefab):
    return [{'do': 'give', 'prefab': prefab, 'equip': True}, {'do': 'wait', 'seconds': 1.2}]


VIEWS = {'front': (0, 1.0, 2.4), '3q': (40, 1.0, 2.4), 'side': (90, 1.0, 2.4), 'back': (180, 1.0, 2.4), 'close': (20, 1.15, 1.6), 'nape': (160, 1.4, 1.3)}


def shots(tag, *views):
    out = []
    for v in views:
        yaw, focus, dist = VIEWS[v]
        out += [H('model.view', yaw=yaw, focus=focus, dist=dist), {'do': 'wait', 'seconds': 0.4}, {'do': 'screenshot', 'name': f'{tag}-{v}', 'clean': True}]
    return out


tests = {}


def T(tid, title, steps):
    tests[tid] = {'name': f'{tid} {title}', 'timeout': 180, 'steps': [*steps, H('model.viewOff')],
                  'asserts': [{'check': 'noErrors', 'source': 'DrakesItemShop'}]}


WORN = check('apron.worn', "on the body's own bones", True)
T('AP-01', 'worn like clothing, both bodies', [
    *wear('Drake_ShopApron'), WORN, check('apron.female', 'cut for the first body', False), check('apron.layersUnder', 'nothing underneath', 0),
    *shots('shop', 'front', '3q', 'side', 'back', 'close', 'nape'),
    H('apron.body', model=1), {'do': 'wait', 'seconds': 1.2}, WORN, check('apron.female', 'recut for the second body', True),
    *shots('shop-f', 'front', '3q', 'side', 'back'), H('apron.body', model=0)])
T('AP-02', 'let out over armour', [
    *wear('ArmorIronChest'), *wear('ArmorIronLegs'), *wear('Drake_ShopApron'), WORN, check('apron.layersUnder', 'two pieces of armour underneath', 2),
    H('apron.letOut'), *shots('iron', 'front', '3q', 'side', 'back'),
    *wear('ArmorPaddedCuirass'), *wear('ArmorPaddedGreaves'), *wear('Drake_ShopApronRed'), WORN,
    H('apron.letOut'), *shots('padded', 'front', '3q', 'side', 'back')])
T('AP-03', 'follows the body', [
    *wear('Drake_ShopApron'), WORN,
    {'do': 'hook', 'name': 'apron.emote', 'args': {'name': 'sit'}}, {'do': 'wait', 'seconds': 3}, check('apron.sitting', 'really sitting', True), *shots('sit', '3q', 'side'),
    H('apron.emote'), {'do': 'wait', 'seconds': 2.5}, H('apron.crouch', on=True), {'do': 'wait', 'seconds': 1.5}, *shots('crouch', '3q', 'side'), H('apron.crouch', on=False), {'do': 'wait', 'seconds': 1},
    {'do': 'hook', 'name': 'apron.emote', 'args': {'name': 'dance'}}, {'do': 'wait', 'seconds': 2}, *shots('dance', '3q', 'front'), H('apron.emote')])
T('AP-04', 'every style', [s for p in ('Black', 'Green', 'Red', 'Cafe', 'Merchant') for s in (*wear('Drake_ShopApron' + p), WORN, *shots(p.lower(), '3q', 'back'))])

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
for tid, t in tests.items():
    json.dump(t, open(os.path.join(OUT, tid + '.json'), 'w'), indent=2)
json.dump({'name': 'DrakesItemShop-Apron', 'description': 'The aprons as worn clothing: bones, both bodies, over armour, moving, every style.',
           'requireMods': [{'guid': 'com.drakemods.itemshop', 'minVersion': '0.4.0'}],
           'setup': {'timeOfDay': 0.5, 'freezeTime': 1, 'god': 1, 'hideUnlockPopups': 1}, 'resetBetweenTests': True},
          open(os.path.join(OUT, 'suite.json'), 'w'), indent=2)
