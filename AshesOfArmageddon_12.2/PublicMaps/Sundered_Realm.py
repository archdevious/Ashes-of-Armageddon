## The Sundered Realm - a map script for Ashes of Armageddon (Civilization IV: Beyond the Sword)
## Built by Devious and Claude.
##
## One great continent fills most of the world, reaching the map's edge on three sides; the
## fourth side is open ocean. Mountain ranges cut across it from edge to edge,
## and the only ways from one valley to the next are a few narrow passes. On one side (west or east,
## chosen each game) lies a wide ocean with a handful of small islands and one large island in a
## corner, reaching the map's edges. Every civilization starts on the continent. The north is cold
## (tundra and forest), the south is warm (large patches of desert, jungle elsewhere). No ice caps.
##
## The map also places the mod's mana sources: spread evenly over the continent's valleys, except
## for one kind of source (chosen at random each game) that is found only on the islands.
##
## Written for Python 2.4 (what BtS ships): no 'with', no 'x if y else z', no 'any'/'all'.

from CvPythonExtensions import *
import CvUtil
import CvMapGeneratorUtil
import math

gc = CyGlobalContext()

SOURCE_TAG = "AOA_SOURCE:"   # read by the mod (FfhLite.mapNodes) when a game starts
NUM_SOURCE_TYPES = 5

def getDescription():
	return "The Sundered Realm: one great continent cut by mountain ranges with narrow passes, an ocean with islands on one side. Made for Ashes of Armageddon."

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
# a whole number from 0 to n-1.

WATER = 0
LAND = 1
HILL = 2
PEAK = 3

def sizeSettings(w, h):
	"(major ranges, passes per range, spur ranges, small islands) for a map of this size."
	area = w * h
	if area <= 1400:
		return (2, 2, 0, 3)
	if area <= 2300:
		return (2, 2, 1, 4)
	if area <= 3600:
		return (3, 2, 1, 4)
	if area <= 5000:
		return (3, 3, 1, 5)
	if area <= 7000:
		return (4, 3, 2, 6)
	return (4, 3, 2, 7)

def noiseGrid(w, h, step, rnd):
	"Smooth random values from 0.0 to 1.0, one per tile (value noise with corners every 'step' tiles)."
	gw = w // step + 2
	gh = h // step + 2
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
	"Groups of tiles connected the way land units move (all eight directions)."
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

def nearLand(grid, x, y, r, w, h):
	"True if there is land within r tiles."
	for yy in range(max(0, y - r), min(h, y + r + 1)):
		for xx in range(max(0, x - r), min(w, x + r + 1)):
			if grid[yy][xx] != WATER:
				return True
	return False

def buildWorld(w, h, rnd):
	"""Make the world. Returns a dictionary:
	'grid'    rows of WATER / LAND / HILL / PEAK, ocean always on the east (mirrored later if west)
	'ranges'  the tiles of each mountain range (pass tiles included), for telling the valleys apart
	'big'     tiles of the large island, 'smalls' a list of the small islands' tiles."""
	(nRanges, nPasses, nSpurs, nSmall) = sizeSettings(w, h)
	grid = []
	for y in range(h):
		grid.append([WATER] * w)

	# ---- the continent: it runs to the map's edge in the north, the south and the far side;
	# only the ocean side has a coast (ragged, with a few bays bitten out of it)
	x1 = int(w * 0.72)     # 10.21: a bigger continent, a narrower ocean (was 0.64)
	n1 = noiseGrid(w, h, 8, rnd)
	n2 = noiseGrid(w, h, 3, rnd)
	fade = min(8.0, max(3.0, w / 12.0))
	sweep = noiseGrid(w, h, 10, rnd)     # large bends in the coastline: headlands and inlets
	reach = max(3, w // 12)
	for y in range(h):
		cx = x1 + int((sweep[y][0] - 0.5) * 2 * reach)
		for x in range(w):
			e = cx - x
			base = min(1.0, e / fade)
			v = base + (n1[y][x] - 0.5) * 1.0 + (n2[y][x] - 0.5) * 0.4
			if v > 0.40:
				grid[y][x] = LAND
	for b in range(2 + rnd(3)):
		cy = 4 + rnd(max(1, h - 8))
		cx = x1 + int((sweep[cy][0] - 0.5) * 2 * reach) - rnd(3)
		r = 2 + rnd(3)
		for y in range(cy - r, cy + r + 1):
			for x in range(cx - r, cx + r + 1):
				if x >= 0 and x < w and y >= 0 and y < h and (x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r:
					grid[y][x] = WATER
	# keep only the largest piece of land, so it is one continent
	land = []
	for y in range(h):
		for x in range(w):
			if grid[y][x] != WATER:
				land.append((x, y))
	groups = components(land, w, h)
	for g in groups[1:]:
		for (x, y) in g:
			grid[y][x] = WATER

	# ---- the mountain ranges, north to south, each a little crooked. None runs the full length:
	# 'north' ranges come down from the northern edge and stop about two thirds of the way south,
	# 'south' ranges rise from the southern edge and stop about two thirds of the way north, and a
	# 'middle' range runs down the centre with small gaps at both ends.
	cxs = []
	for y in range(h):
		for x in range(w):
			if grid[y][x] != WATER:
				cxs.append(x)
	lx = min(cxs)
	rx = max(cxs)
	spacing = (rx - lx) / float(nRanges + 1)
	amp = max(1, int(spacing * 0.3))
	ranges = []
	rangeOf = {}        # tile -> list of (range number, step number)
	kinds = []
	first = rnd(2)
	for r in range(nRanges):
		if (r + first) % 2 == 0:
			kinds.append('north')
		else:
			kinds.append('south')
	if nRanges >= 3:
		kinds[1 + rnd(nRanges - 2)] = 'middle'
	gapEnd = max(3, h // 12)
	for r in range(nRanges):
		kind = kinds[r]
		if kind == 'north':
			ya = int(h * (0.30 + rnd(9) / 100.0))
			yb = h - 1
		elif kind == 'south':
			ya = 0
			yb = h - 1 - int(h * (0.30 + rnd(9) / 100.0))
		else:
			ya = gapEnd + rnd(2)
			yb = h - 1 - gapEnd - rnd(2)
		baseX = lx + spacing * (r + 1) + (rnd(3) - 1)
		slope = (rnd(2 * amp + 1) - amp) / float(h)
		bend = amp * 0.6 * (rnd(2) * 2 - 1)
		phase = rnd(100) / 100.0 * math.pi
		x = int(baseX)
		cells = []
		steps = []
		drift = 0
		for y in range(ya, yb + 1):
			target = baseX + slope * (y - h / 2.0) + bend * math.sin(phase + math.pi * y / float(h))
			if rnd(3) == 0:
				drift = rnd(3) - 1
			nx = x + drift
			# keep close to the bending line the range follows
			if nx > target + 2:
				nx = x - 1
			if nx < target - 2:
				nx = x + 1
			if y > ya and nx != x:
				steps.append([(x, y)])      # the corner tile keeps the range unbroken for diagonal moves
				steps[-1].append((nx, y))
			else:
				steps.append([(nx, y)])
			x = nx
		# thickness: two tiles wide, often three, with a few broad massifs along the way
		bulges = {}
		for b in range(2 + rnd(3)):
			c = h // 6 + rnd(max(1, h - h // 3))
			size = 1 + rnd(2)
			for k in range(-size - 1, size + 2):
				wdt = size + 1 - abs(k)
				if wdt > 0:
					bulges[c + k] = max(bulges.get(c + k, 0), wdt)
		for i in range(len(steps)):
			extra = []
			# the open ends of a range taper off to a single line of peaks
			endNear = 99
			if ya > 0:
				endNear = i
			if yb < h - 1:
				endNear = min(endNear, len(steps) - 1 - i)
			if endNear < 3:
				continue
			for (cx, cy) in steps[i]:
				extra.append((cx + 1, cy))
				if rnd(10) < 3:
					extra.append((cx - 1, cy))
				wdt = bulges.get(cy, 0)
				for k in range(1, wdt + 1):
					extra.append((cx - k, cy))
					extra.append((cx + 1 + k, cy))
			steps[i] = steps[i] + extra
		for i in range(len(steps)):
			for c in steps[i]:
				if c[0] < 0 or c[0] >= w:
					continue
				if c not in rangeOf:
					rangeOf[c] = []
				rangeOf[c].append((r, i))
				cells.append(c)
		ranges.append({'steps': steps, 'cells': cells, 'kind': kind, 'ya': ya, 'yb': yb})
		for (cx, cy) in cells:
			if grid[cy][cx] != WATER:
				grid[cy][cx] = PEAK

	# ---- the passes: one or two rows wide, kept away from the coasts and from each other
	for r in range(nRanges):
		steps = ranges[r]['steps']
		cand = []
		ya = ranges[r]['ya']
		yb = ranges[r]['yb']
		for i in range(len(steps)):
			# no pass right beside an open end (you could just walk around)
			if (ya > 0 and i < 6) or (yb < h - 1 and i > len(steps) - 7):
				continue
			ok = True
			for (cx, cy) in steps[i]:
				if cx < 0 or cx >= w or grid[cy][cx] == WATER:
					ok = False
					break
				# not right next to the sea
				for yy in range(cy - 2, cy + 3):
					if yy < 0 or yy >= h:
						ok = False
						break
					if grid[yy][cx] == WATER:
						ok = False
						break
				if not ok:
					break
			if ok:
				cand.append(i)
		chosen = []
		tries = 0
		while len(chosen) < nPasses and cand and tries < 200:
			tries = tries + 1
			i = cand[rnd(len(cand))]
			far = True
			for j in chosen:
				if abs(i - j) < max(5, len(steps) // (nPasses + 2)):
					far = False
					break
			if far:
				chosen.append(i)
		for i in chosen:
			width = 1 + rnd(2)
			for k in range(i, i + width):
				if k >= len(steps):
					continue
				for (cx, cy) in steps[k]:
					if cx >= 0 and cx < w and grid[cy][cx] == PEAK:
						grid[cy][cx] = HILL
		ranges[r]['passes'] = chosen

	# ---- spurs: short ranges branching sideways from a main range into a valley (dead ends)
	for s in range(nSpurs):
		r = rnd(nRanges)
		steps = ranges[r]['steps']
		i = len(steps) // 4 + rnd(max(1, len(steps) // 2))
		(sx, sy) = steps[i][0]
		if grid[sy][sx] != PEAK:
			continue
		d = rnd(2) * 2 - 1
		length = max(3, int(spacing) - 6)
		x = sx
		y = sy
		for k in range(length):
			x = x + d
			if rnd(3) == 0:
				ny = y + rnd(3) - 1
				if ny != y and ny > 0 and ny < h - 1:
					if grid[ny][x] != WATER:
						grid[ny][x] = PEAK
					y = ny
			if x < 0 or x >= w or grid[y][x] == WATER:
				break
			# stop well short of the next range, so the valley stays open
			close = False
			for yy in range(y - 3, y + 4):
				for xx in range(x - 3, x + 4):
					for (rr, ii) in rangeOf.get((xx, yy), []):
						if rr != r:
							close = True
			if close:
				break
			grid[y][x] = PEAK

	# ---- foothills, a scattering of hills, a few lone peaks
	peakNear = {}
	for y in range(h):
		for x in range(w):
			if grid[y][x] == PEAK:
				for yy in range(y - 2, y + 3):
					for xx in range(x - 2, x + 3):
						d = max(abs(xx - x), abs(yy - y))
						key = (xx, yy)
						if key not in peakNear or d < peakNear[key]:
							peakNear[key] = d
	for y in range(h):
		for x in range(w):
			if grid[y][x] != LAND:
				continue
			d = peakNear.get((x, y), 9)
			roll = rnd(100)
			if d == 1 and roll < 45:
				grid[y][x] = HILL
			elif d == 2 and roll < 20:
				grid[y][x] = HILL
			elif roll < 6:
				grid[y][x] = HILL
			elif d > 3 and rnd(250) == 0:
				grid[y][x] = PEAK

	openContinent(grid, w, h)
	# tidy up: any scrap of land cut off from the continent goes back to the sea
	land = []
	for y in range(h):
		for x in range(w):
			if grid[y][x] != WATER:
				land.append((x, y))
	groups = components(land, w, h)
	for g in groups[1:]:
		for (x, y) in g:
			grid[y][x] = WATER

	# ---- the islands, in the ocean east of the continent
	def freeFor(x, y, gap, margin=2):
		if x < margin or x >= w - margin or y < margin or y >= h - margin:
			return False
		return not nearLand(grid, x, y, gap, w, h)

	def grow(seed, size, gap, margin=2):
		"Grow an island tile by tile from a seed, keeping 'gap' water tiles from other land."
		if not freeFor(seed[0], seed[1], gap, margin):
			return []
		cells = [seed]
		inside = {seed: 1}
		tries = 0
		while len(cells) < size and tries < size * 30:
			tries = tries + 1
			(x, y) = cells[rnd(len(cells))]
			(nx, ny) = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)][rnd(4)]
			if (nx, ny) in inside:
				continue
			# grow as a solid landmass: favour tiles that already touch several island tiles
			touching = 0
			for c in neighbors8(nx, ny, w, h):
				if c in inside:
					touching = touching + 1
			if len(cells) > 4 and touching < 3 and rnd(4) != 0:
				continue
			if nx < margin or nx >= w - margin or ny < margin or ny >= h - margin:
				continue
			bad = False
			for yy in range(ny - gap, ny + gap + 1):
				for xx in range(nx - gap, nx + gap + 1):
					if xx >= 0 and xx < w and yy >= 0 and yy < h and grid[yy][xx] != WATER and (xx, yy) not in inside:
						bad = True
						break
				if bad:
					break
			if bad:
				continue
			cells.append((nx, ny))
			inside[(nx, ny)] = 1
		# fill in any water left inside the island
		for k in range(2):
			add = []
			for c in cells:
				for (ax, ay) in neighbors8(c[0], c[1], w, h):
					if (ax, ay) in inside or grid[ay][ax] != WATER:
						continue
					around = 0
					for d in neighbors8(ax, ay, w, h):
						if d in inside:
							around = around + 1
					if around >= 5:
						add.append((ax, ay))
			for c in add:
				if c not in inside:
					inside[c] = 1
					cells.append(c)
		return cells

	# the large island hugs a corner of the ocean: two of its sides run along the map's edges
	bigSize = max(24, (w * h) // 60)
	top = rnd(2)
	cornerX = w - 1
	if top:
		cornerY = 0
	else:
		cornerY = h - 1
	isn = noiseGrid(w, h, 3, rnd)
	big = []
	for attempt in range(16):
		# radii along the two edges; their product sets the size (a quarter of an oval)
		b = math.sqrt(bigSize * 4.0 / math.pi / 1.25) * (0.95 + attempt * 0.02)
		a = b * (1.0 + rnd(5) / 10.0)
		if rnd(2):
			(a, b) = (b, a)
		cells = []
		for y in range(h):
			for x in range(w):
				dx = (cornerX - x) / a
				dy = abs(cornerY - y) / b
				r = math.sqrt(dx * dx + dy * dy) + (isn[y][x] - 0.5) * 0.35
				if r < 1.0 and freeFor(x, y, 3, 0):
					cells.append((x, y))
		# keep the piece that holds the corner
		if (cornerX, cornerY) in cells:
			for g in components(cells, w, h):
				if (cornerX, cornerY) in g:
					cells = g
					break
		else:
			cells = []
		big = cells
		if len(big) >= bigSize - 6:
			break
	for (x, y) in big:
		grid[y][x] = LAND
	for (x, y) in big:
		if rnd(100) < 18:
			grid[y][x] = HILL
	# the small islands, scattered over the rest of the ocean
	smalls = []
	oceanX0 = rx + 5
	tries = 0
	while len(smalls) < nSmall and tries < 800 and oceanX0 < w - 3:
		tries = tries + 1
		sx = oceanX0 + rnd(max(1, w - 3 - oceanX0))
		sy = 3 + rnd(h - 6)
		gap = 3
		if tries > 400:
			gap = 2      # a tight ocean: islands may sit a little closer (still separate)
		isl = grow((sx, sy), 3 + rnd(6), gap)
		if len(isl) >= 3:
			for (x, y) in isl:
				grid[y][x] = LAND
				if rnd(100) < 20:
					grid[y][x] = HILL
			smalls.append(isl)
	rangeCells = []
	for r in ranges:
		rangeCells.append(r['cells'])
	return {'grid': grid, 'ranges': rangeCells, 'big': big, 'smalls': smalls, 'top': top}

def openContinent(grid, w, h):
	"""Make sure every part of the continent can be reached on foot: if peaks have closed off a
	pocket of land, cut the shortest way through them (the cut becomes hills)."""
	for loop in range(30):
		walk = []
		for y in range(h):
			for x in range(w):
				if grid[y][x] == LAND or grid[y][x] == HILL:
					walk.append((x, y))
		groups = components(walk, w, h)
		if len(groups) <= 1:
			return
		main = {}
		for c in groups[0]:
			main[c] = 1
		# breadth-first search from the smaller pocket through peaks to the main land
		start = groups[-1]
		prev = {}
		frontier = []
		for c in start:
			prev[c] = None
			frontier.append(c)
		found = None
		while frontier and found is None:
			nxt = []
			for c in frontier:
				for n in neighbors8(c[0], c[1], w, h):
					if n in prev:
						continue
					t = grid[n[1]][n[0]]
					if n in main:
						prev[n] = c
						found = n
						break
					if t == PEAK:
						prev[n] = c
						nxt.append(n)
				if found is not None:
					break
			frontier = nxt
		if found is None:
			# cannot happen (the continent was one piece before the ranges); drop the pocket to be safe
			for c in start:
				grid[c[1]][c[0]] = WATER
			continue
		c = prev[found]
		while c is not None and grid[c[1]][c[0]] == PEAK:
			grid[c[1]][c[0]] = HILL
			c = prev[c]

# ---------------------------------------------------------------- climate
# The north is cold and the south is warm. Warmth runs from 0.0 at the northern edge to 1.0 at the
# southern edge. The warm south has a few large patches of desert; the rest of it is jungle.
TUNDRA = 'tundra'
SNOW = 'snow'
PLAINS = 'plains'
GRASS = 'grass'
DESERT = 'desert'

def warmth(y, h):
	return 1.0 - y / float(h - 1)

def climate(world, w, h, rnd):
	"""Terrain and the planned forests/jungle for every land tile. Stores 'terrain' (rows of names,
	None for water), 'desert' (tile -> 1) and 'plan' (tile -> 'forest', 'jungle' or 'oasis')."""
	g = world['grid']
	tn = noiseGrid(w, h, 5, rnd)
	fn = noiseGrid(w, h, 4, rnd)
	dn = noiseGrid(w, h, 3, rnd)
	# the desert patches: in the warm south, spaced apart, on the continent or the large island
	area = w * h
	nDesert = 2
	if area > 2300:
		nDesert = 3
	if area > 7000:
		nDesert = 4
	rad = max(3, min(w, h) // 9)
	cands = []
	for y in range(h):
		for x in range(w):
			if g[y][x] != WATER and warmth(y, h) >= 0.68:
				cands.append((x, y))
	centres = []
	tries = 0
	while len(centres) < nDesert and cands and tries < 300:
		tries = tries + 1
		c = cands[rnd(len(cands))]
		ok = True
		for d in centres:
			if max(abs(d[0] - c[0]), abs(d[1] - c[1])) < rad * 2 + 2:
				ok = False
				break
		if ok:
			centres.append(c)
	desert = {}
	rim = {}
	for (cx, cy) in centres:
		for y in range(cy - rad - 3, cy + rad + 4):
			for x in range(cx - rad - 3, cx + rad + 4):
				if x < 0 or x >= w or y < 0 or y >= h or g[y][x] == WATER:
					continue
				d = math.sqrt((x - cx) * (x - cx) + (y - cy) * (y - cy)) / float(rad)
				d = d + (dn[y][x] - 0.5) * 0.7
				if d < 1.0:
					desert[(x, y)] = 1
				elif d < 1.35:
					rim[(x, y)] = 1
	terrain = []
	plan = {}
	for y in range(h):
		row = []
		u = warmth(y, h)
		for x in range(w):
			if g[y][x] == WATER:
				row.append(None)
				continue
			v = tn[y][x]
			f = fn[y][x]
			roll = rnd(100)
			if (x, y) in desert:
				t = DESERT
			elif (x, y) in rim:
				t = PLAINS
			elif u < 0.12:
				t = TUNDRA
				if g[y][x] != LAND and roll < 40:
					t = SNOW
			elif u < 0.30:
				if v < (0.30 - u) / 0.18 * 0.9:
					t = TUNDRA
				elif v < 0.85:
					t = PLAINS
				else:
					t = GRASS
			elif u < 0.58:
				if v < 0.45:
					t = PLAINS
				else:
					t = GRASS
			else:
				if v < 0.33:
					t = PLAINS
				else:
					t = GRASS
			row.append(t)
			# forests and jungle
			if g[y][x] == PEAK:
				continue
			roll = rnd(100)
			if t == DESERT:
				if g[y][x] == LAND and roll < 4:
					plan[(x, y)] = 'oasis'
			elif u < 0.30:
				if t != SNOW and roll < 25 + int(f * 35):
					plan[(x, y)] = 'forest'
			elif u < 0.52:
				if roll < 12 + int(f * 28):
					plan[(x, y)] = 'forest'
			elif u < 0.62:
				if t == GRASS and roll < 15 + int(f * 25):
					plan[(x, y)] = 'jungle'
				elif roll < 12:
					plan[(x, y)] = 'forest'
			else:
				if (x, y) in rim:
					if roll < 8:
						plan[(x, y)] = 'forest'
				elif t == GRASS and roll < 40 + int(f * 45):
					plan[(x, y)] = 'jungle'
				elif t == PLAINS and roll < 15:
					plan[(x, y)] = 'forest'
		terrain.append(row)
	world['terrain'] = terrain
	world['desert'] = desert
	world['plan'] = plan
	return world

def mirror(world, w):
	"Flip the world east to west, so the ocean lies on the west."
	g = world['grid']
	for y in range(len(g)):
		g[y].reverse()
	def flip(cells):
		out = []
		for (x, y) in cells:
			out.append((w - 1 - x, y))
		return out
	world['ranges'] = [flip(c) for c in world['ranges']]
	world['big'] = flip(world['big'])
	world['smalls'] = [flip(c) for c in world['smalls']]
	return world

def valleys(world, w, h):
	"The continent's valleys: its land split by the full mountain ranges (pass tiles count as range)."
	g = world['grid']
	block = {}
	for cells in world['ranges']:
		for c in cells:
			block[c] = 1
	island = {}
	for c in world['big']:
		island[c] = 1
	for isl in world['smalls']:
		for c in isl:
			island[c] = 1
	land = []
	for y in range(h):
		for x in range(w):
			if g[y][x] != WATER and g[y][x] != PEAK and (x, y) not in block and (x, y) not in island:
				land.append((x, y))
	groups = components(land, w, h)
	out = []
	for grp in groups:
		if len(grp) >= 12:
			out.append(grp)
	return out

def placeSources(world, w, h, rnd, okTile):
	"""Choose the mana source tiles. okTile(x, y) says whether a tile may hold a source.
	Returns (list of (x, y, type), island type)."""
	want = max(6, min(24, (w * h) // 150))
	islandType = rnd(NUM_SOURCE_TYPES)
	others = []
	for t in range(NUM_SOURCE_TYPES):
		if t != islandType:
			others.append(t)
	# shuffle the four continent types
	i = len(others) - 1
	while i > 0:
		j = rnd(i + 1)
		tmp = others[i]
		others[i] = others[j]
		others[j] = tmp
		i = i - 1
	placed = []

	def spread(cands, minGap):
		"The candidate farthest from every source already placed (out of a random sample)."
		best = None
		bestD = -1
		n = len(cands)
		for k in range(min(40, n)):
			c = cands[rnd(n)]
			d = 999
			for (px, py, pt) in placed:
				dd = max(abs(px - c[0]), abs(py - c[1]))
				if dd < d:
					d = dd
			if d > bestD:
				bestD = d
				best = c
		if best is None or bestD < minGap:
			return None
		return best

	# -- the island-only type: one on the large island first, then the small islands, largest first
	nIsland = max(2, int(want / 5.0 + 0.5))
	pools = []
	bigC = [c for c in world['big'] if okTile(c[0], c[1])]
	if bigC:
		pools.append(bigC)
	smalls = world['smalls'][:]
	smalls.sort(key=lambda s: -len(s))
	for s in smalls:
		sc = [c for c in s if okTile(c[0], c[1])]
		if sc:
			pools.append(sc)
	k = 0
	misses = 0
	while k < nIsland and pools and misses < len(pools) * 3:
		pool = pools[k % len(pools)]
		c = spread(pool, 3)
		if c is None:
			misses = misses + 1
			k = k + 1
			continue
		placed.append((c[0], c[1], islandType))
		pool.remove(c)
		k = k + 1
	nOnIslands = len(placed)
	# -- the continent: the other four types, shared out over the valleys by size
	vals = valleys(world, w, h)
	vcands = []
	total = 0
	for v in vals:
		cc = [c for c in v if okTile(c[0], c[1])]
		vcands.append(cc)
		total = total + len(cc)
	need = want - nOnIslands
	counts = []
	if total > 0:
		rema = []
		got = 0
		for i in range(len(vcands)):
			exact = need * len(vcands[i]) / float(total)
			counts.append(int(exact))
			got = got + int(exact)
			rema.append((exact - int(exact), i))
		rema.sort()
		rema.reverse()
		for (fr, i) in rema:
			if got >= need:
				break
			counts[i] = counts[i] + 1
			got = got + 1
	contNodes = []
	for i in range(len(vcands)):
		for n in range(counts[i]):
			c = spread(vcands[i], 2)
			if c is None:
				break
			vcands[i].remove(c)
			placed.append((c[0], c[1], -1))
			contNodes.append(len(placed) - 1)
	# types for the continent: dealt out in turn, valley by valley, so every valley gets a mix
	t = rnd(len(others))
	for idx in contNodes:
		(x, y, dummy) = placed[idx]
		placed[idx] = (x, y, others[t % len(others)])
		t = t + 1
	return (placed, islandType)

# ---------------------------------------------------------------- the game's map script functions
_world = {}

def _dice():
	d = gc.getGame().getMapRand()
	def rnd(n):
		if n <= 1:
			return 0
		return d.get(n, "Sundered Realm")
	return rnd

def generatePlotTypes():
	NiTextOut("Raising the Sundered Realm ...")
	m = CyMap()
	w = m.getGridWidth()
	h = m.getGridHeight()
	rnd = _dice()
	world = buildWorld(w, h, rnd)
	world['west'] = rnd(2)
	if world['west']:
		mirror(world, w)
	world['lakes'] = placeLake(world, w, h, rnd)          # 10.21
	world['rivers'] = planRivers(world, w, h, rnd)
	_world.clear()
	_world.update(world)
	types = []
	conv = {WATER: PlotTypes.PLOT_OCEAN, LAND: PlotTypes.PLOT_LAND, HILL: PlotTypes.PLOT_HILLS, PEAK: PlotTypes.PLOT_PEAK}
	g = world['grid']
	for y in range(h):
		for x in range(w):
			types.append(conv[g[y][x]])
	return types

def generateTerrainTypes():
	NiTextOut("Generating Terrain (Sundered Realm) ...")
	m = CyMap()
	w = m.getGridWidth()
	h = m.getGridHeight()
	if not _world:
		terrainGen = CvMapGeneratorUtil.TerrainGenerator()
		return terrainGen.generateTerrain()
	climate(_world, w, h, _dice())
	ids = {}
	for (name, key) in ((TUNDRA, "TERRAIN_TUNDRA"), (SNOW, "TERRAIN_SNOW"), (PLAINS, "TERRAIN_PLAINS"),
	                    (GRASS, "TERRAIN_GRASS"), (DESERT, "TERRAIN_DESERT")):
		ids[name] = gc.getInfoTypeForString(key)
	out = []
	for y in range(h):
		for x in range(w):
			p = m.plot(x, y)
			t = _world['terrain'][y][x]
			if p.isWater() or t is None:
				out.append(p.getTerrainType())
			else:
				out.append(ids[t])
	return out

def addFeatures():
	"Forests in the cold north, jungle in the warm south, oases and flood plains in the deserts. No ice."
	NiTextOut("Adding Features (Sundered Realm) ...")
	m = CyMap()
	if not _world or 'plan' not in _world:
		featureGen = CvMapGeneratorUtil.FeatureGenerator()
		featureGen.addFeatures()
	else:
		ids = {'forest': gc.getInfoTypeForString("FEATURE_FOREST"),
		       'jungle': gc.getInfoTypeForString("FEATURE_JUNGLE"),
		       'oasis': gc.getInfoTypeForString("FEATURE_OASIS")}
		iFlood = gc.getInfoTypeForString("FEATURE_FLOOD_PLAINS")
		for ((x, y), f) in _world['plan'].items():
			p = m.plot(x, y)
			iF = ids.get(f, -1)
			if iF != -1 and p.getFeatureType() == -1 and p.canHaveFeature(iF):
				p.setFeatureType(iF, -1)
		# flood plains along desert rivers (the rivers are laid down before the features)
		if iFlood != -1:
			for key in _world['desert'].keys():
				p = m.plot(key[0], key[1])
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

SPIRE_TAG = "AOA_SPIRE"     # 11.1: Ashen Spire, the barbarian city the mod founds on the large island

def spireSpot(world, w, h, placed):
	"""11.1: the tile for Ashen Spire: on the large island, as far from its shore as possible
	(so its riders have room), never on a peak or a mana source or right beside one."""
	big = {}
	for c in world.get('big', []):
		big[c] = 1
	if not big:
		return None
	g = world['grid']
	near = {}
	for (x, y, t) in placed:
		for dx in (-1, 0, 1):
			for dy in (-1, 0, 1):
				near[(x + dx, y + dy)] = 1
	best = None
	close = []
	for (x, y) in big.keys():
		if g[y][x] == WATER or g[y][x] == PEAK or (x, y) in near:
			continue
		if x < 2 or y < 2 or x > w - 3 or y > h - 3:
			continue      # not against the map's edge
		# distance to the nearest tile that is not the island (the map's edge counts too: no city against it)
		d = 99
		for r in range(1, 8):
			hit = 0
			for dx in range(-r, r + 1):
				for dy in range(-r, r + 1):
					if max(abs(dx), abs(dy)) != r:
						continue
					xx = x + dx
					yy = y + dy
					if xx < 0 or yy < 0 or xx >= w or yy >= h or (xx, yy) not in big:
						hit = 1
			if hit:
				d = r
				break
		# two or three tiles from the shore and the map edge: room for the riders, still reachable
		if d >= 2:
			best = best or []
			best.append((x, y))
		elif d >= 1:
			close.append((x, y))
	# a small island (tiny maps) may have no tile two steps from the shore: take the best of the rest
	return best or close or None

SPIRE_FOOD = ("BONUS_WHEAT", "BONUS_CORN", "BONUS_RICE", "BONUS_PIG", "BONUS_COW", "BONUS_SHEEP", "BONUS_DEER")
SPIRE_SEAFOOD = ("BONUS_FISH", "BONUS_CLAM", "BONUS_CRAB")
SPIRE_STRATEGIC = ("BONUS_COPPER", "BONUS_IRON", "BONUS_HORSE")
SPIRE_LUXURY = ("BONUS_GOLD", "BONUS_SILVER", "BONUS_GEMS", "BONUS_WINE", "BONUS_SILK", "BONUS_DYE", "BONUS_INCENSE",
                "BONUS_SPICES", "BONUS_FUR", "BONUS_IVORY", "BONUS_SUGAR")
SPIRE_WANT = (("food", 2), ("strategic", 1), ("luxury", 1))     # a good city spot, not a jackpot

def spireRing(m, spot):
	"The tiles a city on this spot can work (radius 2, no corners)."
	out = []
	for dx in range(-2, 3):
		for dy in range(-2, 3):
			if abs(dx) == 2 and abs(dy) == 2:
				continue
			q = m.plot(spot[0] + dx, spot[1] + dy)
			if not q.isNone():
				out.append(q)
	return out

def inRing(spot, x, y):
	dx = abs(x - spot[0])
	dy = abs(y - spot[1])
	return max(dx, dy) <= 2 and not (dx == 2 and dy == 2) and (dx, dy) != (0, 0)

def spireBest(m, cands, placed, islandType):
	"11.1: of the candidate spots, the best city site: the island's own mana source in reach first, then resources, food, fresh water."
	if not cands:
		return None
	best = None
	bestS = -999
	for spot in cands:
		p = m.plot(spot[0], spot[1])
		sc = 0
		for (x, y, t) in placed:
			if t == islandType and inRing(spot, x, y):
				sc = sc + 40
				break
		if p.isRiver() or p.isFreshWater():
			sc = sc + 4
		if p.isHills():
			sc = sc + 2
		for q in spireRing(m, spot):
			if q.isPeak():
				sc = sc - 1
				continue
			if q.getBonusType(-1) != -1:
				sc = sc + 3
			sc = sc + q.calculateNatureYield(YieldTypes.YIELD_FOOD, -1, False)
		if sc > bestS:
			bestS = sc
			best = spot
	return best

def spireMana(m, spot, placed, islandType, okTile):
	"""11.1: Ashen Spire works one of the island-only mana sources. If none is in reach, move the large
	island's one to a free tile two steps from the city. Returns the (possibly changed) list."""
	for (x, y, t) in placed:
		if t == islandType and inRing(spot, x, y):
			return placed
	big = {}
	for c in _world.get('big', []):
		big[c] = 1
	pick = -1
	for k in range(len(placed)):
		(x, y, t) = placed[k]
		if t == islandType and (x, y) in big:
			pick = k
			break
	spots = []
	for q in spireRing(m, spot):
		(x, y) = (q.getX(), q.getY())
		if max(abs(x - spot[0]), abs(y - spot[1])) != 2 or (x, y) not in big or not okTile(x, y):
			continue
		taken = 0
		for (px, py, pt) in placed:
			if max(abs(px - x), abs(py - y)) < 2:
				taken = 1
		if not taken:
			spots.append((x, y))
	if not spots:
		return placed
	(x, y) = spots[_dice()(len(spots))]
	out = placed[:]
	if pick >= 0:
		out[pick] = (x, y, islandType)
	else:
		out.append((x, y, islandType))
	return out

def spireRiver(m, spot, w, h):
	"""11.1: if the large island has no river, run one from Ashen Spire's tile to the sea (the longest
	short way, up to 10 steps), so the city has fresh water. Same tile-edge rules as the mainland rivers."""
	big = {}
	for c in _world.get('big', []):
		big[c] = 1
	for (x, y) in big.keys():
		if m.plot(x, y).isRiver():
			return
	def land(x, y):
		if (x, y) not in big:
			return 0
		q = m.plot(x, y)
		if q.isNone() or q.isWater():
			return 0
		if q.isPeak():
			return 2
		return 1
	def sea(i, j):
		for (x, y) in ((i - 1, j - 1), (i, j - 1), (i - 1, j), (i, j)):
			q = m.plot(x, y)
			if not q.isNone() and q.isWater() and not q.isLake():
				return True
		return False
	def edgeTiles(i, j, k):
		if k == 0:
			return ((i, j - 1), (i, j))
		if k == 1:
			return ((i - 1, j - 1), (i - 1, j))
		if k == 2:
			return ((i - 1, j), (i, j))
		return ((i - 1, j - 1), (i, j - 1))
	STEP = ((1, 0), (-1, 0), (0, 1), (0, -1))
	rnd = _dice()
	(sx, sy) = spot
	start = [(sx, sy), (sx + 1, sy), (sx, sy + 1), (sx + 1, sy + 1)]
	prev = {}
	dist = {}
	todo = []
	for c in start:
		dist[c] = 0
		todo.append(c)
	ends = []
	while todo:
		c = todo.pop(0)
		if dist[c] > 0 and sea(c[0], c[1]):
			ends.append(c)
			continue          # a river ends where it meets the sea
		if dist[c] >= 10:
			continue
		ks = [0, 1, 2, 3]
		for n in range(3, 0, -1):
			r = rnd(n + 1)
			(ks[n], ks[r]) = (ks[r], ks[n])
		for k in ks:
			(a, b) = edgeTiles(c[0], c[1], k)
			la = land(a[0], a[1])
			lb = land(b[0], b[1])
			if la == 0 or lb == 0 or (la == 2 and lb == 2):
				continue
			nc = (c[0] + STEP[k][0], c[1] + STEP[k][1])
			if nc in dist:
				continue
			dist[nc] = dist[c] + 1
			prev[nc] = c
			todo.append(nc)
	if not ends:
		return
	far = 0
	for c in ends:
		if dist[c] > far:
			far = dist[c]
	pool = [c for c in ends if dist[c] >= far - 1]
	c = pool[rnd(len(pool))]
	path = [c]
	while c in prev:
		c = prev[c]
		path.append(c)
	path.reverse()
	dirs = {'E': CardinalDirectionTypes.CARDINALDIRECTION_EAST,
	        'W': CardinalDirectionTypes.CARDINALDIRECTION_WEST,
	        'N': CardinalDirectionTypes.CARDINALDIRECTION_NORTH,
	        'S': CardinalDirectionTypes.CARDINALDIRECTION_SOUTH}
	for idx in range(len(path) - 1):
		(i, j) = path[idx]
		(ni, nj) = path[idx + 1]
		if ni == i + 1:
			m.plot(i, j).setNOfRiver(True, dirs['E'])
		elif ni == i - 1:
			m.plot(i - 1, j).setNOfRiver(True, dirs['W'])
		elif nj == j + 1:
			m.plot(i - 1, j).setWOfRiver(True, dirs['N'])
		else:
			m.plot(i - 1, j - 1).setWOfRiver(True, dirs['S'])

def spireKind(b):
	"food / strategic / luxury / None for a resource."
	t = gc.getBonusInfo(b).getType()
	if t in SPIRE_FOOD or t in SPIRE_SEAFOOD:
		return "food"
	if t in SPIRE_STRATEGIC:
		return "strategic"
	if t in SPIRE_LUXURY or gc.getBonusInfo(b).getHappiness() > 0:
		return "luxury"
	return None

def spireResources(m, spot):
	"11.1: Ashen Spire gets at least 2 food, 1 strategic and 1 luxury resource in reach (added only where missing, on land that fits)."
	ring = spireRing(m, spot)
	have = {"food": 0, "strategic": 0, "luxury": 0}
	for q in ring:
		b = q.getBonusType(-1)
		if b != -1:
			k = spireKind(b)
			if k:
				have[k] = have[k] + 1
	lists = {"food": SPIRE_FOOD, "strategic": SPIRE_STRATEGIC, "luxury": SPIRE_LUXURY}
	rnd = _dice()
	for (kind, want) in SPIRE_WANT:
		tries = 0
		while have[kind] < want and tries < 80:
			tries = tries + 1
			q = ring[rnd(len(ring))]
			if (q.getX(), q.getY()) == spot or q.isWater() or q.getBonusType(-1) != -1 or q.getScriptData():
				continue
			names = lists[kind]
			b = gc.getInfoTypeForString(names[rnd(len(names))])
			if b != -1 and q.canHaveBonus(b, True):
				q.setBonusType(b)
				have[kind] = have[kind] + 1

def afterGeneration():
	"Mark the mana source tiles for the mod."
	try:
		m = CyMap()
		w = m.getGridWidth()
		h = m.getGridHeight()
		if not _world:
			return
		def okTile(x, y):
			p = m.plot(x, y)
			if p.isNone() or p.isWater() or p.isPeak() or p.isCity():
				return False
			if p.getBonusType(-1) != -1 or p.getImprovementType() != -1:
				return False
			return True
		(placed, islandType) = placeSources(_world, w, h, _dice(), okTile)
		spire = spireBest(m, spireSpot(_world, w, h, placed), placed, islandType)
		if spire is not None:
			placed = spireMana(m, spire, placed, islandType, okTile)
		for (x, y, t) in placed:
			m.plot(x, y).setScriptData(SOURCE_TAG + str(t))
		if spire is not None:
			m.plot(spire[0], spire[1]).setScriptData(SPIRE_TAG)
			spireRiver(m, spire, w, h)
			spireResources(m, spire)
	except:
		import traceback
		traceback.print_exc()


# ---- 10.21: starting spots ------------------------------------------------------------------------
# The game's own start finder ranks spots by how far they are from the other civilizations, which
# pushes everyone into the corners. So the map plans every start itself, once, before the first civ
# is placed: one share of the civs in each lane between the mountain ranges (inland lane, middle lanes,
# coastal lane; 7 civs in 4 lanes go 2, 2, 1, 2 or 2, 1, 2, 2), each lane's starts spread evenly north to south. Every start keeps at least 7 tiles from the
# map's edges and 5 from the coast, and civs keep apart from each other.
# Plain lists only, so it can be checked outside the game.

START_EDGE = 7       # tiles from any edge of the map near a corner
START_SIDE = 5       # tiles from an edge away from the corners (12+ tiles from the other edges)
START_COAST = 5      # tiles from the sea (a lake does not count)

def edgeOk(x, y, w, h, edge):
	"""At least 'edge' tiles from every edge; along an edge but well away from the corners, START_SIDE
	(or 'edge', if that is smaller) is enough."""
	ex = min(x, w - 1 - x)
	ey = min(y, h - 1 - y)
	if min(ex, ey) >= edge:
		return True
	side = min(edge, START_SIDE)
	if ex < edge and ex >= side and ey >= 12:
		return True
	if ey < edge and ey >= side and ex >= 12:
		return True
	return False

def waterDistance(grid, w, h, skip=None):
	"Tiles from each tile to the nearest water (counting diagonal steps as one); tiles in 'skip' (lakes) do not count."
	big = w + h
	dist = []
	for y in range(h):
		dist.append([big] * w)
	queue = []
	for y in range(h):
		for x in range(w):
			if grid[y][x] == WATER and (skip is None or (x, y) not in skip):
				dist[y][x] = 0
				queue.append((x, y))
	i = 0
	while i < len(queue):
		(x, y) = queue[i]
		i = i + 1
		d = dist[y][x] + 1
		for dy in (-1, 0, 1):
			for dx in (-1, 0, 1):
				nx = x + dx
				ny = y + dy
				if nx >= 0 and nx < w and ny >= 0 and ny < h and dist[ny][nx] > d:
					dist[ny][nx] = d
					queue.append((nx, ny))
	return dist

def rangeLines(ranges, h):
	"For each mountain range, its middle x on every row (rows it does not reach use its average x), west to east."
	pairs = []
	for cells in ranges:
		rows = {}
		total = 0.0
		for (x, y) in cells:
			if y not in rows:
				rows[y] = []
			rows[y].append(x)
			total = total + x
		avg = total / max(1, len(cells))
		line = []
		for y in range(h):
			if y in rows:
				line.append((min(rows[y]) + max(rows[y])) / 2.0)
			else:
				line.append(avg)
		pairs.append((avg, line))
	pairs.sort()
	out = []
	for (a, line) in pairs:
		out.append(line)
	return out

def laneShares(n, sizes, rnd=None):
	"""How many civs go in each lane (inland lane first, coastal lane last): as even as possible (7 civs,
	4 lanes: two per lane, one lane with one). The coastal lane gets its full share when it has the room;
	the lane that comes up short is picked at random. A lane with too little good land (fewer than 15
	tiles per civ) hands its civs to the roomiest lanes."""
	L = len(sizes)
	share = [n // L] * L
	extra = n - (n // L) * L
	order = [L - 1]                  # the coast first, then the others in random order
	others = list(range(L - 1))
	while others:
		if rnd is None:
			i = 0
		else:
			i = rnd(len(others))
		order.append(others.pop(i))
	for i in range(extra):
		share[order[i]] = share[order[i]] + 1
	roomy = []
	for k in range(L):
		roomy.append((sizes[k], k))
	roomy.sort()
	roomy.reverse()
	spare = 0
	for k in range(L):
		cap = sizes[k] // 15
		if share[k] > cap:
			spare = spare + share[k] - cap
			share[k] = cap
	while spare > 0:
		best = None
		for (sz, k) in roomy:
			room = sz // 15 - share[k]
			if room > 0 and (best is None or sz / float(share[k] + 1) > best[0]):
				best = (sz / float(share[k] + 1), k)
		if best is None:
			share[roomy[0][1]] = share[roomy[0][1]] + spare
			break
		share[best[1]] = share[best[1]] + 1
		spare = spare - 1
	return share

def planStarts(world, w, h, n, quality, blocked, rnd=None):
	"""Pick n starting spots, a share in each lane between the mountain ranges (7 civs, 4 lanes: two per
	lane, one lane with one), each lane's starts spread evenly from north to south.
	quality(x, y) rates a spot; blocked(x, y) rules one out (mana sources and the like).
	Returns a list of (x, y)."""
	grid = world['grid']
	if n <= 0:
		return []
	lakes = {}
	for c in world.get('lakes', []):
		lakes[c] = 1
	wd = waterDistance(grid, w, h, lakes)
	west = world.get('west', 0)      # 1: the ocean is on the west, so the inland side is the east
	island = {}
	for c in world.get('big', []):
		island[c] = 1
	for isl in world.get('smalls', []):
		for c in isl:
			island[c] = 1

	def peaksNear(x, y):
		c = 0
		for dy in range(-2, 3):
			for dx in range(-2, 3):
				xx = x + dx
				yy = y + dy
				if xx >= 0 and xx < w and yy >= 0 and yy < h and grid[yy][xx] == PEAK:
					c = c + 1
		return c

	def okSpot(x, y, edge, coast):
		if not edgeOk(x, y, w, h, edge):
			return False
		g = grid[y][x]
		if g == WATER or g == PEAK or (x, y) in island:
			return False
		if wd[y][x] < coast:
			return False
		if blocked(x, y) or peaksNear(x, y) > 3:
			return False
		return True

	spacing = max(8, int(0.6 * math.sqrt(w * h / float(n))))
	# the lanes between the mountain ranges, numbered from the inland side to the coast
	lines = rangeLines(world['ranges'], h)
	L = len(lines) + 1
	def lane(x, y):
		k = 0
		for line in lines:
			if x > line[y]:
				k = k + 1
		if west:
			k = L - 1 - k
		return k
	sizes = [0] * L
	for y in range(h):
		for x in range(w):
			if okSpot(x, y, START_EDGE, START_COAST):
				sizes[lane(x, y)] = sizes[lane(x, y)] + 1
	shares = laneShares(n, sizes, rnd)
	def jitter(span):
		if rnd is None:
			return 0.0
		return (rnd(201) - 100) / 100.0 * span
	targets = []
	for c in range(L):
		k = shares[c]
		# two in a lane sit about a third and two thirds of the way down, one sits halfway, three at a
		# quarter, half and three quarters; lanes with the same count are nudged the other way from
		# their neighbours, so the starts stagger instead of lining up
		shift = 0.0
		if k >= 2:
			shift = 0.06
			if c % 2:
				shift = -shift
		for i in range(k):
			fy = (i + 1) / float(k + 1) + shift + jitter(0.05)
			fy = max(0.1, min(0.9, fy))
			targets.append((c, fy))

	tiers = [(START_EDGE, START_COAST), (START_EDGE, 4), (START_EDGE, 3), (6, 3), (5, 2)]
	chosen = []

	def gapTo(x, y):
		d = 9999
		for (cx, cy) in chosen:
			d = min(d, max(abs(cx - x), abs(cy - y)))
		return d

	for (c, fy) in targets:
		best = None
		for (edge, coast) in tiers[:1]:     # near the plan only with the full rules; otherwise see below
			y0 = START_SIDE
			y1 = h - 1 - START_SIDE
			ty = y0 + fy * (y1 - y0)
			row = int(round(ty))
			# aim for the middle of the lane's good land on that row
			xs = []
			for dy in (0, 1, -1, 2, -2, 3, -3):
				yy = row + dy
				if yy >= 0 and yy < h:
					for x in range(w):
						if lane(x, yy) == c and okSpot(x, yy, edge, coast):
							xs.append(x)
					if xs:
						break
			if not xs:
				continue
			xs.sort()
			tx = xs[min(len(xs) - 1, max(0, int(len(xs) * (0.5 + jitter(0.2)))))]
			for r in (5, 8, 12):
				gap = spacing
				while best is None and gap >= spacing - 3:
					bestV = None
					for y in range(max(0, row - r), min(h, row + r + 1)):
						for x in range(max(0, int(tx) - r), min(w, int(tx) + r + 1)):
							if lane(x, y) != c or not okSpot(x, y, edge, coast) or gapTo(x, y) < gap:
								continue
							v = quality(x, y) - 1.2 * math.sqrt((x - tx) * (x - tx) + (y - ty) * (y - ty))
							if bestV is None or v > bestV:
								bestV = v
								best = (x, y)
					gap = gap - 1
				if best is not None:
					break
			if best is not None:
				break
		if best is not None:
			chosen.append(best)

	# anyone without a spot near the plan: the best spot anywhere that keeps the rules and apart
	for (edge, coast) in tiers:
		gap = spacing
		while len(chosen) < n and gap >= 5:
			bestV = None
			best = None
			for y in range(h):
				for x in range(w):
					if not okSpot(x, y, edge, coast) or gapTo(x, y) < gap:
						continue
					v = quality(x, y) + min(gapTo(x, y), 2 * spacing) * 0.5
					if bestV is None or v > bestV:
						bestV = v
						best = (x, y)
			if best is None:
				gap = gap - 1
			else:
				chosen.append(best)
		if len(chosen) >= n:
			break
	return chosen

def gridQuality(world, w, h):
	"A start's worth from the map plan alone: open land and good terrain nearby."
	grid = world['grid']
	terr = world.get('terrain')
	def q(x, y):
		v = 0.0
		for dy in range(-2, 3):
			for dx in range(-2, 3):
				xx = x + dx
				yy = y + dy
				if xx < 0 or xx >= w or yy < 0 or yy >= h:
					continue
				g = grid[yy][xx]
				if g == WATER or g == PEAK:
					continue
				v = v + 1.0
				if g == HILL:
					v = v + 0.3
				if terr is not None:
					t = terr[yy][xx]
					if t == GRASS or t == PLAINS:
						v = v + 0.5
					elif t == DESERT or t == SNOW:
						v = v - 0.7
					elif t == TUNDRA:
						v = v - 0.3
		return v
	return q

# ---- 10.21: an upland lake, fed by a river from the mountains --------------------------------
# Both are planned on plain lists (testable outside the game): the lake becomes water in the plot types,
# the rivers are laid along tile edges in addRivers.

def placeLake(world, w, h, rnd):
	"One lake of 4 to 7 tiles in a valley just below a mountain range, well inland. Returns its tiles."
	grid = world['grid']
	block = {}
	for cells in world['ranges']:
		for c in cells:
			for dy in (-1, 0, 1):
				for dx in (-1, 0, 1):
					block[(c[0] + dx, c[1] + dy)] = 1      # never against a range (keeps every pass open)
	island = {}
	for c in world['big']:
		island[c] = 1
	for isl in world['smalls']:
		for c in isl:
			island[c] = 1
	wd = waterDistance(grid, w, h)

	def peakDist(x, y, r):
		for d in range(1, r + 1):
			for dy in range(-d, d + 1):
				for dx in range(-d, d + 1):
					xx = x + dx
					yy = y + dy
					if xx >= 0 and xx < w and yy >= 0 and yy < h and grid[yy][xx] == PEAK:
						return d
		return r + 1

	def fits(x, y):
		if x < 8 or y < 8 or x >= w - 8 or y >= h - 8:
			return False
		if grid[y][x] == WATER or grid[y][x] == PEAK or (x, y) in block or (x, y) in island:
			return False
		return wd[y][x] >= 9

	cands = []
	for y in range(h):
		for x in range(w):
			if fits(x, y) and peakDist(x, y, 5) <= 4:
				cands.append((x, y))
	if not cands:
		return []
	seed = cands[rnd(len(cands))]
	size = 4 + rnd(4)
	cells = [seed]
	have = {seed: 1}
	tries = 0
	while len(cells) < size and tries < 60:
		tries = tries + 1
		(x, y) = cells[rnd(len(cells))]
		(dx, dy) = ((1, 0), (-1, 0), (0, 1), (0, -1))[rnd(4)]
		c = (x + dx, y + dy)
		if c not in have and fits(c[0], c[1]):
			have[c] = 1
			cells.append(c)
	for (x, y) in cells:
		grid[y][x] = WATER
	return cells

def planRivers(world, w, h, rnd):
	"""A river from the nearest mountains into the lake (the game adds its own rivers to the sea; set
	nSea to add more of ours). Each river is a list of tile edges:
	('N', x, y, 'E' or 'W') - along the south side of tile x,y, flowing east or west;
	('W', x, y, 'N' or 'S') - along the east side of tile x,y, flowing north or south."""
	grid = world['grid']
	lake = {}
	for c in world.get('lakes', []):
		lake[c] = 1
	ocean = waterDistance(grid, w, h, lake)

	def tile(x, y):
		if x < 0 or y < 0 or x >= w or y >= h:
			return None
		return grid[y][x]

	def corners4(i, j):
		return ((i - 1, j - 1), (i, j - 1), (i - 1, j), (i, j))

	innerEast = world.get('west') and 1 or 0       # the sea is west, so the inland edge is east
	def touches(i, j, want):
		if type(want) == type(()):
			return (i, j) == want
		if want == 'inner':
			if (innerEast and i >= w - 3) or (not innerEast and i <= 3):
				return True
			want = 'lake'
		for (x, y) in corners4(i, j):
			t = tile(x, y)
			if t == WATER:
				if want == 'sea' and (x, y) not in lake:
					return True
				if want == 'lake' and (x, y) in lake:
					return True
		return False

	def edgeTiles(i, j, k):
		"The two tiles beside the edge from corner (i, j) in direction k (0 E, 1 W, 2 N, 3 S)."
		if k == 0:
			return ((i, j - 1), (i, j))
		if k == 1:
			return ((i - 1, j - 1), (i - 1, j))
		if k == 2:
			return ((i - 1, j), (i, j))
		return ((i - 1, j - 1), (i, j - 1))

	STEP = ((1, 0), (-1, 0), (0, 1), (0, -1))
	# 10.22: a lumpy cost field, so the cheapest way to the sea bends instead of running in straight lines
	bump = []
	for j in range(h + 1):
		bump.append([rnd(100) / 100.0 for i in range(w + 1)])
	for rep in range(3):
		nb = []
		for j in range(h + 1):
			row = []
			for i in range(w + 1):
				tot = 0.0
				cnt = 0
				for (dx, dy) in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
					if i + dx >= 0 and i + dx <= w and j + dy >= 0 and j + dy <= h:
						tot = tot + bump[j + dy][i + dx]
						cnt = cnt + 1
				row.append(tot / cnt)
			nb.append(row)
		bump = nb
	used = {}            # corners near rivers already laid, so rivers keep apart

	def route(src, want, maxLen):
		"Cheapest wandering path from corner src to a corner touching the sea (or the lake)."
		best = {src: 0.0}
		prev = {}
		heap = [(0.0, src, 0)]
		while heap:
			# take the cheapest open corner (a plain list: the searches are short, and no module needed)
			k0 = 0
			for kk in range(1, len(heap)):
				if heap[kk][0] < heap[k0][0]:
					k0 = kk
			(cost, c, steps) = heap.pop(k0)
			if cost > best.get(c, 1e9):
				continue
			if steps > 0 and touches(c[0], c[1], want):
				path = [c]
				while c in prev:
					c = prev[c]
					path.append(c)
				path.reverse()
				return path
			if steps >= maxLen:
				continue
			for k in range(4):
				(a, b) = edgeTiles(c[0], c[1], k)
				ta = tile(a[0], a[1])
				tb = tile(b[0], b[1])
				if ta is None or tb is None or ta == WATER or tb == WATER:
					continue
				if ta == PEAK and tb == PEAK:
					continue
				nc = (c[0] + STEP[k][0], c[1] + STEP[k][1])
				if nc in used:
					continue
				step = 0.4 + 6.0 * abs(bump[nc[1]][nc[0]] - 0.5) + rnd(6) / 10.0
				if ta == PEAK or tb == PEAK:
					if steps > 2:
						step = step + 2.5      # leave the mountains behind after the first few steps
				nCost = cost + step
				if nCost < best.get(nc, 1e9):
					best[nc] = nCost
					prev[nc] = c
					heap.append((nCost, nc, steps + 1))
		return None

	def toEdges(path):
		out = []
		for idx in range(len(path) - 1):
			(i, j) = path[idx]
			(ni, nj) = path[idx + 1]
			if ni == i + 1:
				out.append(('N', i, j, 'E'))
			elif ni == i - 1:
				out.append(('N', i - 1, j, 'W'))
			elif nj == j + 1:
				out.append(('W', i - 1, j, 'N'))
			else:
				out.append(('W', i - 1, j - 1, 'S'))
		return out

	def mark(path):
		for (i, j) in path:
			for dy in range(-2, 3):
				for dx in range(-2, 3):
					used[(i + dx, j + dy)] = 1

	# river sources: corners at the foot of a mountain, at least a few tiles from the sea
	srcs = []
	for j in range(4, h - 3):
		for i in range(4, w - 3):
			pk = 0
			land = 0
			for (x, y) in corners4(i, j):
				t = tile(x, y)
				if t == PEAK:
					pk = pk + 1
				elif t is not None and t != WATER:
					land = land + 1
			if pk >= 1 and land >= 2 and ocean[j][i] >= 5 and ocean[j][i] <= 18:
				srcs.append((i, j))
	rivers = []
	nSea = max(2, h // 16)      # 10.22: our own rivers from the mountains to the sea (3 on a standard map)
	bands = []
	for b in range(nSea):
		bands.append((4 + b * (h - 8) // nSea, 4 + (b + 1) * (h - 8) // nSea))
	order = list(range(nSea))
	for (y0, y1) in bands:
		pool = []
		for (i, j) in srcs:
			if j >= y0 and j < y1:
				pool.append((i, j))
		for attempt in range(12):
			if not pool:
				break
			src = pool[rnd(len(pool))]
			if src in used:
				continue
			path = route(src, 'sea', 45)
			if path is not None and len(path) >= 6:
				rivers.append(toEdges(path))
				mark(path)
				break
	# 10.22: the innermost lane (between the last range and the inland edge) is the poorest start,
	# so it gets rivers of its own: from the foot of that range toward the inland edge (or the lake)
	lines = rangeLines(world.get('ranges', []), h)
	if lines:
		if innerEast:
			edgeLine = lines[-1]
		else:
			edgeLine = lines[0]
		cand = []
		for j in range(3, h - 3):
			lx0 = edgeLine[min(h - 1, j)]
			for i in range(3, w - 3):
				if innerEast:
					off = i - lx0
				else:
					off = lx0 - i
				if off < 1 or off > 4:
					continue
				t = tile(i, j)
				if t is None or t == WATER or t == PEAK:
					continue
				cand.append((i, j))
		nInner = max(1, h // 20)      # 2 on a standard map
		for b in range(nInner):
			y0 = 4 + b * (h - 8) // nInner
			y1 = 4 + (b + 1) * (h - 8) // nInner
			pool = [c for c in cand if c[1] >= y0 and c[1] < y1]
			for attempt in range(12):
				if not pool:
					break
				src = pool[rnd(len(pool))]
				if src in used:
					continue
				# bend it along the lane first: through a point deeper in the lane, several rows away
				lx0 = edgeLine[min(h - 1, src[1])]
				if innerEast:
					mx = int((lx0 + w) / 2)
				else:
					mx = int(lx0 / 2)
				dy = 6 + rnd(6)
				if rnd(2):
					dy = -dy
				my = max(3, min(h - 4, src[1] + dy))
				t = tile(mx, my)
				if t is None or t == WATER or t == PEAK or (mx, my) in used:
					continue
				p1 = route(src, (mx, my), 30)
				if p1 is None:
					continue
				added = []
				for c in p1[:-1]:
					if c not in used:
						used[c] = 1           # keep the second leg off the first
						added.append(c)
				p2 = route((mx, my), 'inner', 30)
				for c in added:
					del used[c]
				if p2 is not None and len(p1) + len(p2) >= 10:
					path = p1 + p2[1:]
					rivers.append(toEdges(path))
					mark(path)
					break
	# one river feeding the lake, from the nearest mountains
	if lake:
		lx = 0
		ly = 0
		for (x, y) in lake.keys():
			lx = lx + x
			ly = ly + y
		lx = lx / float(len(lake))
		ly = ly / float(len(lake))
		near = []
		for (i, j) in srcs:
			d = abs(i - lx) + abs(j - ly)
			if d >= 3 and d <= 16 and (i, j) not in used:
				near.append((d, (i, j)))
		near.sort()
		fed = 0
		for (d, src) in near[:12]:
			path = route(src, 'lake', 24)
			if path is not None and len(path) >= 3:
				rivers.append(toEdges(path))
				mark(path)
				fed = 1
				break
		if not fed:
			# 10.22: no mountain foot close enough: start from upland a few tiles off the lake instead
			far = []
			for j in range(2, h - 2):
				for i in range(2, w - 2):
					d = abs(i - lx) + abs(j - ly)
					if d >= 5 and d <= 9 and ocean[j][i] >= 5 and (i, j) not in used:
						far.append((rnd(1000), (i, j)))
			far.sort()
			for (r, src) in far[:20]:
				path = route(src, 'lake', 16)
				if path is not None and len(path) >= 4:
					rivers.append(toEdges(path))
					mark(path)
					break
	return rivers

def addRivers():
	"10.21: lay the planned rivers, then let the game add its usual ones too."
	try:
		if _world and 'rivers' in _world:
			m = CyMap()
			dirs = {'E': CardinalDirectionTypes.CARDINALDIRECTION_EAST,
			        'W': CardinalDirectionTypes.CARDINALDIRECTION_WEST,
			        'N': CardinalDirectionTypes.CARDINALDIRECTION_NORTH,
			        'S': CardinalDirectionTypes.CARDINALDIRECTION_SOUTH}
			laid = 0
			for river in _world['rivers']:
				for (kind, x, y, d) in river:
					p = m.plot(x, y)
					if p.isNone():
						continue
					if kind == 'N':
						p.setNOfRiver(True, dirs[d])
					else:
						p.setWOfRiver(True, dirs[d])
					laid = laid + 1
	except:
		try:
			import traceback
			_log("sundered rivers: ERROR\n" + traceback.format_exc())
		except:
			pass
	CyPythonMgr().allowDefaultImpl()

def _log(msg):
	"One line to AoA_MapLog_1.txt (the mod's map log, read when checking how a map came out). Never raises."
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
			f = open(path, "a")
			f.write(msg + "\n")
			f.close()
			return
		except:
			pass

def findStartingPlot(argsList):
	"""10.21: every civilization gets a start from the map's own plan (see planStarts above), worked out
	once for all civs on the first call. Before 10.21 this passed the wrong argument to the game's start
	finder, so the game silently used its own, which pushes everyone to the corners."""
	playerID = argsList[0]
	m = CyMap()
	w = m.getGridWidth()
	h = m.getGridHeight()
	try:
		if _world and 'grid' in _world:
			if 'startPlan' not in _world:
				n = max(1, CyGame().countCivPlayersEverAlive())
				sources = _sourceTiles()
				base = gridQuality(_world, w, h)
				def quality(x, y):
					v = base(x, y)
					p = m.plot(x, y)
					if p.isRiver():
						v = v + 2.0
					for dy in range(-2, 3):
						for dx in range(-2, 3):
							q = m.plot(x + dx, y + dy)
							if (not q.isNone()) and q.getBonusType(-1) != -1:
								v = v + 1.0
					return v
				def blocked(x, y):
					return (x, y) in sources
				_world['startPlan'] = planStarts(_world, w, h, n, quality, blocked, _dice())
				_world['startOf'] = {}
			startOf = _world['startOf']
			if playerID in startOf:
				(x, y) = startOf[playerID]
				return m.plotNum(x, y)
			taken = {}
			for v in startOf.values():
				taken[v] = 1
			for spot in _world['startPlan']:
				if spot not in taken:
					startOf[playerID] = spot
					return m.plotNum(spot[0], spot[1])
	except:
		try:
			import traceback
			_log("sundered starts: ERROR\n" + traceback.format_exc())
		except:
			pass
	# no plan (or more civs than planned): the game's finder, held to the same edge and coast rules
	def isValid(pID, x, y):
		if not edgeOk(x, y, w, h, START_EDGE):
			return False
		p = m.plot(x, y)
		if p.isWater() or p.isPeak():
			return False
		for dy in range(-3, 4):
			for dx in range(-3, 4):
				q = m.plot(x + dx, y + dy)
				if (not q.isNone()) and q.isWater():
					return False
		return True
	return CvMapGeneratorUtil.findStartingPlot(playerID, isValid)
