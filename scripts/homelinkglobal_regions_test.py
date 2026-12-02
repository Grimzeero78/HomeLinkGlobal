#!/usr/bin/env python3
"""HuntIn Global — regions/counties feature test (schema v7).
Covers: register country field, listing region field, region search filter
(region OR town match), region chips data availability, /me country update.
Run: python3 scripts/homelinkglobal_regions_test.py   (needs wrangler dev on :8788)
"""
import json, urllib.request, urllib.error, base64, sys, time

BASE = 'http://127.0.0.1:8788/api'
PASS = 0
FAIL = 0

def req(method, path, body=None, token=None):
    r = urllib.request.Request(BASE + path, method=method)
    r.add_header('Content-Type', 'application/json')
    if token: r.add_header('Authorization', 'Bearer ' + token)
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(r, data) as res:
            return json.loads(res.read().decode())
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read().decode())
        except Exception: return {'ok': False, 'error': 'http ' + str(e.code)}

def check(name, cond, extra=''):
    global PASS, FAIL
    if cond: PASS += 1; print(f'  PASS  {name}')
    else: FAIL += 1; print(f'  FAIL  {name} {extra}')

PNG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='
photos = [PNG, PNG, PNG]
ts = int(time.time())

print('== register: landlord with country ==')
r = req('POST', '/register', {'role': 'LANDLORD', 'name': 'Region Tester', 'phone': '+254700000001',
    'username': f'regland{ts}', 'password': 'FastLion7x', 'confirm': 'FastLion7x', 'hint': 'lion', 'country': 'Kenya'})
check('register ok', r.get('ok'), r)
check('user.country == Kenya', r.get('user', {}).get('country') == 'Kenya', r)
ltok = r.get('token')

print('== create listings in different regions ==')
l1 = req('POST', '/listings', {'token': ''} if False else {
    'title': 'Bedsitter Kilimani Nairobi', 'ptype': 'Bedsitter', 'units': 4, 'rent': 12000,
    'country': 'Kenya', 'region': 'Nairobi', 'town': 'Nairobi', 'area': 'Kilimani', 'photos': photos}, ltok)
check('listing 1 (Nairobi region) created', l1.get('ok'), l1)
l2 = req('POST', '/listings', {
    'title': 'Apartment Nyali Mombasa', 'ptype': '1 Bedroom', 'units': 2, 'rent': 22000,
    'country': 'Kenya', 'region': 'Mombasa', 'town': 'Mombasa', 'area': 'Nyali', 'photos': photos}, ltok)
check('listing 2 (Mombasa region) created', l2.get('ok'), l2)

print('== second landlord (free quota is per landlord) ==')
r2 = req('POST', '/register', {'role': 'LANDLORD', 'name': 'Region Tester B', 'phone': '+254700000002',
    'username': f'reglandb{ts}', 'password': 'FastLion7x', 'confirm': 'FastLion7x', 'hint': 'lion two', 'country': ''})
check('landlord B registered', r2.get('ok'), r2)
ltok2 = r2.get('token')
l3 = req('POST', '/listings', {
    'title': 'Legacy row no region tag', 'ptype': 'Single Room', 'units': 1, 'rent': 6500,
    'country': 'Kenya', 'region': '', 'town': 'Nairobi', 'area': 'Ngara', 'photos': photos}, ltok2)
check('listing 3 (legacy, no region) created', l3.get('ok'), l3)
l4 = req('POST', '/listings', {
    'title': 'Kajiado Ngong plot room', 'ptype': 'Single Room', 'units': 1, 'rent': 7000,
    'country': 'Kenya', 'region': 'Kajiado', 'town': 'Ngong', 'area': 'Ngong', 'photos': photos}, ltok2)
check('listing 4 (Kajiado region) created', l4.get('ok'), l4)

print('== region search: Nairobi ==')
r = req('GET', '/listings?country=Kenya&region=Nairobi&limit=100')
ids = [i['id'] for i in r.get('items', [])]
check('region=Nairobi finds tagged listing', l1.get('id') in ids, ids)
check('region=Nairobi finds legacy town=Nairobi row (OR match)', l3.get('id') in ids, ids)
check('region=Nairobi hides Mombasa row', l2.get('id') not in ids)
check('region=Nairobi hides Kajiado row', l4.get('id') not in ids)

print('== region search: Mombasa ==')
r = req('GET', '/listings?country=Kenya&region=Mombasa&limit=100')
ids = [i['id'] for i in r.get('items', [])]
check('region=Mombasa finds its row', l2.get('id') in ids, ids)
check('region=Mombasa hides Nairobi row', l1.get('id') not in ids)
check('card carries region field', all('region' in i for i in r.get('items', [])))

print('== country search unaffected ==')
r = req('GET', '/listings?country=Kenya&limit=100')
ids = [i['id'] for i in r.get('items', [])]
check('country=Kenya sees all four', all(x in ids for x in [l1.get('id'), l2.get('id'), l3.get('id'), l4.get('id')]), ids)

print('== me PUT: update country ==')
r = req('PUT', '/me', {'name': 'Region Tester', 'phone': '+254700000001', 'country': 'Uganda'}, ltok)
check('me country -> Uganda', r.get('user', {}).get('country') == 'Uganda', r)
r = req('GET', '/me', token=ltok)
check('me GET keeps country', r.get('user', {}).get('country') == 'Uganda', r)

print('== register without country (legacy client) ==')
r = req('POST', '/register', {'role': 'SEEKER', 'name': 'No Country', 'phone': '',
    'username': f'regseek{ts}', 'password': 'FastLion7x', 'confirm': 'FastLion7x', 'hint': 'none'})
check('register ok without country', r.get('ok'), r)
check('country stored empty', r.get('user', {}).get('country') == '', r)

print(f'\n{PASS} PASS / {FAIL} FAIL')
sys.exit(1 if FAIL else 0)
