"""A local stand-in for google.cloud.storage with GCS object semantics, for the notebook checkpoint tests.

Objects live in a folder and persist across processes (one process = one attempt). Like GCS with versioning off:
every write creates a new generation and replaces the live one; a download pinned to a generation that is no longer
live raises NotFound; if_generation_match=0 means "must not exist". Listings carry generation, metageneration, size,
md5_hash and crc32c (base64) and time_created. Faults are read from <root>/faults.json:
    [{"op": "upload" | "download" | "list", "match": "<substring of the object name>", "times": 1,
      "exact": false (match the whole name / prefix), "content": "<substring of the uploaded data>",
      "action": "error" | "preempt" | "preempt_after" | "overwrite_after" | "corrupt" | "drop_generation" |
                "also_write", "writes": [{"name": "<object>", "data": "<text>"}]   (also_write: another writer)}]
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
import time
import types
from datetime import datetime, timezone
from pathlib import Path

try:
    from google.api_core.exceptions import NotFound, PreconditionFailed
except ImportError:                                   # pragma: no cover (outside the image)
    class NotFound(Exception):
        pass

    class PreconditionFailed(Exception):
        pass


def _crc32c(data):
    try:
        import google_crc32c
    except ImportError:
        return None
    return base64.b64encode(google_crc32c.Checksum(data).digest()).decode()


def _preempted(msg):
    from _synthetic import Preempted
    return Preempted(msg)


class Store:
    def __init__(self, root):
        self.root = Path(root)
        (self.root / 'data').mkdir(parents=True, exist_ok=True)
        self.meta_path = self.root / 'meta.json'

    def _meta(self):
        return json.loads(self.meta_path.read_text()) if self.meta_path.exists() else {'objects': {}, 'last': 0}

    def _save(self, m):
        self.meta_path.write_text(json.dumps(m, indent=1, sort_keys=True))

    def fault(self, op, name, data=None):
        p = self.root / 'faults.json'
        if not p.exists():
            return None
        faults = json.loads(p.read_text())
        for f in faults:
            hit = (name == f.get('match', '')) if f.get('exact') else (f.get('match', '') in name)
            if f.get('content') is not None:
                hit = hit and data is not None and f['content'].encode() in data
            if f['op'] == op and hit and f.get('times', 1) > 0:
                f['times'] = f.get('times', 1) - 1
                p.write_text(json.dumps(faults, indent=1))
                (self.root / 'faults_fired.jsonl').open('a').write(json.dumps({'op': op, 'name': name, **f}) + '\n')
                return f
        return None

    def put(self, name, data, if_generation_match=None):
        f = self.fault('upload', name, data)
        if f and f['action'] == 'error':
            raise RuntimeError(f'injected upload failure for {name}')
        if f and f['action'] == 'preempt':
            raise _preempted(f'VM preempted while uploading {name}')
        m = self._meta()
        cur = m['objects'].get(name)
        if if_generation_match is not None and (cur['generation'] if cur else 0) != int(if_generation_match):
            raise PreconditionFailed(f'{name}: generation {cur and cur["generation"]} != {if_generation_match}')
        rec = self._write(m, name, data)
        if f and f['action'] == 'overwrite_after':           # another writer replaces the object right after
            self._write(m, name, data, writer='other')
        if f and f['action'] == 'also_write':               # another writer changes other objects meanwhile
            for w in f.get('writes', []):
                self._write(m, w['name'], w['data'].encode(), writer='other')
        self._save(m)
        if f and f['action'] == 'preempt_after':
            raise _preempted(f'VM preempted right after uploading {name}')
        return rec                                        # the generation this writer created

    def _write(self, m, name, data, writer='self'):
        gen = max(time.time_ns() // 1000, m['last'] + 1)
        m['last'] = gen
        cur = m['objects'].get(name)
        if cur:
            (self.root / 'data' / f"{cur['generation']}.bin").unlink(missing_ok=True)
        (self.root / 'data' / f'{gen}.bin').write_bytes(data)
        m['objects'][name] = {'generation': gen, 'metageneration': 1, 'size': len(data),
                              'md5_hash': base64.b64encode(hashlib.md5(data).digest()).decode(),
                              'crc32c': _crc32c(data), 'time_created': gen / 1e6, 'writer': writer}
        return m['objects'][name]

    def get(self, name, generation=None):
        f = self.fault('download', name)
        if f and f['action'] == 'error':
            raise RuntimeError(f'injected download failure for {name}')
        cur = self._meta()['objects'].get(name)
        if not cur or (generation is not None and int(generation) != cur['generation']) or \
                (f and f['action'] == 'drop_generation'):
            raise NotFound(f'{name} generation {generation}')
        data = (self.root / 'data' / f"{cur['generation']}.bin").read_bytes()
        if f and f['action'] == 'corrupt' and data:
            data = bytes([data[0] ^ 0xFF]) + data[1:]
        return data

    def head(self, name):
        return self._meta()['objects'].get(name)

    def names(self, prefix=''):
        f = self.fault('list', prefix)
        if f and f['action'] == 'error':
            raise RuntimeError('injected listing failure')
        return sorted(n for n in self._meta()['objects'] if n.startswith(prefix))

    def delete(self, name):
        m = self._meta()
        cur = m['objects'].pop(name, None)
        if cur:
            (self.root / 'data' / f"{cur['generation']}.bin").unlink(missing_ok=True)
        self._save(m)


class Blob:
    def __init__(self, bucket, name, generation=None, **_):
        self.bucket, self.name, self._pinned = bucket, name, generation
        self.generation = generation
        self.metageneration = self.size = self.md5_hash = self.crc32c = self.time_created = self.updated = None

    def _load(self, rec):
        self.generation, self.metageneration, self.size = rec['generation'], rec['metageneration'], rec['size']
        self.md5_hash, self.crc32c = rec['md5_hash'], rec['crc32c']
        self.time_created = self.updated = datetime.fromtimestamp(rec['time_created'], timezone.utc)
        return self

    def exists(self, **_):
        return self.bucket.store.head(self._key) is not None

    @property
    def _key(self):
        return f'{self.bucket.name}/{self.name}'

    def upload_from_filename(self, filename, if_generation_match=None, **_):
        self._load(self.bucket.store.put(self._key, Path(filename).read_bytes(), if_generation_match))

    def upload_from_string(self, data, content_type=None, if_generation_match=None, **_):
        data = data.encode() if isinstance(data, str) else data
        self._load(self.bucket.store.put(self._key, data, if_generation_match))

    def download_as_bytes(self, **_):
        return self.bucket.store.get(self._key, self._pinned)

    def download_as_text(self, **_):
        return self.download_as_bytes().decode()

    def download_to_filename(self, filename, **_):
        Path(filename).write_bytes(self.download_as_bytes())

    def delete(self, **_):
        self.bucket.store.delete(self._key)


class Bucket:
    def __init__(self, store, name):
        self.store, self.name = store, name

    def blob(self, name, generation=None, **kw):
        return Blob(self, name, generation, **kw)

    def list_blobs(self, prefix='', **_):
        pre = f'{self.name}/'
        return [Blob(self, n[len(pre):])._load(self.store.head(n)) for n in self.store.names(pre + prefix)]


def install(root):
    """Make `from google.cloud import storage` return this module, backed by the folder root."""
    store = Store(root)
    mod = types.ModuleType('google.cloud.storage')
    mod.Client = type('Client', (), {'bucket': lambda self, name: Bucket(store, name), '__init__': lambda self, *a, **k: None})
    mod.Blob, mod.Bucket = Blob, Bucket
    sys.modules['google.cloud.storage'] = mod
    try:
        import google.cloud
        google.cloud.storage = mod
    except ImportError:                                   # pragma: no cover
        g, gc = types.ModuleType('google'), types.ModuleType('google.cloud')
        g.cloud, gc.storage = gc, mod
        sys.modules.setdefault('google', g)
        sys.modules.setdefault('google.cloud', gc)
    return store
