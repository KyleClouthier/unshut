"""Pack reader, format v0.3 (v0.2 + a 1-byte section-flags field per passage, and re-ranking by question intent).
Pure numpy + zstandard: no graphics card, no full vectors, only the pack file.
Slab row layout: primary codes | refinement codes | text pointer (8) | passage id (4) | flags (1)."""
import json, re, struct, numpy as np, zstandard as zstd

F_NOISE, F_SIGNS, F_TREAT, F_PREP, F_SAFETY, F_PRACTICAL = 1, 2, 4, 8, 16, 32
NOISE_SECTION = re.compile(r'history|etymology|terminology|society|culture|research|epidemiology|pathophysiology|mechanism|economics|in popular|notable|records|statistics|classification|misdiagnosis|underlying cause|legal|regulation|evolution|other animals|veterinary|cost|politics|names|religion|\b\d{3,4}s\b|century|\bb\.c\.|ancient|medieval|origin', re.I)
SECTION_CLASSES = [(F_SIGNS, re.compile(r'sign|symptom|presentation|recogni', re.I)),
                   (F_TREAT, re.compile(r'treat|management|first aid|what to do|care|procedure|technique|use|removal', re.I)),
                   (F_PREP, re.compile(r'prepar|kit|stor|plan|before', re.I)),
                   (F_SAFETY, re.compile(r'safety|hazard|prevent|precaution|risk', re.I))]
QUESTION_INTENTS = [(F_SIGNS, re.compile(r'\b(sign|symptom|know if|recogni[sz]e|tell if)', re.I)),
                    (F_TREAT, re.compile(r'\b(what (to|do i|should i) do|treat|how (do i|to) (treat|help|stop|use|do)|first aid|remove|make a|use a|build a)', re.I)),
                    (F_PREP, re.compile(r'\b(prepar|before|kit|store|plan)', re.I)),
                    (F_SAFETY, re.compile(r'\b(safe|safety|danger|avoid|prevent)', re.I))]
W_NOISE, W_INTENT, W_PRACTICAL = 0.05, 0.04, 0.02
# v0.5 (big packs): article size prior, disambiguation/list penalty, title-match bonus. Weights set once, a priori.
F_DISAMB = 64; W_SIZE, W_DISAMB, W_TITLE = 0.02, 0.06, 0.05
STOP = set('a an the of in on at to for and or is are was were be by with from as what who whom which when where why how '
           'do does did can could should would will i me my we you your it its this that these those there their them '
           'if about into than then so not no yes much many most more'.split())
LEAD = set('who what when where why how which is are was were do does did can could should would will tell me explain '
           'define describe please the a an'.split())

def norm_title(s):
    s = re.sub(r'\s*\([^)]*\)\s*$', '', s.lower())
    return ' '.join(re.sub(r"[^0-9a-zÀ-￿']+", ' ', s).split())

def section_flags(section, practical):
    f = F_NOISE if NOISE_SECTION.search(section) else 0
    for bit, rx in SECTION_CLASSES:
        if rx.search(section): f |= bit
    return f | (F_PRACTICAL if practical else 0)

class Pack:
    def __init__(self, path):
        self.f = open(path, 'rb', buffering=0); self.f.seek(-8, 2); fl = struct.unpack('<Q', self.f.read(8))[0]; self.f.seek(-8 - fl, 2)
        j = json.loads(self.f.read(fl)); self.m = j['meta']; self.s = j['sections']; self.bytes = 0; self.reads = 0
        g = lambda name, dt, shape=None: np.frombuffer(self.read(*self.s[name]), dt).reshape(shape) if shape else np.frombuffer(self.read(*self.s[name]), dt)
        d = self.m['d']; self.C0 = g('router', np.float16, (-1, d)).astype(np.float32); self.C1 = g('landmarks', np.float16, (-1, d)).astype(np.float32)
        self.mu = g('mu', np.float32) if 'mu' in self.s else None   # v6 packs: question offset
        self.qmat = g('qmat', np.float32, (d, d)); self.starts = g('slice_starts', np.uint64).astype(np.int64); self.boff = g('text_index', np.uint64).astype(np.int64)
        self.G = {key: [(gm, g(f'{key}_{gi}_idx', np.int32), g(f'{key}_{gi}_rot', np.float32, (gm['len'], gm['len']))) for gi, gm in enumerate(self.m[key])] for key in ('groups1', 'groups2')}
        dic = self.read(*self.s['text_dict']) if self.s['text_dict'][1] else b''
        self.dz = zstd.ZstdDecompressor(dict_data=zstd.ZstdCompressionDict(dic)) if dic else zstd.ZstdDecompressor()
        self.manifest = self.m.get('manifest', {}); self.bytes = 0; self.reads = 0
        self.tcache = {}
    def title_lookup(self, key):
        """Slab rows for an exact normalized title (v0.5 packs), [] if none."""
        T = self.m.get('titles')
        if not T: return []
        import bisect
        b = bisect.bisect_right(T['first'], key) - 1
        if b < 0: return []
        if b not in self.tcache:
            o, _ = self.s['titles']; raw = self.dz.decompress(self.read(o + T['offs'][b], T['offs'][b + 1] - T['offs'][b]), max_output_size=1 << 24)
            self.tcache[b] = dict(l.split('\t') for l in raw.decode('utf-8').split('\n') if l)
        v = self.tcache[b].get(key)
        return [int(x) for x in v.split(',')] if v else []
    def title_matches(self, question):
        """(slab row, coverage) for titles found in the question: n-grams of the content words, longest first."""
        toks = norm_title(question).split()
        while toks and toks[0] in LEAD: toks = toks[1:]
        content = [t for t in toks if t not in STOP]
        if not content: return []
        out = {}; used = set()
        for L in range(min(6, len(toks)), 0, -1):
            for i in range(len(toks) - L + 1):
                g = toks[i:i + L]
                if g[0] in STOP or g[-1] in STOP or any(k in used for k in range(i, i + L)): continue
                rows = self.title_lookup(' '.join(g))
                if rows:
                    cov = sum(1 for t in g if t not in STOP) / len(content)
                    for r in rows: out[r] = max(out.get(r, 0), cov)
                    used.update(range(i, i + L))
        return list(out.items())
    def read(self, off, ln):
        self.f.seek(off); self.bytes += ln; self.reads += 1; return self.f.read(ln)
    def _score(self, rows, groups, qp, col):
        s = np.zeros(len(rows), np.float32)
        for gm, idx, rot in groups:
            qt = qp[idx] @ rot; L = gm['len']; nb = (L + 7) // 8; ci = rows[:, col].astype(np.float32); col += 1
            corr = np.exp(gm['lo'] + ci * (gm['hi'] - gm['lo']) / 255); dot = np.full(len(rows), -(2 ** gm['bits'] - 1) / 2 * qt.sum(), np.float32)
            for k in range(gm['bits']):
                dot += (2 ** k) * (np.unpackbits(rows[:, col:col + nb], axis=1)[:, :L].astype(np.float32) @ qt); col += nb
            s += corr * dot
        return s
    def search(self, qvec, question='', budget=None, gap=262144, topk=5, rerank=True, text=True, topic=0):
        """Returns [(passage id, score, header line, passage text)]."""
        if budget is None: budget = min(int(self.m["n"] * 0.3) + 2000, 50000)   # big packs: a fixed scan budget
        q = qvec.astype(np.float32)
        if self.mu is not None: q = q - self.mu
        qc = self.C0 @ q; q1 = self.C1 @ q; qp = q @ self.qmat
        r1, r2, st = self.m['row1'], self.m['row2'], self.m['stride']; s0, _ = self.s['slab']
        best = np.argsort(-qc); take = best[: max(1, int(np.searchsorted(np.cumsum(np.diff(self.starts)[best]), budget)))]
        ranges = []
        for s in np.sort(take):
            a, b = self.starts[s] * st, self.starts[s + 1] * st
            if ranges and a - ranges[-1][1] <= gap: ranges[-1][1] = max(ranges[-1][1], b)
            else: ranges.append([a, b])
        want = np.zeros(len(self.C0), bool); want[take] = True; rows, sc = [], []
        for a, b in ranges:
            if b == a: continue
            buf = np.frombuffer(self.read(s0 + a, b - a), np.uint8).reshape(-1, st)
            slc = np.searchsorted(self.starts, np.arange(a // st, a // st + len(buf)), side='right') - 1; keep = want[slc]; buf, slc = buf[keep], slc[keep]
            if len(buf): rows.append(buf); sc.append(qc[slc] + q1[buf[:, 0]] + self._score(buf[:, :r1], self.G['groups1'], qp, 1))
        big = self.m.get('sizebyte', False); nscan = sum(len(x) for x in rows); tcov = []
        if big and rerank:                                                # v0.5: add the intro passage of every article whose title is in the question
            for r, cov in self.title_matches(question)[:20]:
                buf = np.frombuffer(self.read(s0 + r * st, st), np.uint8).reshape(1, st); s_ = int(np.searchsorted(self.starts, r, side='right') - 1)
                rows.append(buf); sc.append(qc[[s_]] + q1[buf[:, 0]] + self._score(buf[:, :r1], self.G['groups1'], qp, 1)); tcov.append(cov)
        rows = np.concatenate(rows); sc = np.concatenate(sc)
        bonus = np.zeros(len(rows), np.float32); bonus[nscan:] = W_TITLE * np.array(tcov, np.float32) ** 2
        if topic and not big and st > r1 + r2 + 13:                       # v0.4 packs carry a topic byte
            keep = rows[:, r1 + r2 + 13] == topic
            if keep.any(): rows, sc, bonus = rows[keep], sc[keep], bonus[keep]
        cand = np.argpartition(-sc, min(500, len(sc) - 1))[:500]
        if len(rows) > nscan: cand = np.unique(np.concatenate([cand, np.arange(nscan, len(rows))]))
        sc2 = sc[cand] + self._score(rows[cand, r1:r1 + r2], self.G['groups2'], qp, 0)
        if big and rerank:
            fl5 = rows[cand, r1 + r2 + 12].astype(np.int64); sz = rows[cand, r1 + r2 + 13].astype(np.float32) / 255
            sc2 = sc2 + bonus[cand] + W_SIZE * sz - W_DISAMB * ((fl5 & F_DISAMB) > 0)
        if rerank:
            fl = rows[cand, r1 + r2 + 12].astype(np.int64); intent = 0
            for bit, rx in QUESTION_INTENTS:
                if rx.search(question): intent |= bit
            sc2 = sc2 - W_NOISE * ((fl & F_NOISE) > 0) + W_INTENT * ((fl & intent) > 0) + W_PRACTICAL * ((fl & F_PRACTICAL) > 0)
        order = np.argsort(-sc2); out = []; x0, _ = self.s['text']; seen = set()
        for k in order:
            i = cand[k]; pid = int(rows[i, r1 + r2 + 8:r1 + r2 + 12].view(np.uint32)[0])
            if pid in seen: continue
            seen.add(pid); head = body = ''
            if text:
                p = int(rows[i, r1 + r2:r1 + r2 + 8].view(np.uint64)[0]); tb, to, tl = p >> 40, (p >> 16) & 0xFFFFFF, p & 0xFFFF
                rec = self.dz.decompress(self.read(x0 + self.boff[tb], self.boff[tb + 1] - self.boff[tb]), max_output_size=1 << 20)[to:to + tl].decode('utf-8', 'replace')
                head, _, body = rec.partition('\n')
            out.append((pid, float(sc2[k]), head, body.strip()))
            if len(out) == topk: break
        return out
