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
	x1 = int(w * 0.64)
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
		for (x, y, t) in placed:
			m.plot(x, y).setScriptData(SOURCE_TAG + str(t))
	except:
		import traceback
		traceback.print_exc()

def findStartingPlot(argsList):
	"Every civilization starts on the continent, away from the map edges, not on a mana source and not walled in by peaks."
	m = CyMap()
	biggest = m.findBiggestArea(False)
	if biggest is None or biggest.isNone():
		return CvMapGeneratorUtil.findStartingPlot(argsList)
	areaID = biggest.getID()
	sources = _sourceTiles()
	w = m.getGridWidth()
	h = m.getGridHeight()
	# 10.17: keep starts well away from the map's edges and corners (a fifth of the short side: 5 on Duel, 10 on
	# Standard, 16 on Huge). The game's start search loops until it finds a tile, so if too few tiles pass the
	# strict margin, it is halved rather than leaving no choice at all.
	margin = [7]     # 10.20: nothing closer than 7 tiles to an edge
	def inside(x, y):
		e = margin[0]
		return not (x < e or y < e or x >= w - e or y >= h - e)
	def landOk(x, y):
		p = m.plot(x, y)
		return p.getArea() == areaID and not p.isPeak() and not p.isWater()
	# 10.20: starts are drawn from the middle half of the map only. The engine scores valid tiles by their distance
	# from other starts, so with only the edge margin excluded it always picks tiles at the margin.
	mid = [True]
	def central(x, y):
		return (not mid[0]) or (w // 4 <= x < w - w // 4 and h // 4 <= y < h - h // 4)
	midRoom = 0
	for yy in range(h // 4, h - h // 4):
		for xx in range(w // 4, w - w // 4):
			if inside(xx, yy) and landOk(xx, yy):
				midRoom = midRoom + 1
	if midRoom < 20 * max(1, CyGame().countCivPlayersEverAlive()):
		mid[0] = False
	# 10.20: nothing closer than 5 tiles to the coast (any water within 5 tiles rules a start out). If the continent
	# has too little land that far from the coast, this rule is dropped rather than leaving no start at all.
	coast = [True]
	def nearWater(x, y, r):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				q = m.plot(x + dx, y + dy)
				if (not q.isNone()) and q.isWater():
					return True
		return False
	coastRoom = 0
	for yy in range(7, h - 7):
		for xx in range(7, w - 7):
			if inside(xx, yy) and landOk(xx, yy) and central(xx, yy) and not nearWater(xx, yy, 5):
				coastRoom = coastRoom + 1
	if coastRoom < 20 * max(1, CyGame().countCivPlayersEverAlive()):
		coast[0] = False
	def isValid(playerID, x, y):
		if not inside(x, y) or not central(x, y):
			return False
		p = m.plot(x, y)
		if p.getArea() != areaID or p.isPeak() or p.isWater():
			return False
		if coast[0] and nearWater(x, y, 5):
			return False
		if (x, y) in sources:
			return False
		peaks = 0
		for dy in range(-2, 3):
			for dx in range(-2, 3):
				q = m.plot(x + dx, y + dy)
				if (not q.isNone()) and q.isPeak():
					peaks = peaks + 1
		return peaks <= 3
	return CvMapGeneratorUtil.findStartingPlot(argsList, isValid)
