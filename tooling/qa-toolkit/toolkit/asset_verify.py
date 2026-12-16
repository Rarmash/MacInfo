"""Offline v0.7.2 release integrity and scoped format checks (not runtime QA)."""
from binascii import crc_hqx
import hashlib
from pathlib import Path
import plistlib
import re
import stat
import struct
import unicodedata
import zipfile

MANIFEST = 'SHA256SUMS.txt'
PIN = '2d76c726c37190215d6dce5387ae023a886e91a58b1ecb1fa4ca600e4c172d9f'
PREFIX = 'MacInfo-0.7.2-'
PROFILES = {
    'legacy-cheetah': {18}, 'legacy-puma': {18}, 'legacy-jaguar': {18},
    'legacy-panther': {18}, 'legacy-tiger': {18, 7},
    'legacy-leopard': {18, 0x1000012, 7, 0x1000007},
    'legacy-snow-leopard': {7, 0x1000007}, 'legacy-lion': {0x1000007},
    'legacy-intel': {0x1000007}, 'big-sur': {0x1000007, 0x100000c},
    'modern': {0x1000007, 0x100000c},
}
CLASSIC = ('early-68k', '68k', 'ppc', 'fat')
NAMES = ({'INSTALL.txt', 'LICENSE'} |
         {PREFIX+'build26-'+x+'.zip' for x in PROFILES if x != 'modern'} |
         {PREFIX+'modern-universal.zip', PREFIX+'build26-universal.zip',
          PREFIX+'classic-early-68k-400k.dsk', PREFIX+'classic-fat-800k.dsk'} |
         {PREFIX+'classic-'+x+'.zip' for x in CLASSIC})
LIMIT = 128 * 1024 * 1024


def require(condition):
    if not condition:
        raise ValueError('invalid structure')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def manifest(text):
    result = {}
    for line in text.splitlines():
        m = re.fullmatch(r'([a-f0-9]{64}) [ *]([A-Za-z0-9.-]+)', line)
        require(m is not None)
        checksum, name = m.groups()
        require(name not in result)
        result[name] = checksum
    require(result.keys() == NAMES)
    return result


def mach_cpus(data):
    def thin(d):
        modes = {b'\xfe\xed\xfa\xce': ('>', 28), b'\xce\xfa\xed\xfe': ('<', 28),
                 b'\xfe\xed\xfa\xcf': ('>', 32), b'\xcf\xfa\xed\xfe': ('<', 32)}
        require(d[:4] in modes)
        endian, size = modes[d[:4]]
        cpu, sub, typ, ncmd, cmdsize = struct.unpack_from(endian+'5I', d, 4)
        require(typ == 2 and ncmd > 0 and ncmd <= cmdsize // 8 and size + cmdsize <= len(d))
        off = size
        for _ in range(ncmd):
            _, n = struct.unpack_from(endian+'2I', d, off)
            require(n >= 8 and n % 4 == 0 and off+n <= size+cmdsize)
            off += n
        require(off == size+cmdsize)
        return cpu, sub

    if data[:4] != b'\xca\xfe\xba\xbe':
        return {thin(data)[0]}
    n, = struct.unpack_from('>I', data, 4)
    require(0 < n <= 16 and len(data) >= 8+20*n)
    cpus, spans = set(), []
    for i in range(n):
        cpu, sub, off, length, align = struct.unpack_from('>5I', data, 8+20*i)
        require(align <= 30 and off % (1 << align) == 0 and off >= 8+20*n
                and length >= 28 and off+length <= len(data) and cpu not in cpus)
        require(all(off+length <= lo or off >= hi for lo, hi in spans))
        require(thin(data[off:off+length]) == (cpu, sub))
        spans.append((off, off+length))
        cpus.add(cpu)
    return cpus


def macbinary(data):
    require(len(data) >= 128 and data[0] == 0 and 1 <= data[1] <= 63
            and data[65:69] == b'APPL' and data[74] == 0 and data[82] == 0)
    df, rf = struct.unpack_from('>II', data, 83)
    require(rf > 0 and crc_hqx(data[:124], 0) == int.from_bytes(data[124:126], 'big'))
    pad = lambda n: (n+127) & ~127
    start = 128 + pad(df)
    require(len(data) == start + pad(rf))
    ro, mo, rl, ml = struct.unpack_from('>4I', data, start)
    require(rf >= 16 and ro >= 16 and mo >= 16 and ml >= 28
            and ro+rl <= rf and mo+ml <= rf and (ro+rl <= mo or mo+ml <= ro))


def disk(name, data):
    if name.endswith('-400k.dsk'):
        require(len(data) == 409600 and data[1024:1026] == b'\xd2\xd7')
    else:
        require(name.endswith('-800k.dsk') and len(data) == 819200
                and data[1024:1026] == b'BD')


def validate_zip(path, name):
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        require(len(infos) <= 8192 and sum(x.file_size for x in infos) <= LIMIT)
        seen = set()
        for i in infos:
            raw = i.orig_filename
            require(bool(raw.rstrip('/')) and '\\' not in raw and ':' not in raw
                    and not any(ord(c) < 32 or ord(c) == 127 for c in raw)
                    and all(p not in ('', '.', '..') for p in raw.rstrip('/').split('/'))
                    and not raw.endswith('//'))
            key = unicodedata.normalize('NFC', raw.rstrip('/')).casefold()
            require(key not in seen and not i.flag_bits & 1)
            seen.add(key)
            mode = stat.S_IFMT(i.external_attr >> 16)
            require(mode in (0, stat.S_IFDIR if i.is_dir() else stat.S_IFREG))
        require(z.testzip() is None)
        names = {i.filename for i in infos}
        checks = ['ZIP paths and CRC']
        if '-classic-' in name:
            mb = [n for n in names if n.lower().endswith(('.bin', '.macbin'))]
            require(bool(mb))
            for n in mb:
                macbinary(z.read(n))
            checks.append('MacBinary fork layout/resource map/header CRC')
            dsks = [n for n in names if n.lower().endswith('.dsk')]
            for n in dsks:
                disk(n, z.read(n))
            if dsks:
                checks.append('disk size and MFS/HFS signature')
        else:
            p = 'modern' if name.endswith('-modern-universal.zip') else name.removeprefix(PREFIX+'build26-').removesuffix('.zip')
            # Only the main App bundle, not dSYM or AppleDouble metadata.
            outer = [n for n in sorted(names) if n.endswith('MacInfo.app/Contents/Info.plist')
                     and not n.startswith('__MACOSX/') and '/Helpers/' not in n]
            require(len(outer) == 1)
            expected = dict(PROFILES) if p == 'universal' else {}
            expected[p] = set.union(*PROFILES.values()) if p == 'universal' else PROFILES[p]
            root = outer[0].removesuffix('Info.plist')
            for profile, cpus in expected.items():
                folder = root if profile == p else root+'Helpers/'+profile+'.app/Contents/'
                plist = plistlib.loads(z.read(folder+'Info.plist'))
                require(plist['CFBundleShortVersionString'] == '0.7.2'
                        and str(plist['CFBundleVersion']) == '26'
                        and plist['CFBundleExecutable'] == 'MacInfo')
                require(mach_cpus(z.read(folder+'MacOS/MacInfo')) == cpus)
            checks.append('Info.plist versions and Mach-O executable CPU slices')
        return checks


def verify_assets(directory: Path) -> dict:
    """Return sanitized deterministic statuses. Unknown extra files are ignored."""
    root = Path(directory)
    items = []

    def add(name, status, checks=(), detail=None):
        items.append({'name': name, 'status': status, 'checks': list(checks),
                      **({'detail': detail} if detail else {})})

    trusted = None
    manifests = root / MANIFEST
    try:
        if manifests.is_symlink() or not manifests.is_file():
            add(MANIFEST, 'blocked', detail='missing or not a regular file')
        else:
            require(manifests.stat().st_size <= 8192)
            raw = manifests.read_bytes()
            require(hashlib.sha256(raw).hexdigest() == PIN)
            trusted = manifest(raw.decode('ascii'))
            add(MANIFEST, 'passed', ['pinned SHA-256', 'exact 20-file inventory'])
    except (OSError, ValueError):
        add(MANIFEST, 'failed', detail='unreadable manifest or pinned digest/inventory mismatch')
    for name in sorted(NAMES):
        path = root / name
        checks = []
        try:
            if path.is_symlink() or not path.is_file():
                add(name, 'blocked', detail='missing or not a regular file')
                continue
            if trusted is None:
                add(name, 'blocked', detail='no trusted manifest')
                continue
            require(path.stat().st_size <= LIMIT)
            require(digest(path) == trusted[name])
            checks.append('SHA-256')
            if name.endswith('.zip'):
                checks.extend(validate_zip(path, name))
            elif name.endswith('.dsk'):
                disk(name, path.read_bytes())
                checks.append('disk size and MFS/HFS signature')
            else:
                data = path.read_bytes().decode('utf-8')
                require(data.strip() and '\0' not in data)
                checks.append('nonempty UTF-8 text')
            add(name, 'passed', checks)
        except (OSError, ValueError, EOFError, KeyError, TypeError, struct.error,
                zipfile.BadZipFile, RuntimeError, NotImplementedError):
            add(name, 'failed', checks, 'unreadable or invalid contents' if checks else 'unreadable or SHA-256 mismatch')
    statuses = {i['status'] for i in items}
    return {'status': 'failed' if 'failed' in statuses else 'blocked' if 'blocked' in statuses else 'passed',
            'items': items}
