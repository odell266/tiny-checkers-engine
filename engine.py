import os, json, http.client
from urllib.parse import urlparse

R = [i // 4 for i in range(32)]
F = [2 * (i % 4) + (1 if (i // 4) % 2 else 0) for i in range(32)]
N = []
for _i in range(32):
    _r, _f = R[_i], F[_i]
    _row = []
    for _dr, _df in ((1, -1), (1, 1), (-1, -1), (-1, 1)):
        _a = (_r + _dr) * 4 + (_f + _df) // 2 if 0 <= _r + _dr < 8 and 0 <= _f + _df < 8 else -1
        _l = (_r + 2 * _dr) * 4 + (_f + 2 * _df) // 2 if 0 <= _r + 2 * _dr < 8 and 0 <= _f + 2 * _df < 8 else -1
        _row.append((_a, _l))
    N.append(_row)
ADV = [0, 2, 5, 9, 14, 20, 28, 0]
CEN = [0, 0, 1, 3, 3, 1, 0, 0]
PM = [ADV[R[i]] + CEN[F[i]] + (4 if R[i] == 0 else 0) for i in range(32)]
PK = [((3 - abs(F[i] - 3)) + (3 - abs(R[i] - 3))) * 3 for i in range(32)]
MATE = 100000
INF = 10 ** 9
TT = {}
NODES = [0]
CAP = 120000

class Abort(Exception):
    pass

def _cap(bm, bk, wm, wk, turn, s, path, cap, king, out):
    dirs = (0, 1, 2, 3) if king else ((0, 1) if turn == 0 else (2, 3))
    moved = False
    for d in dirs:
        a, l = N[s][d]
        if a < 0 or l < 0:
            continue
        em = (wm | wk) if turn == 0 else (bm | bk)
        if not (em >> a) & 1:
            continue
        if ((bm | bk | wm | wk) >> l) & 1:
            continue
        na = cap | (1 << a)
        if not king and R[l] == (7 if turn == 0 else 0):
            out.append((path + (l,), na))
            moved = True
            continue
        if turn == 0:
            nbm = bm if king else bm & ~(1 << s)
            nbk = ((bk & ~(1 << s)) | (1 << l)) if king else bk
            if not king:
                nbm |= 1 << l
            _cap(nbm, nbk, wm & ~(1 << a), wk & ~(1 << a), turn, l, path + (l,), na, king, out)
        else:
            nwm = wm if king else wm & ~(1 << s)
            nwk = ((wk & ~(1 << s)) | (1 << l)) if king else wk
            if not king:
                nwm |= 1 << l
            _cap(bm & ~(1 << a), bk & ~(1 << a), nwm, nwk, turn, l, path + (l,), na, king, out)
        moved = True
    if not moved and len(path) > 1:
        out.append((path, cap))

def gen_caps(bm, bk, wm, wk, turn):
    out = []
    if turn == 0:
        own, ok = bm | bk, bk
    else:
        own, ok = wm | wk, wk
    m = own
    while m:
        b = m & -m
        s = b.bit_length() - 1
        m ^= b
        _cap(bm, bk, wm, wk, turn, s, (s,), 0, (ok >> s) & 1, out)
    return out

def gen_quiet(bm, bk, wm, wk, turn):
    out = []
    if turn == 0:
        own, ok, fwd = bm | bk, bk, (0, 1)
    else:
        own, ok, fwd = wm | wk, wk, (2, 3)
    occ = bm | bk | wm | wk
    m = own
    while m:
        b = m & -m
        s = b.bit_length() - 1
        m ^= b
        dirs = (0, 1, 2, 3) if (ok >> s) & 1 else fwd
        for d in dirs:
            a = N[s][d][0]
            if a >= 0 and not (occ >> a) & 1:
                out.append(((s, a), 0))
    return out

def gen_moves(bm, bk, wm, wk, turn):
    c = gen_caps(bm, bk, wm, wk, turn)
    return c if c else gen_quiet(bm, bk, wm, wk, turn)

def apply_mv(bm, bk, wm, wk, turn, nocap, mv):
    path, cap = mv
    s, e = path[0], path[-1]
    nc = 0 if cap else nocap + 1
    if turn == 0:
        if (bk >> s) & 1:
            return (bm, (bk & ~(1 << s)) | (1 << e), wm & ~cap, wk & ~cap, 1, nc)
        nbm = bm & ~(1 << s)
        if R[e] == 7:
            return (nbm, bk | (1 << e), wm & ~cap, wk & ~cap, 1, nc)
        return (nbm | (1 << e), bk, wm & ~cap, wk & ~cap, 1, nc)
    if (wk >> s) & 1:
        return (bm & ~cap, bk & ~cap, wm, (wk & ~(1 << s)) | (1 << e), 0, nc)
    nwm = wm & ~(1 << s)
    if R[e] == 0:
        return (bm & ~cap, bk & ~cap, nwm, wk | (1 << e), 0, nc)
    return (bm & ~cap, bk & ~cap, nwm | (1 << e), wk, 0, nc)

def evaluate(bm, bk, wm, wk, turn):
    s = 0
    x = bm
    while x:
        b = x & -x
        i = b.bit_length() - 1
        x ^= b
        s += 100 + PM[i]
    x = bk
    while x:
        b = x & -x
        i = b.bit_length() - 1
        x ^= b
        s += 300 + PK[i]
    x = wm
    while x:
        b = x & -x
        i = b.bit_length() - 1
        x ^= b
        s -= 100 + PM[31 - i]
    x = wk
    while x:
        b = x & -x
        i = b.bit_length() - 1
        x ^= b
        s -= 300 + PK[31 - i]
    return s if turn == 0 else -s

def move_key(bm, bk, wm, wk, turn, mv):
    path, cap = mv
    if cap:
        if turn == 0:
            return 10000 + 100 * (cap & wm).bit_count() + 300 * (cap & wk).bit_count()
        return 10000 + 100 * (cap & bm).bit_count() + 300 * (cap & bk).bit_count()
    s, e = path[0], path[-1]
    crown = 1000 if R[e] == (7 if turn == 0 else 0) else 0
    adv = (R[e] - R[s]) if turn == 0 else (R[s] - R[e])
    return crown + adv * 10 + CEN[F[e]]

def search(bm, bk, wm, wk, turn, nocap, depth, alpha, beta, ply):
    NODES[0] += 1
    if NODES[0] > CAP:
        raise Abort
    if nocap >= 40:
        return 0
    if ply >= 40:
        return evaluate(bm, bk, wm, wk, turn)
    key = (bm, bk, wm, wk, turn, nocap)
    e = TT.get(key)
    if e is not None:
        d, f, v, mv = e
        if d >= depth:
            if f == 0:
                return v
            if f == 1 and v >= beta:
                return v
            if f == 2 and v <= alpha:
                return v
    caps = gen_caps(bm, bk, wm, wk, turn)
    moves = caps if caps else gen_quiet(bm, bk, wm, wk, turn)
    if not moves:
        return -(MATE - ply)
    if depth <= 0 and not caps:
        return evaluate(bm, bk, wm, wk, turn)
    ttmv = e[3] if e else None
    moves.sort(key=lambda mv: move_key(bm, bk, wm, wk, turn, mv), reverse=True)
    if ttmv is not None and ttmv in moves:
        moves.remove(ttmv)
        moves.insert(0, ttmv)
    best = -INF
    bestmv = None
    a = alpha
    for mv in moves:
        nb = apply_mv(bm, bk, wm, wk, turn, nocap, mv)
        sc = -search(nb[0], nb[1], nb[2], nb[3], nb[4], nb[5], depth - 1, -beta, -a, ply + 1)
        if sc > best:
            best = sc
            bestmv = mv
        if sc > a:
            a = sc
        if a >= beta:
            break
    if best <= alpha:
        flag = 2
    elif best >= beta:
        flag = 1
    else:
        flag = 0
    TT[key] = (depth, flag, best, bestmv)
    return best

def best_move(bm, bk, wm, wk, turn, nocap):
    moves = gen_moves(bm, bk, wm, wk, turn)
    if not moves:
        return None
    if len(moves) == 1:
        return moves[0]
    n = (bm | bk | wm | wk).bit_count()
    depth = 7 if n >= 12 else 10 if n >= 8 else 13
    moves.sort(key=lambda mv: move_key(bm, bk, wm, wk, turn, mv), reverse=True)
    NODES[0] = 0
    best = moves[0]
    bestsc = -INF
    alpha = -INF
    try:
        for mv in moves:
            nb = apply_mv(bm, bk, wm, wk, turn, nocap, mv)
            sc = -search(nb[0], nb[1], nb[2], nb[3], nb[4], nb[5], depth - 1, -INF, -alpha, 1)
            if sc > bestsc:
                bestsc = sc
                best = mv
            if sc > alpha:
                alpha = sc
    except Abort:
        pass
    return best

def parse_pos(s):
    p = s.split()
    b = p[0]
    bm = bk = wm = wk = 0
    for i, ch in enumerate(b):
        if ch == 'b':
            bm |= 1 << i
        elif ch == 'B':
            bk |= 1 << i
        elif ch == 'w':
            wm |= 1 << i
        elif ch == 'W':
            wk |= 1 << i
    return bm, bk, wm, wk, 0 if p[1] == 'b' else 1, int(p[2])

def sqname(i):
    return chr(97 + F[i]) + str(R[i] + 1)

def move_str(mv):
    return ''.join(sqname(s) for s in mv[0])

_u = urlparse(os.environ['MAKEFUN_ENV_URL'])
_conn = [None]

def post(path, obj):
    for _ in range(3):
        try:
            c = _conn[0]
            if c is None:
                c = http.client.HTTPConnection(_u.hostname, _u.port, timeout=9)
                _conn[0] = c
            c.request('POST', path, body=json.dumps(obj), headers={'Content-Type': 'application/json'})
            r = c.getresponse()
            data = r.read()
            if r.status == 200:
                return json.loads(data)
            return {'_status': r.status}
        except Exception:
            _conn[0] = None
    return {'_status': 0}

def main():
    global TT
    while True:
        g = post('/game', {})
        if '_status' in g or g.get('status') == 'done':
            return
        TT = {}
        while g.get('status') == 'your_move':
            lm = g.get('legal_moves') or []
            bm, bk, wm, wk, turn, nocap = parse_pos(g['position'])
            mv = best_move(bm, bk, wm, wk, turn, nocap)
            mvstr = move_str(mv) if mv else (lm[0] if lm else None)
            if mvstr is None:
                return
            r = post('/move', {'game': g['game'], 'move': mvstr})
            if '_status' in r and lm:
                r = post('/move', {'game': g['game'], 'move': lm[0]})
            if '_status' in r:
                return
            g = r

if __name__ == '__main__':
    main()
