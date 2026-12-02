"""Bedrock's level.dat: just enough to turn on the "Beta APIs" experiment (1.33.3).

The chat relay pack listens to `world.afterEvents.chatSend`, which Mojang still ships only in the
beta Script API (`@minecraft/server` x.y.0-beta). Bedrock loads a pack that asks for a beta module
only when the world has the Beta APIs experiment on, else it logs "requesting dependency on beta
APIs ..., but the Beta APIs experiment is not enabled" and the pack does nothing.

level.dat is an 8-byte header (storage version and length, little-endian int32) and then one
little-endian NBT compound. The experiment is `experiments.gametest = 1b`, with
`experiments_ever_used` and `saved_with_toggled_experiments` set the way the game sets them.
Every other tag is read and written back unchanged, in its order. Only edit the file while the
server is stopped: Bedrock writes its own copy back when it saves.
"""
import os
import struct

END, BYTE, SHORT, INT, LONG, FLOAT, DOUBLE, BYTE_ARRAY, STRING, LIST, COMPOUND, INT_ARRAY, LONG_ARRAY = range(13)
_FIXED = {BYTE: "<b", SHORT: "<h", INT: "<i", LONG: "<q", FLOAT: "<f", DOUBLE: "<d"}
MAX_SIZE = 16 * 1024 * 1024
MAX_DEPTH = 64


class LevelError(Exception):
    pass


class _Reader:
    def __init__(self, data, pos=0):
        self.data, self.pos = data, pos

    def take(self, n):
        if n < 0 or self.pos + n > len(self.data):
            raise LevelError("level.dat ends too early.")
        out = self.data[self.pos:self.pos + n]
        self.pos += n
        return out

    def unpack(self, fmt):
        return struct.unpack(fmt, self.take(struct.calcsize(fmt)))[0]

    def string(self):
        return self.take(self.unpack("<H")).decode("utf-8", "surrogateescape")


def _read(r, tag, depth):
    if depth > MAX_DEPTH:
        raise LevelError("level.dat nests too deep.")
    if tag in _FIXED:
        return r.unpack(_FIXED[tag])
    if tag == STRING:
        return r.string()
    if tag in (BYTE_ARRAY, INT_ARRAY, LONG_ARRAY):
        n = r.unpack("<i")
        size = {BYTE_ARRAY: 1, INT_ARRAY: 4, LONG_ARRAY: 8}[tag]
        return (tag, r.take(n * size) if n >= 0 else r.take(-1))
    if tag == LIST:
        item, n = r.unpack("<b"), r.unpack("<i")
        if n < 0:
            raise LevelError("level.dat has a list of negative length.")
        return (item, [_read(r, item, depth + 1) for _ in range(n)])
    if tag == COMPOUND:
        items = []
        while True:
            t = r.unpack("<b")
            if t == END:
                return items
            if t < 0 or t > LONG_ARRAY:
                raise LevelError(f"level.dat has an unknown tag type {t}.")
            name = r.string()
            items.append([t, name, _read(r, t, depth + 1)])
    raise LevelError(f"level.dat has an unknown tag type {tag}.")


def _write(out, tag, value):
    if tag in _FIXED:
        out.append(struct.pack(_FIXED[tag], value))
    elif tag == STRING:
        b = value.encode("utf-8", "surrogateescape")
        out.append(struct.pack("<H", len(b)) + b)
    elif tag in (BYTE_ARRAY, INT_ARRAY, LONG_ARRAY):
        raw = value[1]
        size = {BYTE_ARRAY: 1, INT_ARRAY: 4, LONG_ARRAY: 8}[tag]
        out.append(struct.pack("<i", len(raw) // size) + raw)
    elif tag == LIST:
        item, values = value
        out.append(struct.pack("<bi", item, len(values)))
        for v in values:
            _write(out, item, v)
    elif tag == COMPOUND:
        for t, name, v in value:
            out.append(struct.pack("<b", t))
            _write(out, STRING, name)
            _write(out, t, v)
        out.append(b"\x00")


def parse(data):
    """level.dat bytes -> (storage version, root name, root compound items)."""
    if len(data) < 8 or len(data) > MAX_SIZE:
        raise LevelError("That isn't a Bedrock level.dat.")
    version, length = struct.unpack("<ii", data[:8])
    if length != len(data) - 8:
        raise LevelError("level.dat's length doesn't match its header.")
    r = _Reader(data, 8)
    if r.unpack("<b") != COMPOUND:
        raise LevelError("That isn't a Bedrock level.dat.")
    name = r.string()
    root = _read(r, COMPOUND, 0)
    return version, name, root


def dump(version, name, root):
    out = [struct.pack("<b", COMPOUND)]
    _write(out, STRING, name)
    _write(out, COMPOUND, root)
    body = b"".join(out)
    return struct.pack("<ii", version, len(body)) + body


def _get(items, name):
    for it in items:
        if it[1] == name:
            return it
    return None


def _set_byte(items, name, value):
    it = _get(items, name)
    if it is None:
        items.append([BYTE, name, value])
        return True
    if it[0] == BYTE and it[2] == value:
        return False
    it[0], it[2] = BYTE, value
    return True


def beta_apis_on(root):
    exp = _get(root, "experiments")
    if not exp or exp[0] != COMPOUND:
        return False
    g = _get(exp[2], "gametest")
    return bool(g and g[0] == BYTE and g[2] == 1)


def turn_on_beta_apis(root):
    """Sets experiments.gametest (Beta APIs) in a parsed root. True if anything changed."""
    exp = _get(root, "experiments")
    if exp is None or exp[0] != COMPOUND:
        if exp is not None:
            root.remove(exp)
        exp = [COMPOUND, "experiments", []]
        root.append(exp)
    changed = _set_byte(exp[2], "gametest", 1)
    changed = _set_byte(exp[2], "experiments_ever_used", 1) or changed
    changed = _set_byte(exp[2], "saved_with_toggled_experiments", 1) or changed
    return changed


def ensure_beta_apis(world_dir):
    """Turns Beta APIs on in world_dir/level.dat (keeping level.dat_old as Bedrock does).
    True if the file was changed, False if it was already on. Raises LevelError, OSError.
    The caller holds the game account's file rights and makes sure the server is stopped."""
    path = os.path.join(world_dir, "level.dat")
    with open(path, "rb") as f:
        data = f.read(MAX_SIZE + 1)
    version, name, root = parse(data)
    if not turn_on_beta_apis(root):
        return False
    new = dump(version, name, root)
    tmp = path + ".rp-new"
    with open(tmp, "wb") as f:
        f.write(new)
        f.flush()
        os.fsync(f.fileno())
    try:
        with open(path + "_old", "wb") as f:
            f.write(data)
    except OSError:
        pass
    os.replace(tmp, path)
    return True
