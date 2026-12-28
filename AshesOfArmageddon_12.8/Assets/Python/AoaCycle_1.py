## AoaCycle_1.py - Ashes of Armageddon 12.8: Cycle's End, the third path to a Final Rite victory.
##
## Python 2.4 (what BtS ships): no 'x if y else z', no 'with', no any()/all().
##
## Cost: nothing here runs every turn for every unit or city. The Garden of the World's food follows the
## Armageddon counter only when the counter crosses a band; the Seedbearer is the only unit looked at on a move;
## the Garden of the World city check in CvGameUtils is one cached position compared with the city's.

from CvPythonExtensions import *
import CvUtil

gc = CyGlobalContext()

def F():
	"The main mod module (imported late: it imports this one)."
	import FfhLite
	return FfhLite

def iid(name):
	return F().iid(name)

def logError(where):
	try:
		F().logError(where)
	except:
		pass

SEEDBEARER = "UNIT_AOA_SEEDBEARER"
GARDEN_MAUL = "UNIT_AOA_GARDEN_MAUL"
WORLD_SEED = "PROMOTION_AOA_WORLD_SEED"
GARDEN_IMP = "IMPROVEMENT_AOA_GARDEN"
ARCHIVES = "BUILDING_AOA_CYCLE_ARCHIVES"
SANCTUARY = "BUILDING_AOA_GARDEN_SANCTUARY"
WALL = "BUILDING_AOA_GARDEN_WALL"
GROVE = "BUILDING_AOA_GARDEN_GROVE"
SPRING = "BUILDING_AOA_GARDEN_SPRING"
NEW_GARDEN = "BUILDING_AOA_NEW_GARDEN"       # +2 health, in every city the New Garden has reached
GARDEN_HQ = "BUILDING_CORPORATION_3"         # the New Garden's headquarters, in the Garden of the World
GARDEN_CORP = "CORPORATION_3"
SPROUTING = "BUILDING_AOA_SPROUTING"
MYTHOLOGIES = "TECH_AOA_MYTHOLOGIES"
GARDEN_FOUR = (SANCTUARY, WALL, GROVE, SPRING)
GARDEN_NAME = u"Garden of the World"
SANCTUARY_POP = 10
SANCTUARY_XP = 4
GROVE_FOOD = 2
PLANT_ASH = 3
PLANT_BTN = 7748
# Garden of the World food by Armageddon counter band: (its own tile, each of the 8 around it)
BAND_FOOD = ((3, 2), (2, 1), (1, 0), (0, 0), (0, 0))
BAND_ASH = 3          # band 3 (141-200): 3 of the 8 tiles around get Ashfall; band 4 (over 200): all 8 and the Garden itself

def gardenBand(arm):
	if arm <= 10:
		return 0
	if arm <= 75:
		return 1
	if arm <= 140:
		return 2
	if arm <= 200:
		return 3
	return 4

# ---------------------------------------------------------------- texts
TEXT_MYTHS = ("Mythologies of the End\n\n"
	"In a forgotten chamber, your scholars have found tales older than the Elders themselves: tales of the Eternal Wheel and the Cycle of Worlds. "
	"Every world, they say, is born from the seed of the one before, and every world must one day end. Mythologies of the End can now be researched.\n\n"
	"A third path, Cycle's End, now appears in the Prophecy Advisor. Rather than saving this world or destroying it, it seeks to carry the seed of the next one, "
	"so that even in the event of the final death, life will still spring anew.")
TEXT_ARCHIVES = ("The Archives Are Complete\n\n"
	"%d Cycle Archives now hold the memory of the worlds before. Among their keepers, one has been chosen to carry what those worlds left behind. "
	"A Seedbearer can now be trained in a city with a Cycle Archives.")
TEXT_READY = ("The Garden Is Ready\n\n"
	"The Sanctuary houses its Gardeners, the Wall stands guard, the Grove has taken root, and the Spring flows beside the buried Seed. "
	"The Garden of the World is ready. Cast Begin the Sprouting from the Prophecy Advisor, and then build Sprouting the Seed to wake the new World Tree.")
TEXT_SPROUT = ("The Sprouting Has Begun\n\n"
	"The Gardeners kneel around the Spring and pour the gathered mana into the soil. Deep beneath the Garden, the Seed stirs. "
	"Sprouting the Seed can now be built in the Garden of the World. When it is finished, this Cycle will end.")
RUMOR_SPROUT = "%s has begun the Sprouting in the Garden of the World. If it is finished, this Cycle will end."
TEXT_PLANT = ("The Garden of the World\n\n"
	"The Seedbearer kneels in the ash and presses the Seed into the ground. For a moment, nothing; then the earth shudders. "
	"The people gather in silence as roots spread beneath their streets. This city is no longer only a city. "
	"It is the New Garden, where the World Tree will grow, and with it, the seed of the world to come.")
RUMOR_PLANT = "%s has planted the Seed of the World Tree in %s. Only by taking the Garden of the World can another follow the path of Cycle's End."
TEXT_WIN = ("Cycle's End\n\n"
	"It is done. The very first shoot of the new World Tree has cracked the soil of the Garden, and the essence of its life is already beginning to flow into the very soul of the Garden. "
	"The life energies of the world outside the Wall however, will continue to die. The ash will continue to spread, until it covers the world completely. "
	"Everything beyond the Garden Wall will be nothing but endless ash fields as far as the eye can see. An infinite and desolate wasteland, utterly incapable of supporting life. "
	"However, as the millennia pass, life within the Garden will continue to thrive, influenced and enhanced by the growing power of the new World Tree. "
	"As the planted World Seed slowly matures into the new World Tree, its power will continue to grow, supporting all life in the Garden. "
	"Until, its power reaches a critical point, and it is able to start spreading its life energies beyond the Wall of the Garden. "
	"The ashen world beyond will slowly be seeded with new life, life that is nurtured in the ashes of the old world, until it at last comes to pass that new trees will begin to grow. "
	"New animals will begin to roam. And in time even new people will begin to rise up and call this new world home. "
	"Thus does the Eternal Wheel keep moving forward, as time turns upon yet another Cycle of the Worlds.")
WELL_TEXTS = [
	("The Seedbearer at the Celestial Nexus",
	 "The Seedbearer lifts the Seed toward the stars, and for a moment they seem to lean closer. The Nexus remembers other skies, over other worlds, and it gives the Seed their light."),
	("The Seedbearer at the Life Fountain",
	 "The Fountain's water runs over the Seed, and a single green vein appears on its shell. Life knows its own, and it has begun to wake."),
	("The Seedbearer at the Mind Mirror",
	 "In the Mirror the Seedbearer sees a forest that does not exist yet, under a sky not yet born. The Seed is dreaming, and the Mirror has shown it the way home."),
	("The Seedbearer at the Spirit Gate",
	 "The dead of this world gather at the Gate, silent, and touch the Seed one by one. They give it their memories, so that something of them will live on in the world to come."),
	("The Seedbearer at the Primal Convergence",
	 "Fire, wind, stone and tide pour into the Seed at once, and it grows heavy and warm in the Seedbearer's hands. The old powers have given it their strength.")]
TEXT_FIVE = ("The Seedbearer Has Walked the Five Wells\n\n"
	"The stars, the waters, the Mirror, the dead and the old powers have each given the Seed something of this world, and now it beats in the Seedbearer's hands like a heart. "
	"The Seed is ready. Plant it in one of your cities with at least 3 Ashfall tiles in its radius, where the old world has already begun to die.\n\n"
	"Planting the Seed closes the Blessed Path and the Path of Armageddon to you.")
# the five Garden of the World arrival texts (the user's words), one per Armageddon counter band
ARRIVAL = [
	'The great vine-covered gates open before the Seedbearer and behold, a mystical garden of unfathomable lushness lies before them! Starlit rivers intertwining through vibrant forests of trees, some familiar, many looking alien, and all bearing forth the most succulent of fruits. A rich green canopy lies overhead, and a wondrous chorus of birdsong fills the air. Strange lights dance around the Seedbearer, and the deepest of magic hums all around.\n\nThen, a strange creature that this world has never seen before approaches the Seedbearer. A goat-like creature, only he walked on his hind legs like a human, and was of much grander stature, arrayed in robes of colorful silk. He had three eyes, and his antlers flowed like a crown upon his head. He bowed low to the Seedbearer, and spoke in a voice of the ages.\n\n"Be welcome, Seedbearer, to this sacred place. I am the last Gardener of the World Tree, and I bore its Seed once, long ago, in the last turning of the Wheel. But my time, and the time of this Tree, is drawing close to its end. Come with me, for the time has come to behold your burden."\n\nThe strange being guided the Seedbearer through the Garden to its heart. A giant tree, larger than a mountain, yet concealed from all eyes from beyond the Garden\'s Wall. It pulsed with ethereal life, and a magic deeper than all time echoed from its emerald leaves. It was as if the Seedbearer was gazing upon the very life of the planet itself, and was moved to stillness.\n\nBut the Gardener did not linger at the tree for long, before taking the Seedbearer into the great undergrowth of the Tree\'s giant roots. Deep and deeper still, until the smell of the rich earth swam all around them, lost within the great wooden labyrinth of root and vine. Until at last they arrived in a strange shrine, all made entirely out of the Tree\'s roots. And in the center, emerging from a thorny vine that descended from above, was a single flower. Beautiful in colors of vibrant green, celestial violets, and sapphire blues, it pulsed with its own magic. And as the Seedbearer approached, the flower bloomed before them, and in its core rested a single large seed. A light emerged from the Seed, rich as the color of bright amber.\n\n"This is the new World Seed," the Last Gardener echoed in a deep voice. "Take up your burden, Seedbearer, for the time has come to walk the paths of fate."',
	'The vine-covered gates of the Garden flower in the colors of a rich autumn, and open with heavy movements. Yet the sights beyond are of another world. A vibrant garden, shining with the golden glow of autumn, the trees, both familiar and alien, are arrayed in many shades of orange, red, and gold. A powerful magic lingers in the air of this place, yet there is a deeper sadness to it. The birds sing, but theirs is a song of lament, for a world soon to pass beyond memory into the mists of myth.\n\nBut then a strange creature arrives. Goat-like, only he walked on his hind legs like a human, and was of much grander stature, arrayed in robes of mournful silk. He had three eyes, and his antlers flowed like a crown upon his head. His fur was a deep white, and he walked bent, clutching an old cane. He bowed low to the Seedbearer, and spoke in a voice that was not long for this world.\n\n"Be welcome, Seedbearer, to this sacred place. I am the Last Gardener of the World Tree, but time runs short. This Garden is dying, and you must be on your way lest Armageddon come before you\'ve completed your sacred task. Go to the World Tree, and seek the deep shrine within its roots. There you will find your destiny, and your burden."\n\nSo the Seedbearer continued on his path through this autumn Garden, only now he noticed what he didn\'t before. A shriveled leaf on one tree, and a dying branch on another. And here and there, a tree bare of all its leaves, a golden rug of leaves lying all around it. It was still beautiful, yet it was clear that the Garden was entering its final days. As for the World Tree itself, it was still full of vibrant life, dressed in its red-gold leaves, and celestial light flowed around it, echoing a power deeper than time. It was the life of the planet, yet even here death was slowly gnawing upon it. Leaves were gently drifting downward, a strange smell came from the roots. Down into the undergrowth the Seedbearer went, navigating the dark labyrinth to find the hidden shrine. The smell was stronger here, the smell of rot and decay. It could not be seen on the surface, but death was coming.\n\nWhen the Seedbearer at last found the shrine, he beheld a flower emerging from a thorny vine. The flower glowed with rich gold and orange colors, like a brilliant sunset. And as the Seedbearer approached, it bloomed, revealing a large Seed in the center of it, which shone dim with the color of amber.\n\nIt is the World Seed, and the Seedbearer\'s destiny.',
	'The Gate to the Garden was covered with dead vines, which a few strikes from the escort\'s swords managed to clear away. Upon opening the door, the Seedbearer was greeted with a somber sight. The Garden of the World, a mystical glade of otherworldly trees flowing next to trees from their own world. Yet it was clear the approaching Armageddon had not spared even this place. Half of the trees were dead, bereft of all leaves and life. The rest still clung to life, dimly shining a faded golden glow. Yet the fruits they produced looked sick, and even the rivers which flowed through this place were lower than they should have been. Death had come to the Garden.\n\nThe Seedbearer looked around, but no one came to greet him. Thus he walked forward, into the Garden\'s Heart. Occasionally he heard the song of birds, but it was soft, and only ever one bird, which quickly flew away at the sound of his approach. The carcasses of dead birds littered the ground, and here and there, the Seedbearer saw what appeared to be small piles of ash.\n\nWhen the Seedbearer at last came to the World Tree, he saw that it was beautifully ethereal, rich as autumn, with life still pulsing through its limbs. Yet it was dying. Half of its branches were as bare as winter, and the other half were but a faded memory of what was. It was like looking at the life of the planet itself, stubbornly clinging to life, in defiance of its impending death.\n\nAnd that was when the Seedbearer noticed an odd sight. A stone chair not far off, in which sat a strange creature. Goat-like, only he appeared as if he could walk upright as a human. He had three eyes, and his antlers flowed like a crown upon his head. His fur was a deep white, his robes which had once been majestic looked unkempt. His head turned slowly to the Seedbearer, and a deep sorrow was in his eyes, yet he smiled, and spoke in a raspy voice.\n\n"So... you\'ve come at last. There is little time... Seedbearer. Go into the roots... find the Seed... and plant the new world... into being." And with that, the strange being closed his eyes and breathed a deep breath, and his chest never moved again.\n\nThe Seedbearer wondered just who the strange being had been, but then he supposed that not every mystery would be solved, before the World\'s End.\n\nSo the Seedbearer continued onwards, into the labyrinth of the Tree\'s roots. It smelled foul, and he saw strange fungal growth beginning to sprout, especially on the sickened roots. It smelled like rot and decay, and heavy with death. When he at last reached the innermost chamber of this maze, he beheld one last remaining spark of life. A white flower, arrayed in the color of winter itself, petals of ice blue, and an air which banished the foul smells beyond. The flower bloomed at his approach, and nestled within it was a single large seed. It glowed, but only vaguely. A faded amber, but still alive. The World Seed, and the Seedbearer\'s destiny.',
	'Dead vines and a growing pile of ash covered much of the Garden\'s Gate, but after a few hours of hard work, the obstructions were cleared, and the Seedbearer at last entered the Garden of the World. What awaited them was a sorrowful sight indeed.\n\nThe Garden was clearly dying, large clusters of trees which were utterly bare, their empty branches stretching towards the sky like skeletal hands emerging from the earth. What few trees which still had some life within them bore no fruit, and had only a small dusting of leaves, desperately clinging to the branches though only a small whisper would be all that is needed to send them scattering into death.\n\nAsh was falling from the sky like snow, causing large ash heaps to begin covering the entire ground. The streams were choked with ashen slag, stagnant and foul. No birds sang, not even their corpses could be seen. The Seedbearer could sense a lingering sense of magic, but it was weak, and dying fast. Whatever ethereal wonders this place once held, they were here no longer.\n\nWasting not a second longer, the Seedbearer hurried to the World Tree. The thick ashfall obscured the visage of it, as if he was gazing upon it through a veil of smoke. It looked as dead as the rest of the Garden, only a handful of branches still held onto its final leaves. The trunk and roots looked thin and emaciated, and a foul odor wafted from it. Before the Tree was a chair, and on it the Seedbearer was startled to see a rapidly decomposing corpse. Some kind of strange goat-like creature, with three eyes and a crown of antlers, dressed in rags that might have once been beautiful. He could not tell much more, for as he watched it appeared as if the corpse suddenly crumpled into ash, leaving only its skeleton behind.\n\n"This place has truly become like the outside world," he said. "For death is who rules here now."\n\nThe Seedbearer knew not where to find the Seed, and wasted many good days attempting to find the Seed in what remained of this Garden, holding onto its last vestiges of bygone life. But at last, he dared to venture into the foul-smelling undergrowth of the great tree\'s roots. He nearly vomited, as the smell was worse than death or decay. The ground was soft and emitted clumps of pus as he walked, as if he was treading through a rotting corpse. He nearly turned back, until he at last found his prize.\n\nA single flower, one that might have once been white or ice blue, but now was a wilting grey. Its petals were shriveled, and its stem wrinkled like an old maid\'s face. When he dared to gingerly touch it, the flower fell apart into pieces before his eyes, but onto the ground came a soft clump. A single Seed, with the color of a darkened amber. It certainly felt magical upon touching, but otherwise possessed no other visual indicator of its purpose.\n\nThe Seedbearer drew a deep breath, and prayed that it was the burden which he sought.',
	"The Gate to the Garden was buried under a massive ash heap the size of a hill, and it took the greater part of two weeks of digging and excavating to mine out a path to the entrance. When the Seedbearer at last stood before the gates, he prayed and hoped the Garden was still intact. That it was still the paradise that all the old tales described.\n\nIt was not.\n\nThe Seedbearer could scarcely see two feet in front of him, as a thick smog of ash obscured all vision. Most of the Garden appeared to be buried under the ash, but every so often a tall tree peeked through, which he almost invariably ran into with the low vision. There were no celestial rivers. No birds singing an endless melody of wonder. No otherworldly magic pulsing through the land, no ethereal lights dancing through the air.\n\nThis wasn't a Garden that was dying. It was a Garden that was completely and irrevocably dead. As dead as the world outside.\n\nThere was no use lingering over long here, so the Seedbearer went closer to where he believed the heart of the Garden to have been. The air was clearer in the center, as if some last lingering trace of an ancient power kept the ash from devouring it all. And in this last clarity, the Seedbearer gazed upon the dead trunk of what must have been the world's largest tree, taller than any mountain. But only its massive and dead trunk remained, ascending upwards to a broken circle with only the endlessly grey, ashen skies overhead. The trunk looked so brittle that but one touch would cause it all to crumble.\n\nBefore the tree, half buried in the ash, was some sort of strange skeleton sitting in a chair. The skeleton didn't entirely look normal, but it was far too decayed and degraded to discern anything more from it, though the Seedbearer wondered just who had managed to get into the Garden in its final days.\n\nNot dwelling upon such mysteries any longer, the Seedbearer approached what appeared to be what remained of the great tree's root system, though much of it had crumbled into ash long ago. It would have been quite the labyrinth to navigate, back when the tree was alive. But now, it was simply walking across the ashen remains.\n\nIt took a few days of searching, but in time the Seedbearer found a small crater that the ash refused to fill. At the bottom rested the desiccated remains of a flower, all shriveled and black. It crumbled into nothingness the moment the Seedbearer touched it, but in its remains he saw a large brown seed. The dead remains of the Garden were so shrouded in grey that the faded brown of the Seed seemed as prismatic as a rainbow, and the Seedbearer clutched it desperately. The Last Hope for a dead world.",
]

# ---------------------------------------------------------------- the Garden of the World (map tile) and the planted city
_tile = [-2]        # cached (x, y) of the Garden of the World tile, None if this game has none, -2 not read yet

def gardenTile():
	if _tile[0] == -2:
		w = None
		try:
			st = F().peekState()
			if st:
				w = st.get('gtile')
		except:
			pass
		_tile[0] = w
	return _tile[0]

def onGardenTile(x, y):
	t = gardenTile()
	return t is not None and t[0] == x and t[1] == y

def gardenXY():
	"(x, y) of the Garden of the World city, or None (read by CvGameUtils, which keeps its own copy)."
	try:
		st = F().peekState()
		if st:
			return st.get('garden')
	except:
		pass
	return None

def resetCache():
	_tile[0] = -2
	try:
		import CvGameUtils
		CvGameUtils._gcity[0] = -2
	except:
		pass

def gardenCity():
	g = gardenXY()
	if g is None:
		return None
	p = CyMap().plot(g[0], g[1])
	if p.isNone() or not p.isCity():
		return None
	return p.getPlotCity()

def isGardenCity(pCity):
	g = gardenXY()
	return g is not None and pCity.getX() == g[0] and pCity.getY() == g[1]

def hasNewGarden(pCity):
	return pCity.getNumRealBuilding(iid(NEW_GARDEN)) > 0 or isGardenCity(pCity)

def lockOf(st, iPlayer):
	return st.get('lock', {}).get(iPlayer)

def setLock(st, iPlayer, side):
	"The first path a player commits to (a path's wonder, or planting the Seed) closes the other two."
	d = st.setdefault('lock', {})
	if d.get(iPlayer) is None:
		d[iPlayer] = side

def spawnGarden():
	"Once, at the start of a new game (only where the Final Rite can win): flat land, away from every start and from The Wound, never on a map edge."
	_tile[0] = None
	if not F().woundWanted():
		return
	eImp = iid(GARDEN_IMP)
	if eImp == -1:
		return
	pMap = CyMap()
	st = F().getState()
	starts = []
	for i in range(gc.getMAX_CIV_PLAYERS()):
		pl = gc.getPlayer(i)
		if pl.isAlive():
			sp = pl.getStartingPlot()
			if sp is not None and not sp.isNone():
				starts.append((sp.getX(), sp.getY()))
	nodes = {}
	for n in st.get('nodes', []):
		nodes[(n[0], n[1])] = 1
	w = st.get('wound')
	W = pMap.getGridWidth()
	H = pMap.getGridHeight()
	ok = []
	for i in range(pMap.numPlots()):
		p = pMap.plotByIndex(i)
		x = p.getX()
		y = p.getY()
		if p.isWater() or p.isPeak() or p.isHills() or p.isCity() or p.getBonusType(-1) != -1 or (x, y) in nodes:
			continue
		if p.getImprovementType() != -1 or p.getFeatureType() == F().fallout():
			continue
		if not pMap.isWrapX() and (x < 2 or x > W - 3):
			continue
		if not pMap.isWrapY() and (y < 2 or y > H - 3):
			continue
		land = 0
		for dx in (-1, 0, 1):
			for dy in (-1, 0, 1):
				q = pMap.plot(x + dx, y + dy)
				if not q.isNone() and not q.isWater():
					land = land + 1
		if land < 6:
			continue
		d = 9999
		for (sx, sy) in starts:
			dd = plotDistance(x, y, sx, sy)
			if dd < d:
				d = dd
		dw = 9999
		if w is not None:
			dw = plotDistance(x, y, w[0], w[1])
		ok.append((x, y, d, dw))
	best = []
	for (ns, nw) in ((6, 8), (5, 6), (4, 5), (3, 4), (2, 3)):
		best = [(x, y) for (x, y, d, dw) in ok if d >= ns and dw >= nw]
		if best:
			break
	if not best:
		F().aoaLog("garden: no place found")
		return
	(x, y) = best[gc.getGame().getSorenRandNum(len(best), "aoa garden")]
	p = pMap.plot(x, y)
	if p.getFeatureType() != -1:
		p.setFeatureType(FeatureTypes.NO_FEATURE, -1)
	p.setImprovementType(eImp)
	st['gtile'] = (x, y)
	st['gband'] = -1
	_tile[0] = (x, y)
	bandTurn(st)
	F().putState(st)
	F().aoaLog("garden: placed at %d,%d" % (x, y))

def ashBonus(st, key):
	"Extra food an Ashfall tile keeps on top of its fixed ash yield: the Garden of the World's band food, and a Garden Grove's +2."
	n = st.get('gardeny', {}).get(key, 0)
	if key in _groveTiles[0]:
		n = n + GROVE_FOOD
	return n

def bandTurn(st):
	"Called whenever the counter may have moved (FfhLite.veilBandTurn). Does nothing unless the counter crossed a band."
	t = st.get('gtile')
	if t is None:
		return
	band = gardenBand(st['arm'])
	if st.get('gband', -1) == band:
		return
	st['gband'] = band
	pMap = CyMap()
	gy = st.setdefault('gardeny', {})
	g = CyGame()
	(food0, food1) = BAND_FOOD[band]
	ring = []
	for dx in (-1, 0, 1):
		for dy in (-1, 0, 1):
			q = pMap.plot(t[0] + dx, t[1] + dy)
			if q.isNone():
				continue
			key = (q.getX(), q.getY())
			want = food1
			if dx == 0 and dy == 0:
				want = food0
			else:
				ring.append(q)
			have = gy.get(key, 0)
			if q.isWater() or q.isPeak():
				want = 0
			if want != have:
				g.setPlotExtraYield(key[0], key[1], YieldTypes.YIELD_FOOD, want - have)
				if want:
					gy[key] = want
				elif key in gy:
					del gy[key]
				if q.getFeatureType() == F().fallout():
					F().ashSync(st, q)
	done = st.setdefault('gash', [])
	if band >= 3 and 3 not in done:
		done.append(3)
		free = [q for q in ring if not (q.isWater() or q.isPeak() or q.isCity() or q.getFeatureType() == F().fallout())]
		k = 0
		while free and k < BAND_ASH:
			q = free[gc.getGame().getSorenRandNum(len(free), "aoa garden ash")]
			free.remove(q)
			F().placeAshfall(st, q)
			k = k + 1
	if band >= 4 and 4 not in done:
		done.append(4)
		for q in ring:
			if not (q.isWater() or q.isPeak() or q.isCity()):
				F().placeAshfall(st, q)
		F().placeAshfall(st, pMap.plot(t[0], t[1]))     # the Garden itself survives (FfhLite.placeAshfall keeps it)

# ---------------------------------------------------------------- Garden Groves: +2 food on every Ashfall tile in the city's radius
_groveTiles = [{}]

def groveRefresh(st):
	"Work out the tiles near a Garden Grove (only when FfhLite.ashPass runs, or a Grove is built)."
	out = {}
	keep = []
	e = iid(GROVE)
	pMap = CyMap()
	for (x, y) in st.get('groves', []):
		p = pMap.plot(x, y)
		if p.isNone() or not p.isCity() or p.getPlotCity().getNumRealBuilding(e) == 0:
			continue
		keep.append((x, y))
		for dx in (-2, -1, 0, 1, 2):
			for dy in (-2, -1, 0, 1, 2):
				if abs(dx) == 2 and abs(dy) == 2:
					continue
				q = pMap.plot(x + dx, y + dy)
				if not q.isNone():
					out[(q.getX(), q.getY())] = 1
	if len(keep) != len(st.get('groves', [])):
		st['groves'] = keep
	_groveTiles[0] = out

def groveBuilt(st, pCity):
	g = st.setdefault('groves', [])
	if (pCity.getX(), pCity.getY()) not in g:
		g.append((pCity.getX(), pCity.getY()))
	groveRefresh(st)
	pMap = CyMap()
	iFall = F().fallout()
	for key in _groveTiles[0].keys():
		q = pMap.plot(key[0], key[1])
		if q.getFeatureType() == iFall:
			F().ashSync(st, q)

# ---------------------------------------------------------------- the path's steps
def visits(st, iPlayer):
	return st['visits'].get(iPlayer, {}).get('cycle', [])

def sbState(st, iPlayer):
	"0 never trained, 1 alive, 2 fallen."
	return st.get('sb', {}).get(iPlayer, 0)

def ownsGarden(iPlayer):
	c = gardenCity()
	return c is not None and c.getOwner() == iPlayer

def fourBuilt(pCity):
	n = 0
	for b in GARDEN_FOUR:
		if pCity.getNumRealBuilding(iid(b)) > 0:
			n = n + 1
	return n

def sproutReady(st, iPlayer):
	"True when Begin the Sprouting can be cast (the price aside)."
	if st.get('sprout', {}).get(iPlayer):
		return False
	c = gardenCity()
	if c is None or c.getOwner() != iPlayer or fourBuilt(c) < 4:
		return False
	return lockOf(st, iPlayer) in (None, 'cycle')

def pathInfo(st, iPlayer):
	need = F().wonderNeed()
	built = F().ownedCount(iPlayer, ARCHIVES, True)
	gc_ = gardenCity()
	owns = gc_ is not None and gc_.getOwner() == iPlayer
	sb = sbState(st, iPlayer)
	nV = len(visits(st, iPlayer))
	seed = st.get('seed', {}).get(iPlayer, 0)
	met = st.get('gmet', {}).get(iPlayer, 0)
	n4 = 0
	if owns:
		n4 = fourBuilt(gc_)
	sprout = st.get('sprout', {}).get(iPlayer, 0)
	price = F().finalCost()
	texts = [u"Research Mythologies of the End", u"Build %d Cycle Archives" % need, u"Train the Seedbearer",
	         u"Find the Garden of the World", u"Take up the Seed", u"Walk all five wells",
	         u"Plant the Seed", u"Raise the four Garden buildings", u"Begin the Sprouting (%d mana)" % price,
	         u"Build Sprouting the Seed"]
	extras = [u"Done", u"%d / %d" % (min(built, need), need), u"", u"Found", u"Done", u"%d / 5" % nV,
	          u"", u"%d / 4" % n4, u"", u""]
	done = [False] * 10
	if owns:
		for k in range(7):
			done[k] = True
		extras[6] = gc_.getName()
	else:
		done[0] = F().hasTech(iPlayer, MYTHOLOGIES)
		done[1] = done[0] and built >= need
		done[2] = done[1] and sb == 1
		done[3] = done[2] and met
		done[4] = done[3] and seed
		done[5] = done[4] and nV >= 5
	done[7] = owns and n4 >= 4
	done[8] = done[7] and sprout
	if sb == 1:
		extras[2] = u"Alive"
	elif sb == 2 and not owns:
		extras[2] = u"Fallen"
	if done[1] and built < need:
		extras[1] = u"Done"
	notes = (u"More of the path will be revealed once Mythologies of the End is discovered.",
	         u"More of the path will be revealed once your Cycle Archives are raised.",
	         u"More of the path will be revealed once the Seedbearer is trained.",
	         u"Somewhere in the world lies the Garden of the World. Explore, and bring the Seedbearer there.",
	         u"Bring the Seedbearer to the Garden of the World to take up the Seed.",
	         u"One more step will be revealed when the Seedbearer has walked all five wells.",
	         u"Plant the Seed in one of your cities with at least 3 Ashfall tiles in its radius. This closes the other two paths.",
	         u"More of the path will be revealed once the four Garden buildings stand in the Garden of the World.",
	         u"Cast Begin the Sprouting below.",
	         u"Build Sprouting the Seed in the Garden of the World. When it is finished, this Cycle ends.")
	steps = []
	note = u""
	wells = None
	for k in range(10):
		if done[k]:
			steps.append((texts[k], 'done', extras[k]))
			continue
		steps.append((texts[k], 'now', extras[k]))
		note = notes[k]
		if k == 2 and sb == 2:
			note = u"The Seedbearer has fallen. Train a new one: the Seed and the walk start over."
		if k == 5:
			wells = F().wellTable(st, iPlayer, 'cycle')
		if k >= 2 and not owns and gc_ is not None:
			note = u"The Seed has been planted in %s. Take the Garden of the World to follow this path." % gc_.getName()
		if lockOf(st, iPlayer) in ('good', 'evil') and not owns:
			note = u"You have walked another path too far. Cycle's End is closed to you."
		break
	return {'title': u"CYCLE'S END", 'hero': u"The Seedbearer", 'steps': steps, 'wells': wells, 'note': note}

def checkMythsNote(iPlayer):
	"Once Mythologies of the End can be researched (Temple Rites and Runes known), say so - once."
	try:
		game = gc.getGame()
		if game.getGameTurn() <= game.getStartTurn():
			return
		st = F().getState()
		if st.get('gtile') is None or st.setdefault('cenote', {}).get(iPlayer):
			return
		if not (F().hasTech(iPlayer, "TECH_PRIESTHOOD") and F().hasTech(iPlayer, "TECH_ALPHABET")):
			return
		st['cenote'][iPlayer] = 1
		F().putState(st)
		try:
			CyInterface().setDirty(InterfaceDirtyBits.MiscButtons_DIRTY_BIT, True)
		except:
			pass
		text = TEXT_MYTHS
		if F().hasTech(iPlayer, MYTHOLOGIES):
			text = text.replace(" Mythologies of the End can now be researched.", "")
		F().msg(iPlayer, text)
	except:
		logError("checkMythsNote")

# ---------------------------------------------------------------- what can be built where (FfhLite.cannotConstruct / cannotTrain)
def cannotConstruct(pCity, name, bTestVisible):
	iOwner = pCity.getOwner()
	human = gc.getPlayer(iOwner).isHuman()
	if name == ARCHIVES:
		return not human
	if name == SANCTUARY:
		if not hasNewGarden(pCity):
			return True
		return (not bTestVisible) and pCity.getPopulation() < SANCTUARY_POP
	if name == GROVE:
		return not hasNewGarden(pCity)
	if name == WALL or name == SPRING:
		return not isGardenCity(pCity)
	if name == SPROUTING:
		if not human or not isGardenCity(pCity):
			return True
		st = F().peekState()
		return st is None or not st.get('sprout', {}).get(iOwner)
	return False

def cannotTrain(pCity, name):
	iOwner = pCity.getOwner()
	if not gc.getPlayer(iOwner).isHuman():
		return True
	if name == GARDEN_MAUL:
		return not isGardenCity(pCity)
	st = F().peekState()
	if st is None or st.get('gtile') is None or st.get('garden') is not None:
		return True
	if lockOf(st, iOwner) in ('good', 'evil') or sbState(st, iOwner) == 1:
		return True
	return F().ownedCount(iOwner, ARCHIVES) < F().wonderNeed()

# ---------------------------------------------------------------- events
def buildingBuilt(pCity, name):
	"From FfhLite.handleBuildingBuilt, only for this path's buildings."
	iOwner = pCity.getOwner()
	st = F().getState()
	if name == ARCHIVES:
		need = F().wonderNeed()
		d = st.setdefault('arcnote', {})
		if not d.get(iOwner) and F().ownedCount(iOwner, ARCHIVES, True) >= need:
			d[iOwner] = 1
			F().putState(st)
			F().msg(iOwner, TEXT_ARCHIVES % need, pCity.getX(), pCity.getY())
		return
	if name == GROVE:
		groveBuilt(st, pCity)
		F().putState(st)
		return
	if name == WALL:
		try:
			eLeg = gc.getNumCultureLevelInfos() - 1
			thr = gc.getGame().getCultureThreshold(CultureLevelTypes(eLeg))
			if pCity.getCulture(iOwner) < thr:
				pCity.setCulture(iOwner, thr, True)
		except:
			logError("garden wall culture")
	if name == SPROUTING:
		F().putState(st)
		F().declareVictory(iOwner, 'cycle')
		return
	if isGardenCity(pCity) and fourBuilt(pCity) >= 4:
		d = st.setdefault('gready', {})
		if not d.get(iOwner):
			d[iOwner] = 1
			F().putState(st)
			F().msg(iOwner, TEXT_READY, pCity.getX(), pCity.getY())
			return
	F().putState(st)

def unitBuilt(pCity, pUnit, name):
	if name == GARDEN_MAUL:
		if pCity.getNumRealBuilding(iid(SANCTUARY)) > 0:
			pUnit.changeExperience(SANCTUARY_XP, -1, False, False, False)
		return
	if name == SEEDBEARER:
		st = F().getState()
		st.setdefault('sb', {})[pUnit.getOwner()] = 1
		F().putState(st)
		F().updateHud()

def unitLost(pUnit):
	"The Seedbearer fell: before the Seed is planted, the Seed and the walk start over."
	iOwner = pUnit.getOwner()
	st = F().getState()
	st.setdefault('sb', {})[iOwner] = 2
	hadSeed = st.get('seed', {}).get(iOwner)
	if st.get('garden') is None:
		st.setdefault('seed', {})[iOwner] = 0
		d = st['visits'].get(iOwner, {})
		d['cycle'] = []
		st['visits'][iOwner] = d
	F().putState(st)
	if st.get('garden') is None:
		if hadSeed:
			F().msg(iOwner, "The Seedbearer has fallen, and the Seed has gone back to the Garden of the World. Train a new Seedbearer, take up the Seed again and walk the five wells from the start.")
		else:
			F().msg(iOwner, "The Seedbearer has fallen. Train a new one to walk the path of Cycle's End.")

def unitMoved(pPlot, pUnit):
	"From FfhLite.onUnitMove, only for the Seedbearer."
	iOwner = pUnit.getOwner()
	if not gc.getPlayer(iOwner).isHuman():
		return
	if onGardenTile(pPlot.getX(), pPlot.getY()):
		arrive(pPlot, pUnit)
		return
	e = iid(WORLD_SEED)
	if e != -1 and pUnit.isHasPromotion(e):
		wellVisit(pPlot, pUnit)

def arrive(pPlot, pUnit):
	iOwner = pUnit.getOwner()
	st = F().getState()
	st.setdefault('gmet', {})[iOwner] = 1
	if st.get('garden') is not None:
		F().putState(st)
		c = gardenCity()
		where = u"another land"
		if c is not None:
			where = c.getName()
		F().msg(iOwner, "The Garden of the World is quiet. Its Seed is gone: it has already been planted in %s." % where)
		return
	e = iid(WORLD_SEED)
	if e != -1 and pUnit.isHasPromotion(e):
		F().putState(st)
		return
	if st['evctx'].get(iOwner) is not None:
		F().putState(st)
		return
	text = ARRIVAL[gardenBand(st['arm'])]
	st['evctx'][iOwner] = {'key': 'seed', 'opts': ['take', 'leave'], 'city': -1, 'x': pPlot.getX(), 'y': pPlot.getY(),
	                       'turn': gc.getGame().getGameTurn(), 'unit': pUnit.getID()}
	if F().showEventPopup(iOwner, GARDEN_NAME, text, [u"Take up the Seed", u"Leave it for now"]):
		F().putState(st)
		return
	del st['evctx'][iOwner]
	F().putState(st)

def resolveSeed(st, iPlayer, ctx, opt):
	"The arrival window's choice (FfhLite.resolveEvent)."
	if opt != 'take':
		return ""
	if st.get('garden') is not None:
		return "The Seed is gone."
	u = gc.getPlayer(iPlayer).getUnit(ctx.get('unit', -1))
	if u is None or u.isNone() or u.getUnitType() != iid(SEEDBEARER) or not onGardenTile(u.getX(), u.getY()):
		return "The Seedbearer is no longer at the Garden of the World."
	u.setHasPromotion(iid(WORLD_SEED), True)
	st.setdefault('seed', {})[iPlayer] = 1
	d = st['visits'].get(iPlayer, {})
	d['cycle'] = []
	st['visits'][iPlayer] = d
	return "The Seedbearer takes up the Seed of the World Tree. Now walk the five wells: one Ley Well of each kind of mana source."

def wellVisit(pPlot, pUnit):
	w = F().leyWell()
	if w == -1 or pPlot.getImprovementType() != w:
		return
	st = F().getState()
	key = (pPlot.getX(), pPlot.getY())
	if key not in st['nodes']:
		return
	t = F().sourceTypeOf(st, st['nodes'].index(key))
	iOwner = pUnit.getOwner()
	d = st['visits'].get(iOwner, {})
	lst = d.get('cycle', [])
	if t in lst:
		return
	lst.append(t)
	d['cycle'] = lst
	st['visits'][iOwner] = d
	F().putState(st)
	F().msg(iOwner, WELL_TEXTS[t][0] + "\n\n" + WELL_TEXTS[t][1], key[0], key[1])
	if len(lst) >= len(F().SOURCE_TYPES):
		F().msg(iOwner, TEXT_FIVE)
	F().updateHud()

def cityAcquired(iOld, iNew, pCity):
	"Taking a city with a path's wonder (or the Garden of the World) commits its new owner to that path, if it has none yet."
	st = F().getState()
	side = None
	if isGardenCity(pCity):
		side = 'cycle'
	elif pCity.getNumRealBuilding(iid(F().BASTION)) > 0:
		side = 'good'
	elif pCity.getNumRealBuilding(iid(F().DOOMFORGE)) > 0:
		side = 'evil'
	if side is None:
		return
	setLock(st, iNew, side)
	F().putState(st)
	if side == 'cycle' and lockOf(st, iNew) == 'cycle':
		F().msg(iNew, "You hold the Garden of the World. The path of Cycle's End is yours to finish: raise the four Garden buildings here, then Begin the Sprouting.", pCity.getX(), pCity.getY())

# ---------------------------------------------------------------- Plant Seed (the Seedbearer's button, AoaSpells)
def ashNear(pCity):
	n = 0
	pMap = CyMap()
	iFall = F().fallout()
	for dx in (-2, -1, 0, 1, 2):
		for dy in (-2, -1, 0, 1, 2):
			if abs(dx) == 2 and abs(dy) == 2:
				continue
			q = pMap.plot(pCity.getX() + dx, pCity.getY() + dy)
			if not q.isNone() and q.getFeatureType() == iFall:
				n = n + 1
	return n

def canPlant(pUnit):
	"True if the button shows at all: the Seedbearer carries a Seed that has walked the five wells."
	try:
		if pUnit.getUnitType() != iid(SEEDBEARER):
			return False
		e = iid(WORLD_SEED)
		if e == -1 or not pUnit.isHasPromotion(e):
			return False
		st = F().peekState()
		return st is not None and len(visits(st, pUnit.getOwner())) >= len(F().SOURCE_TYPES)
	except:
		return False

def plantBlock(pUnit):
	"Why the Seed cannot be planted here ('' if it can)."
	st = F().peekState()
	iPlayer = pUnit.getOwner()
	if st is None:
		return "Not now."
	if st.get('garden') is not None:
		return "The Seed has already been planted."
	if lockOf(st, iPlayer) in ('good', 'evil'):
		return "You have walked another path too far."
	p = pUnit.plot()
	if not p.isCity() or p.getPlotCity().getOwner() != iPlayer:
		return "Must stand in one of your cities."
	n = ashNear(p.getPlotCity())
	if n < PLANT_ASH:
		return "The city needs at least %d Ashfall tiles in its radius (it has %d)." % (PLANT_ASH, n)
	if not pUnit.canMove():
		return "This unit has no moves left."
	return ""

def plantHelp(pUnit):
	return (u"<color=255,215,120>Plant Seed</color>\nPlants the Seed of the World Tree in this city, which becomes the Garden of the World. "
	        u"Needs at least %d Ashfall tiles in the city's radius. Free. Closes the Blessed Path and the Path of Armageddon to you." % PLANT_ASH)

def plantSeed(pUnit):
	why = plantBlock(pUnit)
	if why:
		return why
	iPlayer = pUnit.getOwner()
	pCity = pUnit.plot().getPlotCity()
	oldName = pCity.getName()
	st = F().getState()
	st['garden'] = (pCity.getX(), pCity.getY())
	setLock(st, iPlayer, 'cycle')
	F().putState(st)
	resetCache()
	try:
		pCity.setName(GARDEN_NAME, False)
	except:
		logError("garden name")
	pCity.setNumRealBuilding(iid(NEW_GARDEN), 1)
	foundGarden(pCity)
	pUnit.setHasPromotion(iid(WORLD_SEED), False)
	pUnit.finishMoves()
	F().msg(iPlayer, TEXT_PLANT, pCity.getX(), pCity.getY())
	try:
		civ = gc.getPlayer(iPlayer).getCivilizationShortDescription(0)
	except:
		civ = u"A distant realm"
	for i in range(gc.getMAX_CIV_PLAYERS()):
		pl = gc.getPlayer(i)
		if i != iPlayer and pl.isAlive() and pl.isHuman():
			F().msg(i, RUMOR_PLANT % (civ, oldName))
	F().updateHud()
	return ""

def foundGarden(pCity):
	"The New Garden trade guild, with its headquarters in the Garden of the World. Untested against the game: tried two ways."
	eCorp = iid(GARDEN_CORP)
	eHQ = iid(GARDEN_HQ)
	try:
		pCity.setNumRealBuilding(eHQ, 1)
	except:
		logError("garden hq")
	try:
		if not pCity.isHasCorporation(eCorp):
			pCity.setHasCorporation(eCorp, True, True, False)
	except:
		logError("garden corporation")

# ---------------------------------------------------------------- Spread the New Garden (the Garden Maul's spell, AoaSpells)
def spreadBlock(pUnit):
	p = pUnit.plot()
	if not p.isCity() or p.getPlotCity().getOwner() != pUnit.getOwner():
		return "Must stand in one of your cities."
	if hasNewGarden(p.getPlotCity()):
		return "The New Garden is already here."
	return ""

def spreadGarden(pUnit):
	c = pUnit.plot().getPlotCity()
	c.changePopulation(1)
	c.setNumRealBuilding(iid(NEW_GARDEN), 1)
	try:
		c.setHasCorporation(iid(GARDEN_CORP), True, True, True)
	except:
		logError("garden spread corporation")
	return "The New Garden takes root in %s, which grows to %d." % (c.getName(), c.getPopulation())

# ---------------------------------------------------------------- Begin the Sprouting (the Prophecy Advisor's Cast button)
def castSprouting(iPlayer):
	try:
		st = F().getState()
		if not sproutReady(st, iPlayer):
			return (False, "Begin the Sprouting needs the four Garden buildings in the Garden of the World.")
		price = F().finalCost()
		mana = st['mana'].get(iPlayer, 0)
		if not F().hasArcane(iPlayer) or mana < price:
			return (False, "Not enough mana: Begin the Sprouting costs %d and you have %d." % (price, mana))
		st['mana'][iPlayer] = mana - price
		st.setdefault('sprout', {})[iPlayer] = 1
		F().putState(st)
		c = gardenCity()
		x = -1
		y = -1
		if c is not None:
			x = c.getX()
			y = c.getY()
		F().msg(iPlayer, TEXT_SPROUT, x, y)
		try:
			civ = gc.getPlayer(iPlayer).getCivilizationShortDescription(0)
		except:
			civ = u"A distant realm"
		for i in range(gc.getMAX_CIV_PLAYERS()):
			pl = gc.getPlayer(i)
			if i != iPlayer and pl.isAlive() and pl.isHuman():
				F().msg(i, RUMOR_SPROUT % civ)
		F().updateHud()
		return (True, "The Sprouting has begun.")
	except:
		logError("castSprouting")
		return (False, "Something went wrong. Details are in PythonErr.log.")
