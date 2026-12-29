## Smugglers' Maw - a map script for Ashes of Armageddon (Civilization IV: Beyond the Sword)
## Built by Devious and Claude.
##
## A great U-shaped continent runs along the west, south and east edges of the map. Its inner
## coast is the rim of a huge crater: a jagged basin that opens to the sea in the north. The bay is
## dotted with islands (a few of them volcanoes), and in its heart lies the pirate island, home of
## Blackwater Hold. Every civilization starts on the continent, spread evenly round the U.
##
## The script also marks the mod's mana sources (spread over the whole map, with one random kind found
## only on the islands) and the pirate cities (read by the mod when a game starts).
##
## Written for Python 2.4 (what BtS ships): no 'with', no 'x if y else z', no 'any'/'all'.

from CvPythonExtensions import *
import CvUtil
import CvMapGeneratorUtil
import math
import heapq

gc = CyGlobalContext()

SOURCE_TAG = "AOA_SOURCE:"   # read by the mod (FfhLite.mapNodes) when a game starts
PIRATE_TAG = "AOA_PIRATE:"   # read by the mod: "C" = Blackwater Hold, "I" = an island pirate town
NUM_SOURCE_TYPES = 5
CORNER_X = 0.10   # a start is never in the outer CORNER_X of the width AND the outer CORNER_Y of the height (a map corner)
CORNER_Y = 0.14

def getDescription():
	return "Every smuggler knows the Maw. Pirates rule the crater bay from Blackwater Hold."

def isAdvancedMap():
	return 0

def isClimateMap():
	return 1

def isSeaLevelMap():
	return 0

def getWrapX():
	return False

def getWrapY():
	return False

def getTopLatitude():
	return 70       # the north is cold

def getBottomLatitude():
	return 0        # the south is warm

# ---------------------------------------------------------------- the land, independent of the game
# Everything below works on plain lists so it can be checked outside the game. 'rnd(n)' must return
# a whole number from 0 to n-1. Rows are counted from the NORTH here (row 0 is the northern edge);
# the game's own y counts from the south, so rows are flipped when they are given to the game.

WATER = 0
LAND = 1
HILL = 2
PEAK = 3

TUNDRA = "tundra"
PLAINS = "plains"
GRASS = "grass"
DESERT = "desert"

# island names for the pirate towns are chosen by the mod; the map only marks the places

def noiseGrid(w, h, step, rnd):
	"Smooth random values from 0.0 to 1.0, one per tile (value noise with corners every 'step' tiles)."
	if step < 2:
		step = 2
	gw = w // step + 3
	gh = h // step + 3
	pts = []
	for j in range(gh):
		row = []
		for i in range(gw):
			row.append(rnd(1000) / 1000.0)
		pts.append(row)
	out = []
	for y in range(h):
		row = []
		gy = y / float(step)
		j = int(gy)
		fy = gy - j
		fy = fy * fy * (3 - 2 * fy)
		for x in range(w):
			gx = x / float(step)
			i = int(gx)
			fx = gx - i
			fx = fx * fx * (3 - 2 * fx)
			a = pts[j][i] * (1 - fx) + pts[j][i + 1] * fx
			b = pts[j + 1][i] * (1 - fx) + pts[j + 1][i + 1] * fx
			row.append(a * (1 - fy) + b * fy)
		out.append(row)
	return out

def neighbors8(x, y, w, h):
	out = []
	for dy in (-1, 0, 1):
		for dx in (-1, 0, 1):
			if dx == 0 and dy == 0:
				continue
			nx = x + dx
			ny = y + dy
			if nx >= 0 and nx < w and ny >= 0 and ny < h:
				out.append((nx, ny))
	return out

def components(cells, w, h):
	"Groups of tiles connected the way land units move (all eight directions), biggest first."
	left = {}
	for c in cells:
		left[c] = 1
	groups = []
	for c in cells:
		if c not in left:
			continue
		del left[c]
		grp = [c]
		stack = [c]
		while stack:
			(x, y) = stack.pop()
			for n in neighbors8(x, y, w, h):
				if n in left:
					del left[n]
					grp.append(n)
					stack.append(n)
		groups.append(grp)
	groups.sort(key=lambda g: -len(g))
	return groups

def distanceTo(mask, w, h):
	"Distance (about the straight-line kind) from every tile to the nearest True tile of mask."
	INF = 1e9
	d = []
	for y in range(h):
		row = []
		for x in range(w):
			if mask[y][x]:
				row.append(0.0)
			else:
				row.append(INF)
		d.append(row)
	D = 1.4142
	for y in range(h):
		for x in range(w):
			v = d[y][x]
			if x > 0 and d[y][x - 1] + 1.0 < v:
				v = d[y][x - 1] + 1.0
			if y > 0:
				if d[y - 1][x] + 1.0 < v:
					v = d[y - 1][x] + 1.0
				if x > 0 and d[y - 1][x - 1] + D < v:
					v = d[y - 1][x - 1] + D
				if x < w - 1 and d[y - 1][x + 1] + D < v:
					v = d[y - 1][x + 1] + D
			d[y][x] = v
	for y in range(h - 1, -1, -1):
		for x in range(w - 1, -1, -1):
			v = d[y][x]
			if x < w - 1 and d[y][x + 1] + 1.0 < v:
				v = d[y][x + 1] + 1.0
			if y < h - 1:
				if d[y + 1][x] + 1.0 < v:
					v = d[y + 1][x] + 1.0
				if x < w - 1 and d[y + 1][x + 1] + D < v:
					v = d[y + 1][x + 1] + D
				if x > 0 and d[y + 1][x - 1] + D < v:
					v = d[y + 1][x - 1] + D
			d[y][x] = v
	return d

def blankGrid(w, h, v):
	out = []
	for y in range(h):
		out.append([v] * w)
	return out

def buildWorld(w, h, rnd):
	"""Make the world. Returns a dictionary:
	'grid'      rows of WATER / LAND / HILL / PEAK
	'terrain'   rows of terrain names (None for water)
	'plan'      tile -> 'forest' or 'jungle'
	'desert'    tile -> 1
	'rivers'    list of tile paths (each a list of (x, row)), from the high ground to the bay
	'mainland', 'pir', 'isl'   tile -> 1 for the continent, the pirate island and the small islands
	'islands'   list of (x, row, radius, volcano) for the small islands
	'capital'   (x, row) of Blackwater Hold
	'towns'     list of (x, row) of the other pirate towns"""
	K = w / 104.0
	area = (w * h) / 6656.0
	n8 = noiseGrid(w, h, int(8 * K + 0.5), rnd)
	n4 = noiseGrid(w, h, int(4 * K + 0.5), rnd)
	n2 = noiseGrid(w, h, int(2 * K + 0.5), rnd)
	# ---- the crater bay: a round basin with straight sides toward the north, jagged, with outcrops
	cxb = w / 2.0
	cyb = 0.28 * h
	rx = 0.36 * w
	ry = 0.50 * h
	bay = blankGrid(w, h, False)
	for y in range(h):
		for x in range(w):
			jn = (n8[y][x] - 0.5) * 0.55 + (n4[y][x] - 0.5) * 0.45 + (n2[y][x] - 0.5) * 0.40
			if jn < -0.28:
				jn = -0.28
			if jn > 0.28:
				jn = 0.28
			ddx = (x - cxb) / rx
			ddy = 0.0
			if y > cyb:
				ddy = (y - cyb) / ry
			if math.sqrt(ddx * ddx + ddy * ddy) < 1.0 + jn:
				bay[y][x] = True
	nOut = int(16 * math.sqrt(area)) + 2
	for i in range(nOut):
		if rnd(100) < 35:
			ox = cxb + rx
			if rnd(2) == 0:
				ox = cxb - rx
			oy = 0.06 * h + rnd(1000) / 1000.0 * (cyb - 0.06 * h)
		else:
			a = 0.15 + rnd(1000) / 1000.0 * (math.pi - 0.3)
			ox = cxb + rx * math.cos(a)
			oy = cyb + ry * math.sin(a)
		orad = (1.5 + rnd(1000) / 1000.0 * 2.7) * max(0.8, K)
		ln = 0.6 + rnd(1000) / 1000.0 * 0.8
		for y in range(max(0, int(oy - orad * 2 - 2)), min(h, int(oy + orad * 2 + 3))):
			for x in range(max(0, int(ox - orad * 2 - 2)), min(w, int(ox + orad * 2 + 3))):
				if math.sqrt(((x - ox) * ln) ** 2 + ((y - oy) / ln) ** 2) < orad:
					bay[y][x] = False
	land = blankGrid(w, h, False)
	for y in range(2, h):
		for x in range(w):
			if not bay[y][x]:
				land[y][x] = True
	dbay = distanceTo(bay, w, h)      # distance from a tile to the nearest bay tile (0 inside the bay)
	# ---- the pirate island: an uneven shape, high up in the bay
	cx = w // 2
	cy = int(h * 0.36)
	pn1 = noiseGrid(w, h, int(11 * K + 0.5), rnd)
	pn2 = noiseGrid(w, h, int(5 * K + 0.5), rnd)
	pn3 = noiseGrid(w, h, int(2.5 * K + 0.5), rnd)
	rawp = []
	for y in range(h):
		for x in range(w):
			ex = ((x - cx) / (0.12 * w)) ** 2 + ((y - cy) / (0.155 * h)) ** 2
			if ex + (pn1[y][x] - 0.5) * 2.1 + (pn2[y][x] - 0.5) * 1.3 + (pn3[y][x] - 0.5) * 0.8 < 1.0 and not land[y][x]:
				rawp.append((x, y))
	groups = components(rawp, w, h)
	pirCells = []
	for g in groups:
		if (cx, cy) in g:
			pirCells = g
			break
	if not pirCells and groups:
		pirCells = groups[0]
	if not pirCells:
		# should never happen; make a plain oval so the map still works
		for y in range(h):
			for x in range(w):
				if ((x - cx) / (0.1 * w)) ** 2 + ((y - cy) / (0.13 * h)) ** 2 < 1.0:
					pirCells.append((x, y))
	pir = {}
	for c in pirCells:
		pir[c] = 1
	pirMask = blankGrid(w, h, False)
	for (x, y) in pirCells:
		pirMask[y][x] = True
	dPir = distanceTo(pirMask, w, h)
	dLand = distanceTo(land, w, h)
	# ---- the small islands
	want = max(2, int(9 * area))
	if w >= 120:
		want = want + 2        # Huge (128 wide)
	if w >= 50 and w < 58:
		want = 3               # Tiny (52 wide)
	maxTries = 800
	if w >= 120 or w < 58:
		maxTries = 3000
	gap = 4
	if w >= 120 or w < 58:
		gap = 3
	placed = []
	isl = {}
	tries = 0
	while len(placed) < want and tries < maxTries:
		tries = tries + 1
		x = int(0.2 * w) + rnd(max(1, int(0.6 * w)))
		y = int(0.08 * h) + rnd(max(1, int(0.64 * h)))
		rad = (22, 28, 34, 40)[rnd(4)] / 10.0 * max(0.7, K)
		if dPir[y][x] < rad + 4 * K:
			continue
		if dLand[y][x] < rad + 3 * K:
			continue
		ok = True
		for (px, py, pr) in placed:
			if math.hypot(x - px, y - py) < rad + pr + gap * K:
				ok = False
				break
		if not ok:
			continue
		placed.append((x, y, rad))
		for yy in range(max(0, int(y - rad - 3)), min(h, int(y + rad + 4))):
			for xx in range(max(0, int(x - rad - 3)), min(w, int(x + rad + 4))):
				if math.hypot(xx - x, yy - y) < rad + (n4[yy][xx] - 0.5) * 3 * K:
					isl[(xx, yy)] = 1
	# ---- everything that is land
	solid = blankGrid(w, h, False)
	mainland = {}
	for y in range(h):
		for x in range(w):
			if land[y][x]:
				solid[y][x] = True
				mainland[(x, y)] = 1
	for c in pir.keys():
		solid[c[1]][c[0]] = True
	for c in isl.keys():
		solid[c[1]][c[0]] = True
		if c in mainland:
			del mainland[c]
	dWater = distanceTo([[not v for v in row] for row in solid], w, h)    # distance to the nearest water tile
	# ---- terrain
	terrain = blankGrid(w, h, None)
	plan = {}
	desert = {}
	for y in range(h):
		for x in range(w):
			if not solid[y][x]:
				continue
			t = y / float(h) + (n4[y][x] - 0.5) * 0.25
			if (x, y) in pir:
				t = 0.72 + (n4[y][x] - 0.5) * 0.3
			if t < 0.2:
				tt = TUNDRA
			elif t < 0.38:
				if n2[y][x] > 0.5:
					tt = PLAINS
				else:
					tt = TUNDRA
			else:
				if n2[y][x] > 0.42:
					tt = GRASS
				else:
					tt = PLAINS
			if (x, y) in mainland and y > h - 0.27 * h and 0.27 * w < x < 0.73 * w and (n8[y][x] + n4[y][x] * 0.5) > 0.62:
				tt = DESERT
				desert[(x, y)] = 1
			terrain[y][x] = tt
			if tt != DESERT:
				if n4[y][x] > 0.64:
					plan[(x, y)] = 'forest'
				if t > 0.8 and tt == GRASS and n4[y][x] > 0.5 and (x < 0.23 * w or x > 0.77 * w):
					plan[(x, y)] = 'jungle'
				if (x, y) in pir and n4[y][x] > 0.58:
					plan[(x, y)] = 'jungle'
	# ---- mountains and hills
	grid = blankGrid(w, h, WATER)
	for y in range(h):
		for x in range(w):
			if solid[y][x]:
				grid[y][x] = LAND
	fm = 1.0
	if w < 58:
		fm = 0.45        # Duel (40) and Tiny (52): fewer mountains

	def chance(p):
		return rnd(1000) < int(p * 1000)

	def drawRange(path, gaps):
		for i in range(len(path)):
			(px, py) = path[i]
			if px < 0 or px >= w or py < 0 or py >= h or (px, py) not in mainland:
				continue
			if i in gaps:
				if grid[py][px] == LAND:
					grid[py][px] = HILL
				continue
			grid[py][px] = PEAK
			if (px, py) in desert:
				del desert[(px, py)]
				terrain[py][px] = PLAINS
			for (qx, qy) in ((px + 1, py), (px, py + 1), (px - 1, py)):
				if qx >= 0 and qx < w and qy >= 0 and qy < h and (qx, qy) in mainland and chance(0.6 * fm):
					grid[qy][qx] = PEAK
			for (qx, qy) in ((px - 2, py), (px + 2, py), (px - 3, py), (px + 3, py), (px, py - 1), (px, py + 1),
			                 (px - 2, py + 1), (px + 2, py - 1), (px + 1, py + 2), (px - 1, py - 2)):
				if qx >= 0 and qx < w and qy >= 0 and qy < h and (qx, qy) in mainland and grid[qy][qx] != PEAK and chance(0.55 * fm):
					grid[qy][qx] = HILL

	def walk(x0, y0, n, vertical, lo, hi):
		path = []
		x = float(x0)
		y = float(y0)
		for i in range(n):
			path.append((int(round(x)), int(round(y))))
			if vertical:
				y = y + 1
				x = x + (rnd(2001) - 1000) / 1000.0 * 0.9
				if x < lo:
					x = lo
				if x > hi:
					x = hi
			else:
				x = x + 1
				y = y + (rnd(2001) - 1000) / 1000.0 * 0.9
				if y < lo:
					y = lo
				if y > hi:
					y = hi
		return path

	def gapsFor(n):
		g = {}
		for i in range(max(1, n // 18)):
			c = 3 + rnd(max(1, n - 7))
			ln = (2, 2, 3)[rnd(3)]
			for j in range(ln):
				g[c + j] = 1
		return g

	nW = int(0.62 * h)
	for side in (0, 1):
		if side == 0:
			sx = 0.07 * w
			ix = 0.12 * w
		else:
			sx = w - 1 - 0.07 * w
			ix = w - 1 - 0.12 * w
		p = walk(sx, 0.10 * h, nW, True, sx - 0.05 * w, sx + 0.05 * w)
		drawRange(p, gapsFor(nW))
		if w >= 58:
			n2s = int(0.3 * h)
			sy = (0.25 + rnd(200) / 1000.0) * h
			p = walk(ix, sy, n2s, True, ix - 0.04 * w, ix + 0.04 * w)
			drawRange(p, gapsFor(n2s))
	# the south: a broken, winding range (2 or 3 separate stretches with passes between them), never one straight wall
	nSeg = 2 + rnd(2)
	span = 0.62 * w
	cut = 0.0
	for sg in range(nSeg):
		ln = int(span / nSeg * (0.75 + rnd(500) / 1000.0))
		x0 = 0.16 * w + cut + rnd(int(0.05 * w) + 1)
		cut = cut + span / nSeg
		amp = 0.025 * h + rnd(1000) / 1000.0 * 0.035 * h
		lam = (0.16 + rnd(1000) / 1000.0 * 0.16) * w
		ph = rnd(6283) / 1000.0
		yc = h - 1 - (0.05 + rnd(1000) / 1000.0 * 0.05) * h
		drift = (rnd(2001) - 1000) / 1000.0 * 0.04 * h
		path = []
		jit = 0.0
		for i in range(ln):
			jit = jit + (rnd(2001) - 1000) / 1000.0 * 0.45
			if jit > 1.5:
				jit = 1.5
			if jit < -1.5:
				jit = -1.5
			yy = yc + amp * math.sin(2 * math.pi * i / lam + ph) + drift * i / max(1, ln) + jit
			if yy > h - 1 - 0.02 * h:
				yy = h - 1 - 0.02 * h
			if yy < h - 1 - 0.16 * h:
				yy = h - 1 - 0.16 * h
			path.append((int(round(x0 + i)), int(round(yy))))
		drawRange(path, gapsFor(ln))
	# the crater rim: hills (and a few peaks) just inland of the bay's shore
	rimHill = 0.5
	if w < 58:
		rimHill = 0.65
	for (x, y) in mainland.keys():
		if 1.5 <= dbay[y][x] <= 3.5 and grid[y][x] == LAND:
			if n2[y][x] > 0.72 and w >= 58:
				grid[y][x] = PEAK
			elif n2[y][x] > rimHill:
				grid[y][x] = HILL
	for (x, y) in pir.keys():
		if dWater[y][x] > 3 * K and n2[y][x] > 0.62 and grid[y][x] == LAND:
			grid[y][x] = HILL
	# ---- volcano islands: an uneven clump of peaks ringed with hills
	cands = [p for p in placed if p[2] >= 2.8]
	i = len(cands) - 1
	while i > 0:
		j = rnd(i + 1)
		tmp = cands[i]
		cands[i] = cands[j]
		cands[j] = tmp
		i = i - 1
	nVol = 0
	if cands:
		nVol = max(1, int(0.4 * len(cands)))
	volcanoes = {}
	for k in range(nVol):
		(vx, vy, vr) = cands[k]
		volcanoes[(vx, vy)] = 1
		blob = [(vx, vy)]
		wantb = 2 + rnd(3)
		if vr > 3.2:
			wantb = wantb + 1
		for s in range(40):
			if len(blob) >= wantb:
				break
			(bx, by) = blob[rnd(len(blob))]
			(dx, dy) = ((1, 0), (-1, 0), (0, 1), (0, -1))[rnd(4)]
			nx = bx + dx
			ny = by + dy
			if (nx, ny) in isl and (nx, ny) not in blob and math.hypot(nx - vx, ny - vy) <= vr * 0.75:
				blob.append((nx, ny))
		for (bx, by) in blob:
			grid[by][bx] = PEAK
		for yy in range(max(0, int(vy - vr - 2)), min(h, int(vy + vr + 3))):
			for xx in range(max(0, int(vx - vr - 2)), min(w, int(vx + vr + 3))):
				if (xx, yy) not in isl or grid[yy][xx] == PEAK:
					continue
				near = False
				for a2 in (-1, 0, 1):
					for b2 in (-1, 0, 1):
						if (xx + a2, yy + b2) in blob:
							near = True
				if near and chance(0.65):
					grid[yy][xx] = HILL
				elif math.hypot(xx - vx, yy - vy) <= vr * 0.95 and chance(0.18):
					grid[yy][xx] = HILL
	# ---- the pirate towns: Blackwater Hold in the middle of the big island, others on the largest plain islands
	capital = (cx, cy)
	if capital not in pir:
		best = None
		bd = 1e9
		for (x, y) in pir.keys():
			dd = math.hypot(x - cx, y - cy)
			if dd < bd:
				bd = dd
				best = (x, y)
		capital = best
	grid[capital[1]][capital[0]] = LAND
	terrain[capital[1]][capital[0]] = PLAINS
	if capital in plan:
		del plan[capital]
	def siteScore(x, y):
		"How good a city would be here: workable tiles in the 21 round it (land by terrain, sea a little less), plus a coastal bonus."
		tot = 0.0
		coast = False
		for ddx in range(-2, 3):
			for ddy in range(-2, 3):
				if abs(ddx) == 2 and abs(ddy) == 2:
					continue
				xx = x + ddx
				yy = y + ddy
				if xx < 0 or yy < 0 or xx >= w or yy >= h:
					continue
				if grid[yy][xx] == WATER:
					tot = tot + 1.0
					if abs(ddx) <= 1 and abs(ddy) <= 1:
						coast = True
					continue
				if grid[yy][xx] == PEAK:
					continue
				tt = terrain[yy][xx]
				if tt == GRASS:
					v = 2.0
				elif tt == PLAINS:
					v = 1.8
				elif tt == TUNDRA:
					v = 0.8
				else:
					v = 0.3
				if grid[yy][xx] == HILL:
					v = v + 0.4
				if plan.get((xx, yy)):
					v = v - 0.4
				tot = tot + v
		if coast:
			tot = tot + 2.5
		return tot
	def isCoastal(x, y):
		for ddx in (-1, 0, 1):
			for ddy in (-1, 0, 1):
				xx = x + ddx
				yy = y + ddy
				if 0 <= xx < w and 0 <= yy < h and grid[yy][xx] == WATER:
					return True
		return False
	# Blackwater Hold: the best city site in the heart of the big island (the main reward for settling it)
	bestv = -1.0
	bestc = capital
	reach = 0.3 * 0.24 * w
	for (x, y) in pir.keys():
		if grid[y][x] != LAND or math.hypot(x - cx, y - cy) > reach:
			continue
		v = siteScore(x, y) + 0.3 * rnd(10)
		if v > bestv:
			bestv = v
			bestc = (x, y)
	if bestc != capital:
		capital = bestc
		grid[capital[1]][capital[0]] = LAND
		terrain[capital[1]][capital[0]] = PLAINS
		if capital in plan:
			del plan[capital]
	# real map widths: Duel 40, Tiny 52, Small 64, Standard 84, Large 104, Huge 128
	# pirate cities in all, Blackwater Hold included: Duel 2, Tiny 2, Small 3, Standard 4, Large 6, Huge 9
	nb = 1              # Duel, Tiny: 1 island town
	bigExtra = 0
	if w >= 120:
		nb = 6          # Huge: 6 island towns + 2 more on the big island (3 there with the Hold)
		bigExtra = 2
	elif w >= 100:
		nb = 4          # Large: 4 island towns + 1 more on the big island
		bigExtra = 1
	elif w >= 80:
		nb = 3          # Standard: 3 island towns
	elif w >= 58:
		nb = 2          # Small: 2 island towns
	towns = []
	order = sorted(placed, key=lambda p: -p[2])
	usedIsl = {}
	for minSite in (26.0, 21.0):
		for (bx, by, br) in order:
			if len(towns) >= nb:
				break
			if (bx, by) in volcanoes or (bx, by) not in isl or (bx, by) in usedIsl:
				continue
			usedIsl[(bx, by)] = 0
			# the best city site on this island, not just its middle
			bestv = -1.0
			bestr = -1.0
			bestp = (bx, by)
			wantCoast = (rnd(5) != 0)      # pirates hide on the coast, so they can sail free; about 1 town in 5 may stand inland
			rr = int(br) + 1
			for yy in range(by - rr, by + rr + 1):
				for xx in range(bx - rr, bx + rr + 1):
					if (xx, yy) not in isl or grid[yy][xx] not in (LAND, HILL) or (xx, yy) in volcanoes:
						continue
					if math.hypot(xx - bx, yy - by) > br:
						continue
					v = siteScore(xx, yy)
					if grid[yy][xx] == HILL:
						v = v - 1.0
					rk = v
					if wantCoast and isCoastal(xx, yy):
						rk = rk + 8.0
					if rk > bestr:
						bestr = rk
						bestv = v
						bestp = (xx, yy)
			if bestv < minSite:
				del usedIsl[(bx, by)]
				continue      # too small and poor an island for a city; the big island takes that town instead
			(bx, by) = bestp
			grid[by][bx] = LAND
			terrain[by][bx] = PLAINS
			if (bx, by) in plan:
				del plan[(bx, by)]
			towns.append((bx, by))
	# only when the islands cannot hold every town: up to 1 pirate city on the coast of the main continent, on a decent site (the starts keep clear of it)
	coastTown = None
	if nb - len(towns) <= 0:
		cbest = 1e9
	else:
		cbest = 33.0
	for (x, y) in mainland.keys():
		if grid[y][x] != LAND or terrain[y][x] not in (GRASS, PLAINS) or plan.get((x, y)):
			continue
		if dWater[y][x] > 1.5:
			continue
		if not (0.10 * w <= x <= w - 1 - 0.10 * w and 0.12 * h <= y <= 0.85 * h):
			continue
		if min(x, w - 1 - x) < 0.18 * w and min(y, h - 1 - y) < 0.24 * h:
			continue
		v = siteScore(x, y) + rnd(30) / 10.0
		if v > cbest:
			cbest = v
			coastTown = (x, y)
	if coastTown is not None:
		towns.append(coastTown)
	# towns still owed (no free island) and the big-island town go on the big island, well away from the others
	extra = bigExtra + (nb - len(towns))
	bigTowns = []
	for (lo, mut) in ((7, 9), (6, 8), (5, 7), (4, 6), (3, 5), (2, 4)):
		while extra > 0:
			cs = []
			for coastal in (rnd(4) != 0, False):      # a hideout on the big island is usually on its coast; now and then inland
				for (x, y) in pir.keys():
					dd = math.hypot(x - capital[0], y - capital[1])
					if coastal:
						if dWater[y][x] > 1.5:
							continue
					elif dWater[y][x] < 2:
						continue
					if dd >= lo * K and dd <= 11 * K and grid[y][x] != PEAK:
						ok = True
						for (tx, ty) in towns:
							if math.hypot(x - tx, y - ty) < mut * K:
								ok = False
						if ok:
							cs.append((x, y))
				if cs:
					break
			if not cs:
				break
			(bx, by) = cs[0]
			bv = -1.0
			for (xx, yy) in cs:
				v = siteScore(xx, yy) + rnd(30) / 10.0
				if grid[yy][xx] == HILL:
					v = v - 1.0
				if v > bv:
					bv = v
					(bx, by) = (xx, yy)
			grid[by][bx] = LAND
			terrain[by][bx] = PLAINS
			if (bx, by) in plan:
				del plan[(bx, by)]
			towns.append((bx, by))
			extra = extra - 1
	# every pirate city gets decent ground: tundra or desert tiles next to it become grassland and plains (up to 5 / 4 tiles)
	for (sx, sy) in list(towns):      # (Blackwater Hold is left exactly as it was)
		nT = 0
		nD = 0
		for ddx in range(-2, 3):
			for ddy in range(-2, 3):
				if (ddx == 0 and ddy == 0) or (abs(ddx) == 2 and abs(ddy) == 2):
					continue
				xx = sx + ddx
				yy = sy + ddy
				if xx < 0 or yy < 0 or xx >= w or yy >= h or grid[yy][xx] != LAND or plan.get((xx, yy)):
					continue
				if terrain[yy][xx] == TUNDRA and nT < 5:
					terrain[yy][xx] = (GRASS, PLAINS)[nT % 2]
					nT = nT + 1
				elif terrain[yy][xx] == DESERT and nD < 4:
					terrain[yy][xx] = PLAINS
					nD = nD + 1
					if (xx, yy) in desert:
						del desert[(xx, yy)]
	# ---- rivers: wandering routes from high ground to the bay, some passing through a small lake;
	# one more river crosses the pirate island
	rivers = []
	rtiles = {}
	lakes = {}

	def costGrid(spread):
		out = []
		for y in range(h):
			row = []
			for x in range(w):
				row.append(1.0 + rnd(1000) / 1000.0 * spread)
			out.append(row)
		return out

	def flowField(domain, roots, nc):
		dist = {}
		pred = {}
		hp = []
		for r0 in roots:
			dist[r0] = 0.0
			pred[r0] = None
			heapq.heappush(hp, (0.0, r0[0], r0[1]))
		while hp:
			(dd, x, y) = heapq.heappop(hp)
			if dd > dist.get((x, y), 1e18):
				continue
			for (ddx, ddy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
				nx = x + ddx
				ny = y + ddy
				if nx < 0 or nx >= w or ny < 0 or ny >= h or (nx, ny) not in domain:
					continue
				c = nc[ny][nx]
				if grid[ny][nx] == PEAK:
					c = c + 3.0
				nd = dd + c
				if nd < dist.get((nx, ny), 1e18):
					dist[(nx, ny)] = nd
					pred[(nx, ny)] = (x, y)
					heapq.heappush(hp, (nd, nx, ny))
		return pred

	def turnsOf(path):
		t = 0
		for i in range(2, len(path)):
			d1 = (path[i - 1][0] - path[i - 2][0], path[i - 1][1] - path[i - 2][1])
			d2 = (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1])
			if d1 != d2:
				t = t + 1
		return t

	def trace(pred, src, minlen, mt):
		if src not in pred:
			return None
		path = [src]
		cur = src
		while pred.get(cur) is not None:
			cur = pred[cur]
			if cur in rtiles:
				path.append(cur)
				break
			path.append(cur)
		if len(path) >= minlen and turnsOf(path) >= mt:
			return path
		return None

	def stepsOf(path):
		out = []
		for i in range(1, len(path)):
			out.append((path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]))
		return out

	def longestRun(path):
		best = 0
		cur = 0
		last = None
		for d in stepsOf(path):
			if d == last:
				cur = cur + 1
			else:
				cur = 1
				last = d
			if cur > best:
				best = cur
		return best

	def meander(path, domain):
		"Make a river wind: every straight stretch of 3 or more tiles gets a sidestep, so it bends like a real river instead of running in a line."
		out = [path[0]]
		i = 0
		n = len(path)
		while i < n - 1:
			d = (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])
			j = i + 1
			while j < n - 1 and (path[j + 1][0] - path[j][0], path[j + 1][1] - path[j][1]) == d:
				j = j + 1
			L = j - i
			done = False
			if L >= 3 and chance(0.9):
				sides = [(-d[1], d[0]), (d[1], -d[0])]
				if rnd(2):
					sides.reverse()
				for sd in sides:
					a = path[i]
					pts = [(a[0] + d[0], a[1] + d[1]), (a[0] + d[0] + sd[0], a[1] + d[1] + sd[1])]
					for t in range(1, L - 1):
						pts.append((pts[1][0] + t * d[0], pts[1][1] + t * d[1]))
					pts.append((a[0] + (L - 1) * d[0], a[1] + (L - 1) * d[1]))
					ok = True
					for q in pts:
						if q not in domain or grid[q[1]][q[0]] == WATER or q in rtiles or q in out:
							ok = False
							break
					if ok:
						out.extend(pts)
						out.append(path[j])
						done = True
						break
			if not done:
				for k in range(i + 1, j + 1):
					out.append(path[k])
			i = j
		return out

	def addRiver(path, lakeChance):
		rivers.append(path)
		for t in path:
			rtiles[t] = 1
		if len(path) >= 14 and chance(lakeChance):
			mid = path[len(path) // 2 + rnd(5) - 2]
			blob = [mid]
			for s in range(1 + rnd(3)):
				(bx, by) = blob[rnd(len(blob))]
				(dx, dy) = ((1, 0), (-1, 0), (0, 1), (0, -1))[rnd(4)]
				q = (bx + dx, by + dy)
				if (q in mainland or q in pir) and q not in blob and grid[q[1]][q[0]] != PEAK:
					blob.append(q)
			for q in blob:
				lakes[q] = 1

	ncM = costGrid(1.8)
	roots = []
	for (x, y) in mainland.keys():
		if dbay[y][x] <= 1.5:
			roots.append((x, y))
	predM = flowField(mainland, roots, ncM)
	peaks = []
	for (x, y) in mainland.keys():
		if grid[y][x] == PEAK and dbay[y][x] >= 5 * K:
			peaks.append((x, y))
	grp = [[], [], []]
	for p in peaks:
		if p[0] < 0.3 * w and p[1] < 0.8 * h:
			grp[0].append(p)
		elif p[0] > 0.7 * w and p[1] < 0.8 * h:
			grp[1].append(p)
		elif p[1] >= 0.8 * h and 0.2 * w < p[0] < 0.8 * w:
			grp[2].append(p)
	nRiv = max(2, int(round(10 * area)))
	srcs = []
	gi = 0
	for s in range(800):
		if len(srcs) >= nRiv:
			break
		g = grp[gi % 3]
		gi = gi + 1
		if not g:
			continue
		p = g[rnd(len(g))]
		far = True
		for q in srcs:
			if math.hypot(p[0] - q[0], p[1] - q[1]) < 6 * K:
				far = False
				break
		if far:
			path = trace(predM, p, 8, 3)
			if path:
				path = meander(meander(path, mainland), mainland)
				if longestRun(path) > 5:
					continue
				srcs.append(p)
				addRiver(path, 0.6)
	# the pirate island's river: from near one edge across to a far coast
	def riverKey(path):
		"Longer is better, and a river running right past Blackwater Hold is much better."
		md = 999.0
		for (px, py) in path:
			dd = math.hypot(px - capital[0], py - capital[1])
			if dd < md:
				md = dd
		return len(path) - 4.0 * md
	ncP = costGrid(1.8)
	dia = 0.24 * w
	coastP = []
	edge = []
	for (x, y) in pir.keys():
		if dWater[y][x] <= 1.5:
			coastP.append((x, y))
		elif dWater[y][x] <= 3.5:
			edge.append((x, y))
	best = None
	for t in range(10):
		if not edge:
			break
		s0 = edge[rnd(len(edge))]
		rts = []
		for c in coastP:
			if math.hypot(c[0] - s0[0], c[1] - s0[1]) >= 0.6 * dia:
				rts.append(c)
		if not rts:
			continue
		pf = flowField(pir, rts, ncP)
		path = trace(pf, s0, 3, 2)
		if path and (best is None or riverKey(path) > riverKey(best)):
			best = path
	if best is None:
		rts = []
		for c in coastP:
			rts.append(c)
		if rts:
			pf = flowField(pir, rts, ncP)
			inner = [c for c in pir.keys() if dWater[c[1]][c[0]] >= 2]
			for k in range(40):
				if not inner:
					break
				path = trace(pf, inner[rnd(len(inner))], 2, 0)
				if path and (best is None or len(path) > len(best)):
					best = path
	if best is not None:
		best = meander(meander(best, pir), pir)
		addRiver(best, 0.5)
	# no lake on or beside a pirate city
	for pt in [capital] + list(towns):
		for (lx, ly) in list(lakes.keys()):
			if abs(lx - pt[0]) <= 1 and abs(ly - pt[1]) <= 1:
				del lakes[(lx, ly)]
	# lakes become water
	for (x, y) in lakes.keys():
		grid[y][x] = WATER
		terrain[y][x] = None
		if (x, y) in plan:
			del plan[(x, y)]
		if (x, y) in desert:
			del desert[(x, y)]
	# a few more lakes: small blobs of 1-5 tiles on the continent, far from the sea
	nLakes = max(1, int(5 * area))
	for k in range(nLakes):
		for t in range(80):
			x = 4 + rnd(max(1, w - 8))
			y = int(0.15 * h) + rnd(max(1, int(0.65 * h)))
			if (x, y) in mainland and dWater[y][x] > 5 * K and grid[y][x] in (LAND, HILL) and (x, y) not in lakes:
				size = (1, 2, 2, 3, 3, 4, 4, 5)[rnd(8)]
				blob = [(x, y)]
				for s in range(size - 1):
					(bx, by) = blob[rnd(len(blob))]
					(dx, dy) = ((1, 0), (-1, 0), (0, 1), (0, -1))[rnd(4)]
					q = (bx + dx, by + dy)
					if q in mainland and q not in blob and grid[q[1]][q[0]] != PEAK:
						blob.append(q)
				for q in blob:
					grid[q[1]][q[0]] = WATER
					terrain[q[1]][q[0]] = None
					lakes[q] = 1
					if q in plan:
						del plan[q]
					if q in desert:
						del desert[q]
				break
	return {'grid': grid, 'terrain': terrain, 'plan': plan, 'desert': desert, 'rivers': rivers,
	        'mainland': mainland, 'pir': pir, 'isl': isl, 'islands': placed, 'volcanoes': volcanoes,
	        'capital': capital, 'coastTown': coastTown, 'towns': towns, 'dWater': dWater, 'dbay': dbay, 'lakes': lakes}

# ---------------------------------------------------------------- mana sources and starting spots
def placeSources(world, w, h, rnd, okTile, taken):
	"""Choose the mana source tiles. okTile(x, row) says whether a tile may hold a source; 'taken' holds
	tiles that are never used (pirate towns). Returns (list of (x, row, type), island-only type)."""
	area = (w * h) / 6656.0
	K = w / 104.0
	islandType = rnd(NUM_SOURCE_TYPES)
	others = []
	for t in range(NUM_SOURCE_TYPES):
		if t != islandType:
			others.append(t)
	g = world['grid']
	mainland = world['mainland']
	pir = world['pir']
	isl = world['isl']
	placed = []

	def pool(src):
		out = []
		for c in src.keys():
			if g[c[1]][c[0]] != PEAK and g[c[1]][c[0]] != WATER and c not in taken and okTile(c[0], c[1]):
				out.append(c)
		return out

	def place(tp, n, cands, minGap):
		if not cands:
			return
		for k in range(n):
			best = None
			bestScore = -1.0
			for s in range(min(300, len(cands))):
				c = cands[rnd(len(cands))]
				md = 999.0
				md2 = 999.0
				for (px, py, pt) in placed:
					dd = math.hypot(c[0] - px, c[1] - py)
					if dd < md:
						md = dd
					if pt == tp and dd < md2:
						md2 = dd
				if md < 2:
					continue
				score = min(md2, minGap * 1.6) + md * 0.5
				if score > bestScore:
					bestScore = score
					best = c
			if best is not None:
				placed.append((best[0], best[1], tp))
				cands.remove(best)
	perType = max(2, int(6 * area + 0.5))
	land = pool(mainland) + pool(pir)
	for tp in others:
		place(tp, perType, land, 12 * K)
	place(islandType, max(2, int(3 * area + 0.5)), pool(isl), 3)
	place(islandType, max(1, int(2 * area + 0.5)), pool(pir), 4)
	return (placed, islandType)

def bfsLand(world, w, h, start):
	"Land distance (steps) from a tile over the continent."
	mainland = world['mainland']
	g = world['grid']
	dist = {start: 0}
	queue = [start]
	i = 0
	while i < len(queue):
		(x, y) = queue[i]
		i = i + 1
		d = dist[(x, y)]
		for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
			n = (x + dx, y + dy)
			if n in mainland and n not in dist and g[n[1]][n[0]] != WATER:
				dist[n] = d + 1
				queue.append(n)
	return dist

def bandCandidates(cand, scoreFn, rnd, n, scores):
	"""Keep only the candidate spots whose resource score is near the middle of the pack (not the poorest, not the richest),
	so every start comes out about equally good. Scores are looked up once per spot (at most ~700 spots) and put in 'scores'."""
	pool = cand
	if len(pool) > 700:
		d = {}
		for k in range(700):
			d[pool[rnd(len(pool))]] = 1
		pool = list(d.keys())
		pool.sort()
	for c in pool:
		scores[c] = scoreFn(c[0], c[1])
	vals = []
	for c in pool:
		vals.append(scores[c])
	vals.sort()
	need = max(40, 6 * n)
	out = pool
	for (a, b) in ((0.30, 0.80), (0.15, 0.92), (0.0, 1.0)):
		lo = vals[int(a * (len(vals) - 1))]
		hi = vals[int(b * (len(vals) - 1))]
		out = []
		for c in pool:
			if lo <= scores[c] <= hi:
				out.append(c)
		if len(out) >= need:
			break
	return out

def sectorStarts(land, cands, score, riv, n, rnd, soft=None):
	"""Spread n starts evenly over the continent. 'cands' are the tiles a capital may stand on, 'score' maps a candidate to
	how rich its surroundings are, 'riv' to whether it lies on a river, and 'soft' marks second-choice tiles (used only where
	the good tiles leave a gap). The starts are picked so the closest two are as far apart as the land allows: first one at
	a time, each as far as possible from those already placed, then each start in turn is moved to wherever it is furthest
	from all the others. Among spots that are about equally far out (within a few percent), the richer river spot wins
	(spots richer than the 75th percentile count as no better than that, so every civ starts about equally well off).
	Returns a list of (x, y)."""
	if not cands or n < 1:
		return []
	if soft is None:
		soft = {}
	m = len(cands)
	if n >= m:
		return cands[:]
	vals = []
	for c in cands:
		vals.append(score[c])
	vals.sort()
	cap = vals[int(0.75 * (len(vals) - 1))]
	if cap <= 0:
		cap = 1.0
	bonus = 0.3 * cap
	xs = []
	ys = []
	for c in cands:
		xs.append(c[0])
		ys.append(c[1])
	def pref(j):
		c = cands[j]
		v = min(score[c], cap)
		if riv.get(c):
			v = v + bonus
		return v
	def pickFrom(pool):
		ranked = []
		for j in pool:
			ranked.append((pref(j), rnd(1000), j))
		ranked.sort()
		ranked.reverse()
		top = []
		for r in ranked:
			if r[0] >= ranked[0][0] - 0.02 * cap and len(top) < 4:
				top.append(r[2])
		return top[rnd(len(top))]
	def nearest(chosen):
		"Distance from every candidate to the nearest chosen start."
		out = [1.0e9] * m
		for i in chosen:
			xi = xs[i]
			yi = ys[i]
			for j in range(m):
				d = math.hypot(xs[j] - xi, ys[j] - yi)
				if d < out[j]:
					out[j] = d
		return out
	def worth(dist, best):
		"How far out a candidate counts as: second-choice tiles count as 15% closer than they are."
		out = []
		for j in range(m):
			v = dist[j]
			if soft.get(cands[j]):
				v = v - 0.15 * best
			out.append(v)
		return out
	# first start: a random good tile
	good = []
	for j in range(m):
		if not soft.get(cands[j]):
			good.append(j)
	if not good:
		good = list(range(m))
	starts = [good[rnd(len(good))]]
	# the rest: each as far as it can be from those already placed
	while len(starts) < n:
		dist = nearest(starts)
		best = max(dist)
		wv = worth(dist, best)
		top = max(wv)
		pool = []
		for j in range(m):
			if j not in starts and wv[j] >= 0.92 * top:
				pool.append(j)
		if not pool:
			break
		starts.append(pickFrom(pool))
	# polish: move each start, in turn, to wherever it is furthest from all the others
	for rounds in range(4):
		moved = 0
		order = list(range(len(starts)))
		i = len(order) - 1
		while i > 0:
			k = rnd(i + 1)
			t = order[i]
			order[i] = order[k]
			order[k] = t
			i = i - 1
		for i in order:
			others = []
			for k in range(len(starts)):
				if k != i:
					others.append(starts[k])
			if not others:
				break
			dist = nearest(others)
			best = max(dist)
			wv = worth(dist, best)
			cur = wv[starts[i]]
			top = max(wv)
			if top <= cur * 1.06:
				continue
			pool = []
			for j in range(m):
				if j not in others and wv[j] >= max(cur * 1.06, 0.95 * top):
					pool.append(j)
			if pool:
				starts[i] = pickFrom(pool)
				moved = moved + 1
		if moved == 0:
			break
	out = []
	for j in starts:
		out.append(cands[j])
	return out

def chooseStarts(world, w, h, rnd, n, blocked, scoreFn=None, scores=None, riverFn=None):
	"""Spread n starting spots round the whole continent (both arms, the bay shore, the base): one per arc of land, each on
	good flat ground, preferably on a river, clear of the corners and the map edges, never on a peak, hill, forest or source.
	Returns a list of (x, row)."""
	g = world['grid']
	mainland = world['mainland']
	dWater = world['dWater']
	terrain = world['terrain']
	plan = world['plan']
	land = []
	for (x, y) in mainland.keys():
		if g[y][x] != WATER:
			land.append((x, y))
	land.sort()
	if scores is None:
		scores = {}
	for need in (2, 1):
		cand = []
		for (x, y) in land:
			if g[y][x] != LAND or (x, y) in blocked or plan.get((x, y)):
				continue
			if dWater[y][x] < need:
				continue
			if not (0.06 * w <= x <= w - 1 - 0.06 * w and 0.08 * h <= y <= 0.9 * h):
				continue
			if min(x, w - 1 - x) < CORNER_X * w and min(y, h - 1 - y) < CORNER_Y * h:
				continue
			if terrain[y][x] == DESERT and not (riverFn is not None and riverFn(x, y)):
				continue
			cand.append((x, y))
		if len(cand) >= 3 * n:
			break
	if not cand:
		return []
	pool = cand
	if len(pool) > 700:
		d = {}
		for k in range(700):
			d[pool[rnd(len(pool))]] = 1
		pool = list(d.keys())
		pool.sort()
	# second-choice spots (hills, desert away from rivers, near the coast): only used where the good spots leave a gap
	have = {}
	for c in cand:
		have[c] = 1
	extra = []
	for (x, y) in land:
		if (x, y) in have or (x, y) in blocked or plan.get((x, y)):
			continue
		if g[y][x] != LAND and g[y][x] != HILL:
			continue
		if dWater[y][x] < 1:
			continue
		if not (0.06 * w <= x <= w - 1 - 0.06 * w and 0.08 * h <= y <= 0.9 * h):
			continue
		if min(x, w - 1 - x) < CORNER_X * w and min(y, h - 1 - y) < CORNER_Y * h:
			continue
		extra.append((x, y))
	if len(extra) > 400:
		d = {}
		for k in range(400):
			d[extra[rnd(len(extra))]] = 1
		extra = list(d.keys())
		extra.sort()
	soft = {}
	for c in extra:
		soft[c] = 1
	pool = pool + extra
	riv = {}
	for c in pool:
		if scoreFn is not None:
			scores[c] = scoreFn(c[0], c[1])
		else:
			scores[c] = 1.0
		if riverFn is not None and riverFn(c[0], c[1]):
			riv[c] = 1
	return sectorStarts(land, pool, scores, riv, n, rnd, soft)

# ---------------------------------------------------------------- the game's map script functions
_world = {}
_starts = []      # starting spots (x, y in game coordinates), in the order they will be handed out
_marks = {}       # tiles with mana sources / pirate towns, in game coordinates

def _dice():
	d = gc.getGame().getMapRand()
	def rnd(n):
		if n <= 1:
			return 0
		return d.get(n, "Smugglers Maw")
	return rnd

def _gy(row):
	return CyMap().getGridHeight() - 1 - row

def generatePlotTypes():
	NiTextOut("Digging Smugglers' Maw ...")
	m = CyMap()
	w = m.getGridWidth()
	h = m.getGridHeight()
	rnd = _dice()
	world = buildWorld(w, h, rnd)
	_world.clear()
	_world.update(world)
	conv = {WATER: PlotTypes.PLOT_OCEAN, LAND: PlotTypes.PLOT_LAND, HILL: PlotTypes.PLOT_HILLS, PEAK: PlotTypes.PLOT_PEAK}
	g = world['grid']
	types = []
	for y in range(h):
		row = h - 1 - y
		for x in range(w):
			types.append(conv[g[row][x]])
	return types

def generateTerrainTypes():
	NiTextOut("Generating Terrain (Smugglers' Maw) ...")
	m = CyMap()
	w = m.getGridWidth()
	h = m.getGridHeight()
	if not _world:
		terrainGen = CvMapGeneratorUtil.TerrainGenerator()
		return terrainGen.generateTerrain()
	ids = {}
	for (name, key) in ((TUNDRA, "TERRAIN_TUNDRA"), (PLAINS, "TERRAIN_PLAINS"), (GRASS, "TERRAIN_GRASS"), (DESERT, "TERRAIN_DESERT")):
		ids[name] = gc.getInfoTypeForString(key)
	out = []
	for y in range(h):
		row = h - 1 - y
		for x in range(w):
			p = m.plot(x, y)
			t = _world['terrain'][row][x]
			if p.isWater() or t is None:
				out.append(p.getTerrainType())
			else:
				out.append(ids[t])
	return out

def addLakes():
	"The lakes were dug with the land."
	return None

_riverEdges = {}      # every river edge this script laid: (x, y, 'N' or 'W')

def addRivers():
	"Lay the planned rivers along tile edges: each step of a route becomes one river edge."
	NiTextOut("Adding Rivers (Smugglers' Maw) ...")
	if not _world:
		CyPythonMgr().allowDefaultImpl()
		return
	m = CyMap()
	w = m.getGridWidth()
	h = m.getGridHeight()
	EAST = CardinalDirectionTypes.CARDINALDIRECTION_EAST
	WEST = CardinalDirectionTypes.CARDINALDIRECTION_WEST
	NORTH = CardinalDirectionTypes.CARDINALDIRECTION_NORTH
	SOUTH = CardinalDirectionTypes.CARDINALDIRECTION_SOUTH
	_riverEdges.clear()
	M = 3      # no river edge within 3 tiles of the map's border (rivers never run along the edge of the world)
	def lay(px, py, north, d):
		if px <= M or py <= M or px >= w - 1 - M or py >= h - 1 - M:
			return
		p = m.plot(px, py)
		if p.isNone():
			return
		if north:
			p.setNOfRiver(True, d)
			_riverEdges[(px, py, 'N')] = 1
		else:
			p.setWOfRiver(True, d)
			_riverEdges[(px, py, 'W')] = 1
	for path in _world['rivers']:
		# a route of tile centres, in game coordinates; each tile stands for its north-east corner
		pts = []
		for (x, row) in path:
			pts.append((x, h - 1 - row))
		for i in range(len(pts) - 1):
			(x, y) = pts[i]
			(nx, ny) = pts[i + 1]
			if nx == x + 1:
				lay(x + 1, y + 1, True, EAST)
			elif nx == x - 1:
				lay(x, y + 1, True, WEST)
			elif ny == y + 1:
				lay(x, y + 1, False, NORTH)
			elif ny == y - 1:
				lay(x, y, False, SOUTH)

def addFeatures():
	"Forests in the cold north, jungle in the warm south and on the pirate island; flood plains along desert rivers."
	NiTextOut("Adding Features (Smugglers' Maw) ...")
	m = CyMap()
	h = m.getGridHeight()
	if not _world or 'plan' not in _world:
		featureGen = CvMapGeneratorUtil.FeatureGenerator()
		featureGen.addFeatures()
	else:
		ids = {'forest': gc.getInfoTypeForString("FEATURE_FOREST"),
		       'jungle': gc.getInfoTypeForString("FEATURE_JUNGLE")}
		iFlood = gc.getInfoTypeForString("FEATURE_FLOOD_PLAINS")
		for ((x, row), f) in _world['plan'].items():
			p = m.plot(x, h - 1 - row)
			iF = ids.get(f, -1)
			if iF != -1 and p.getFeatureType() == -1 and p.canHaveFeature(iF):
				p.setFeatureType(iF, -1)
		if iFlood != -1:
			for key in _world['desert'].keys():
				p = m.plot(key[0], h - 1 - key[1])
				if p.isRiver() and p.getFeatureType() == -1 and p.canHaveFeature(iFlood):
					p.setFeatureType(iFlood, -1)
	# no ice caps: clear any sea ice
	iIce = gc.getInfoTypeForString("FEATURE_ICE")
	if iIce != -1:
		for i in range(m.numPlots()):
			p = m.plotByIndex(i)
			if p.getFeatureType() == iIce:
				p.setFeatureType(FeatureTypes.NO_FEATURE, -1)
	return 0

def normalizeRemovePeaks():
	"Keep the mountain ranges whole: the game would otherwise level peaks near the starting spots."

def normalizeAddRiver():
	"""Add no rivers. After the map is made the game normally runs a river to every start that has no fresh water; on this
	map that river could not find the sea and ran along the bottom edge of the world. Only the rivers this script plans exist."""
	return None
	return None

def _sourceTiles():
	out = {}
	m = CyMap()
	for i in range(m.numPlots()):
		p = m.plotByIndex(i)
		sd = p.getScriptData()
		if sd and sd[:len(SOURCE_TAG)] == SOURCE_TAG:
			out[(p.getX(), p.getY())] = 1
	return out

_state = {}

def _log(msg, fresh=False):
	"One line to AoA_MapLog_1.txt: beside the mod's own Python (found from this script's location), else Logs, else the game folder. Never raises."
	mode = "a"
	if fresh:
		mode = "w"
	paths = []
	try:
		import os
		paths.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Assets", "Python", "AoA_MapLog_1.txt"))
	except:
		pass
	paths.append("Logs/AoA_MapLog_1.txt")
	paths.append("AoA_MapLog_1.txt")
	for path in paths:
		try:
			f = open(path, mode)
			f.write(msg + "\n")
			f.close()
			return
		except:
			pass

def _logTrace(where):
	try:
		import traceback
		_log("ERROR in " + where + ":\n" + traceback.format_exc())
	except:
		pass

_valueCache = {}

def _bonusValue(b):
	"What one resource is worth round a capital (cached): its yields, plus a little for happiness or health."
	if b in _valueCache:
		return _valueCache[b]
	v = 1.0
	try:
		bi = gc.getBonusInfo(b)
		v = 1.5 * (bi.getYieldChange(0) + bi.getYieldChange(1) + bi.getYieldChange(2)) + 0.7 * (abs(bi.getHappiness()) + abs(bi.getHealth()))
		if v < 1.0:
			v = 1.0
	except:
		pass
	_valueCache[b] = v
	return v

def _tileValue(p, ids):
	if p.isNone():
		return 0.0
	if p.isWater():
		return 0.8
	if p.isPeak():
		return 0.0
	t = p.getTerrainType()
	if t == ids['grass']:
		v = 2.0
	elif t == ids['plains']:
		v = 1.8
	elif t == ids['tundra']:
		v = 0.8
	elif t == ids['desert']:
		v = 0.3
	else:
		v = 0.5
	if p.isHills():
		v = v + 0.5
	if p.isRiver():
		v = v + 0.5
	b = p.getBonusType(-1)
	if b != -1:
		v = v + _bonusValue(b)
	sd = p.getScriptData()
	if sd and sd[:len(SOURCE_TAG)] == SOURCE_TAG:
		v = v + 3.0
	return v

def _spotScore(x, y, ids):
	"How good the 21 tiles around a would-be capital (game coordinates) are."
	m = CyMap()
	total = 0.0
	for dx in range(-2, 3):
		for dy in range(-2, 3):
			if abs(dx) == 2 and abs(dy) == 2:
				continue
			total = total + _tileValue(m.plot(x + dx, y + dy), ids)
	return total

def _ids():
	return {'grass': gc.getInfoTypeForString("TERRAIN_GRASS"), 'plains': gc.getInfoTypeForString("TERRAIN_PLAINS"),
	        'tundra': gc.getInfoTypeForString("TERRAIN_TUNDRA"), 'desert': gc.getInfoTypeForString("TERRAIN_DESERT")}

def _addFoodNear(x, y, rnd):
	"Put one food resource on a free land tile near a weak start. Returns True if one was placed."
	m = CyMap()
	foods = []
	try:
		for b in range(gc.getNumBonusInfos()):
			bi = gc.getBonusInfo(b)
			if bi.getYieldChange(0) >= 1 and bi.getTechReveal() == -1:
				foods.append(b)
	except:
		return False
	if not foods:
		return False
	spots = []
	for dx in range(-2, 3):
		for dy in range(-2, 3):
			if (dx == 0 and dy == 0) or (abs(dx) == 2 and abs(dy) == 2):
				continue
			p = m.plot(x + dx, y + dy)
			if p.isNone() or p.isWater() or p.isPeak() or p.isCity():
				continue
			if p.getBonusType(-1) != -1 or p.getImprovementType() != -1:
				continue
			sd = p.getScriptData()
			if sd and sd[:len(SOURCE_TAG)] == SOURCE_TAG:
				continue
			spots.append(p)
	for tries in range(12):
		if not spots:
			return False
		p = spots[rnd(len(spots))]
		b = foods[rnd(len(foods))]
		try:
			if p.canHaveBonus(b, False):
				p.setBonusType(b)
				return True
		except:
			pass
	return False

def _planStarts():
	"Work out every civilization's start: spread round the continent, never in a corner, and about equally rich."
	_state['planned'] = True
	m = CyMap()
	w = m.getGridWidth()
	h = m.getGridHeight()
	rnd = _dice()
	nCiv = gc.getGame().countCivPlayersEverAlive()
	if nCiv < 2:
		nCiv = gc.getGame().countCivPlayersAlive()
	if nCiv < 2:
		nCiv = 2
	ids = _ids()
	scores = {}
	def scoreFn(x, row):
		return _spotScore(x, h - 1 - row, ids)
	def riverFn(x, row):
		return m.plot(x, h - 1 - row).isRiver()
	spots = chooseStarts(_world, w, h, rnd, nCiv, _state.get('blocked', {}), scoreFn, scores, riverFn)
	# a start that is poor compared with the rest gets a food resource or two
	before = []
	for (x, row) in spots:
		before.append(scoreFn(x, row))
	srt = before[:]
	srt.sort()
	if srt:
		target = srt[len(srt) // 2]
		for k in range(len(spots)):
			(x, row) = spots[k]
			n = 0
			while n < 5 and scoreFn(x, row) < 0.9 * target:
				if not _addFoodNear(x, h - 1 - row, rnd):
					break
				n = n + 1
	after = []
	for (x, row) in spots:
		after.append(scoreFn(x, row))
	# hand them out in random order
	i = len(spots) - 1
	while i > 0:
		j = rnd(i + 1)
		tmp = spots[i]
		spots[i] = spots[j]
		spots[j] = tmp
		i = i - 1
	del _starts[:]
	for (x, row) in spots:
		_starts.append((x, h - 1 - row))
	_log("planned starts for %d civs (map %d x %d): %s" % (nCiv, w, h, str(_starts)))
	_log("resource score of each start before / after adjusting: %s / %s" % (str(["%.1f" % v for v in before]), str(["%.1f" % v for v in after])))

def _moveBonusOff(x, y, rnd):
	"""A pirate town must stand next to its resource, not on it: if the town's tile carries a resource, it moves to a free
	land tile within the town's 21 (or is dropped if none will take it)."""
	m = CyMap()
	p = m.plot(x, y)
	if p.isNone():
		return
	b = p.getBonusType(-1)
	if b == -1:
		return
	spots = []
	for dx in range(-2, 3):
		for dy in range(-2, 3):
			if (dx == 0 and dy == 0) or (abs(dx) == 2 and abs(dy) == 2):
				continue
			q = m.plot(x + dx, y + dy)
			if q.isNone() or q.isWater() or q.isPeak() or q.isCity():
				continue
			if q.getBonusType(-1) != -1 or q.getImprovementType() != -1:
				continue
			sd = q.getScriptData()
			if sd and sd[:len(SOURCE_TAG)] == SOURCE_TAG:
				continue
			spots.append(q)
	try:
		p.setBonusType(-1)
	except:
		return
	for tries in range(20):
		if not spots:
			return
		q = spots[rnd(len(spots))]
		try:
			if q.canHaveBonus(b, False):
				q.setBonusType(b)
				return
		except:
			pass

def afterGeneration():
	"Mark the mana source tiles and the pirate towns for the mod, and work out where everyone starts."
	try:
		m = CyMap()
		w = m.getGridWidth()
		h = m.getGridHeight()
		if not _world:
			return
		# only the rivers this script planned may exist: any other river edge (wherever it came from) is removed
		try:
			cut = 0
			noDir = CardinalDirectionTypes.NO_CARDINALDIRECTION
			for i in range(m.numPlots()):
				pl = m.plotByIndex(i)
				px = pl.getX()
				py = pl.getY()
				if pl.isNOfRiver() and (px, py, 'N') not in _riverEdges:
					pl.setNOfRiver(False, noDir)
					cut = cut + 1
				if pl.isWOfRiver() and (px, py, 'W') not in _riverEdges:
					pl.setWOfRiver(False, noDir)
					cut = cut + 1
			_log("rivers: %d planned edges kept, %d stray river edges removed" % (len(_riverEdges), cut))
		except:
			_logTrace("river cleanup")
		rnd = _dice()
		taken = {}
		cap = _world['capital']
		taken[cap] = 1
		for t in _world['towns']:
			taken[t] = 1
		def okTile(x, row):
			p = m.plot(x, h - 1 - row)
			if p.isNone() or p.isWater() or p.isPeak() or p.isCity():
				return False
			if p.getBonusType(-1) != -1 or p.getImprovementType() != -1:
				return False
			return True
		(placed, islandType) = placeSources(_world, w, h, rnd, okTile, taken)
		blocked = {}
		for (x, row, t) in placed:
			m.plot(x, h - 1 - row).setScriptData(SOURCE_TAG + str(t))
			blocked[(x, row)] = 1
			for (nx, ny) in neighbors8(x, row, w, h):
				blocked[(nx, ny)] = 1
		m.plot(cap[0], h - 1 - cap[1]).setScriptData(PIRATE_TAG + "C")
		for k in range(3):
			_addFoodNear(cap[0], h - 1 - cap[1], rnd)      # Blackwater Hold is richly supplied
		for t in _world['towns']:
			_moveBonusOff(t[0], h - 1 - t[1], rnd)      # a town stands beside its resource, never on top of it
		for t in _world['towns']:
			for k in range(2):
				_addFoodNear(t[0], h - 1 - t[1], rnd)      # every pirate town has a couple of food resources
		for t in _world['towns']:
			m.plot(t[0], h - 1 - t[1]).setScriptData(PIRATE_TAG + "I")
		# the starting spots are planned later, when the first civilization asks for its start (see _planStarts):
		# that is the moment the game certainly knows how many civilizations are playing
		ct = _world.get('coastTown')
		if ct is not None:
			rr = max(6, int(10 * w / 104.0) + 1)
			for dx in range(-rr, rr + 1):
				for dy in range(-rr, rr + 1):
					if math.hypot(dx, dy) <= rr:
						blocked[(ct[0] + dx, ct[1] + dy)] = 1      # no civ starts near the mainland pirate city
		_state['blocked'] = blocked
		_state['planned'] = False
		del _starts[:]
		_log("map made: %d x %d, %d mana sources, %d pirate towns, %s" % (w, h, len(placed), len(_world['towns']) + 1, "civs reported now: " + str(gc.getGame().countCivPlayersEverAlive())), True)
	except:
		_logTrace("afterGeneration")

def findStartingPlot(argsList):
	"Every civilization starts on the continent, at a spot worked out in afterGeneration."
	m = CyMap()
	if _world and not _state.get('planned'):
		try:
			_planStarts()
		except:
			_logTrace("_planStarts")
	if _starts:
		(x, y) = _starts.pop(0)
		p = m.plot(x, y)
		if not p.isNone() and not p.isWater():
			_log("civ %s starts at %d,%d (planned)" % (str(argsList), x, y))
			return m.plotNum(x, y)
	_log("civ %s: no planned start left, using the standard start finder" % str(argsList))
	biggest = m.findBiggestArea(False)
	if biggest is None or biggest.isNone():
		return CvMapGeneratorUtil.findStartingPlot(argsList)
	areaID = biggest.getID()
	sources = _sourceTiles()
	def isValid(playerID, x, y):
		p = m.plot(x, y)
		if p.getArea() != areaID or p.isPeak() or p.isWater():
			return False
		if (x, y) in sources:
			return False
		if min(x, m.getGridWidth() - 1 - x) < CORNER_X * m.getGridWidth() and min(y, m.getGridHeight() - 1 - y) < CORNER_Y * m.getGridHeight():
			return False      # never in a corner
		return True
	return CvMapGeneratorUtil.findStartingPlot(argsList, isValid)
