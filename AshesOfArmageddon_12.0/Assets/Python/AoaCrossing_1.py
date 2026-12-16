## AoaCrossing_1.py - Ashes of Armageddon 11.7: the Ashen Crossing scenario (PublicMaps/AshenCrossing).
##
## Python 2.4 (what BtS ships): no 'x if y else z', no 'with', no any()/all().
##
## A 2 vs 2 map: players 1 and 2 (team 1) hold the west, players 3 and 4 (team 2) the east, and a mountain wall
## splits Korthmar with three passes. The Ashen Hold, a barbarian fortress, holds the center pass.
## Work per turn: one look at the Hold's owner and the Armageddon counter, and every 3rd / 10th turn a little more.

from CvPythonExtensions import *

gc = CyGlobalContext()

def F():
	import FfhLite
	return FfhLite

def S():
	import AoaSpells_1
	return AoaSpells_1

def iid(name):
	return F().iid(name)

TAG = "AOA_CROSSING"
HOLD = (15, 10)                         # the Ashen Hold (game coordinates; y=0 is the south edge)
NORTH = (0, 2)                          # the northern players (west, east)
SOUTH = (1, 3)                          # the southern players
PASSES = ((14, 15, 17, 16), (14, 5, 17, 6))    # north pass, south pass: x0, y0, x1, y1 (all Ashfall)
PASS_SIDES = ((12, 13), (18, 19))       # the columns just outside the wall: west side, east side
SERPENTS = ((5, 0), (26, 0), (12, 0))
TURTLES = ((10, 2), (21, 2))
YEARS = 80                              # the calendar starts this many years later (the Age of Banners)
START_ARM = 20
HOLD_TURNS = 100                        # after the first capture, whoever holds the Hold this many turns later wins
REINFORCE = 10                          # every this many turns, the team without the Hold gets 1 Ashsworn per capital
FIRST_ASHSWORN = 2                      # per capital of the other team, at the first capture
RAID_STEP = 40                          # a Hellspawn raid through a side pass each time the counter first passes 40, 80, 120...
BALLISTA_EVERY = 3                      # the barbarian Ballista fires at most every 3rd turn
FAITHS = (("RELIGION_HINDUISM", "BUILDING_HINDU_TEMPLE", "UNIT_HINDU_MISSIONARY", "UNIT_AOA_CLERIC_WHEEL"),
          ("RELIGION_BUDDHISM", "BUILDING_BUDDHIST_TEMPLE", "UNIT_BUDDHIST_MISSIONARY", "UNIT_AOA_CLERIC_WELL"))
HOLD_FAITH = "RELIGION_JUDAISM"         # the Flamebound Covenant

LORE = ("ASHEN CROSSING\n\n"
	"Before the Elders vanished, a single wall of mountains split the land of Korthmar in two: frozen holds rich in iron to the north, "
	"and sun-scorched river valleys rich in incense and gold to the south. Two alliances now face each other across that wall, "
	"each joining a northern hold with a southern faith. The Age of Banners has begun, and with it the old peace is wearing thin.\n\n"
	"Only three passes cut through the stone, and ash now drifts through all of them. In the widest stands the Ashen Hold, a fortress "
	"of cultists who guard Elder lore that has been lost to the world. Whoever breaks its gates will claim that lore, but the cultists "
	"remember their enemies, and those who fall may find new masters.\n\n"
	"The ash is rising. The passes will not stay quiet for long.\n\n"
	"Take the Ashen Hold. A hundred years after its gates first break, whoever holds it will rule Korthmar forever. Its walls will never be torn down.")

TAKEN = ("THE ASHEN HOLD HAS FALLEN\n\n"
	"Smoke pours from the broken gates of the Ashen Hold. Deep in its vaults lies the Elder lore the cultists hoarded for three centuries, "
	"and above them the sacred flame of the Flamebound Covenant gutters, then catches again for its new keepers.\n\n"
	"Not every cultist died on the walls. The Ashsworn, sworn to the Hold rather than to any master, have slipped through the passes "
	"under cover of the falling ash, and they have found new banners to march beneath. They will keep coming for as long as the Hold "
	"stands in other hands.\n\n"
	"The wall that kept the peace in Korthmar has become a battlefield. In one hundred years the Hold will choose its true master.\n\n"
	"- %s uncovers the Ancient Codex: +25%% mana\n"
	"- The Armageddon Counter rises by 10\n"
	"- %s declares war, and 2 Ashsworn join each of its capitals\n"
	"- Every 10 turns, 1 Ashsworn joins each capital of the team that does not hold the Hold\n"
	"- After 100 turns, whoever holds the Ashen Hold rules Korthmar")

_is = [None]

def isCrossing():
	if _is[0] is None:
		try:
			_is[0] = (CyMap().plot(0, 0).getScriptData() == TAG)
		except:
			_is[0] = False
	return _is[0]

def reset():
	_is[0] = None

def holdCity():
	p = CyMap().plot(HOLD[0], HOLD[1])
	if p.isCity():
		return p.getPlotCity()
	return None

def isHold(pCity):
	return isCrossing() and pCity is not None and (pCity.getX(), pCity.getY()) == HOLD

def teamName(iTeam):
	names = []
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isAlive() and p.getTeam() == iTeam:
			names.append(p.getCivilizationShortDescription(0))
	if not names:
		return u"A fallen alliance"
	if len(names) == 1:
		return names[0]
	return u" and ".join(names)

def teamPlayers(iTeam):
	out = []
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isAlive() and p.getTeam() == iTeam:
			out.append(i)
	return out

def otherTeam(iTeam):
	"The team of the alliance that is not iTeam (players 0-3 only)."
	for i in range(4):
		p = gc.getPlayer(i)
		if p.isAlive() and p.getTeam() != iTeam:
			return p.getTeam()
	return -1

def civUnit(iPlayer, classType):
	"This civ's own unit for a unit class (its unique unit if it has one)."
	eClass = gc.getInfoTypeForString(classType)
	if eClass == -1:
		return -1
	return gc.getCivilizationInfo(gc.getPlayer(iPlayer).getCivilizationType()).getCivilizationUnits(eClass)

def civBuilding(iPlayer, classType):
	eClass = gc.getInfoTypeForString(classType)
	if eClass == -1:
		return -1
	return gc.getCivilizationInfo(gc.getPlayer(iPlayer).getCivilizationType()).getCivilizationBuildings(eClass)

def give(iPlayer, eUnit, x, y, n, ai=UnitAITypes.NO_UNITAI):
	out = []
	if eUnit is None or eUnit < 0:
		return out
	for k in range(n):
		u = gc.getPlayer(iPlayer).initUnit(eUnit, x, y, ai, DirectionTypes.DIRECTION_SOUTH)
		if u is not None and not u.isNone():
			out.append(u)
	return out

# ---------------------------------------------------------------- the start of the game
def gameStart():
	"Once, when a new game starts on this map: capitals, the faiths, the starting units, the Hold, the sea beasts."
	if not isCrossing():
		return
	st = F().getState()
	if st.get('cross'):
		return
	st['cross'] = {'taken': -1, 'owner': -1, 'raids': 0, 'pass': 0, 'last': -1, 'over': 0, 'guards': [], 'era': -1}
	st['arm'] = START_ARM
	st['ashmax'] = START_ARM        # 11.9: starting at 20 does not drop the first Ashfall on every civ on turn 1; the next comes at 28
	F().putState(st)
	game = gc.getGame()
	pMap = CyMap()
	# 0. 11.9: Play a Scenario can leave slots empty; an empty slot gets an AI civ so both alliances are there
	fillSlots()
	# 11.10: the map size can bring a fifth civ into Play a Scenario; the Crossing is for four, so any extra civ is removed
	bScenario = removeExtras()
	# the two alliances: players 1 and 2 share a team, 3 and 4 the other (the scenario file asks for this,
	#    but the game's setup screens can hand every player a team of its own)
	allianceTeams()
	# 11.11: random starts in Play a Scenario. Each team (slots 1+2, slots 3+4) gets the west or the east side at random, and within a team
	# who takes the northern or the southern capital is random too; allies always share a side.
	# Only in Play a Scenario (it always seats you in slot 1, and brings a fifth civ we just removed); in Custom Game you
	# choose your slot, so every civ keeps the spot of the slot it took.
	if bScenario:
		(north, south) = shuffleStarts()
	else:
		(north, south) = ([NORTH[0], NORTH[1]], [SOUTH[0], SOUTH[1]])
	st = F().getState()
	st['cross']['north'] = north
	st['cross']['south'] = south
	F().putState(st)
	# 1. every civ founds its capital on its starting spot (the southern capitals need to exist for their holy cities)
	caps = {}
	for i in range(4):
		p = gc.getPlayer(i)
		if not p.isAlive():
			continue
		sp = p.getStartingPlot()
		if i in _dealt:
			sp = pMap.plot(_dealt[i][0], _dealt[i][1])      # 11.11: the spot dealt by shuffleStarts
		if sp is None or sp.isNone():
			continue
		eSettler = civUnit(i, "UNITCLASS_SETTLER")
		settlers = []
		others = []
		(u, it) = p.firstUnit(False)
		while u:
			if u.getUnitType() == eSettler:
				settlers.append(u)
			else:
				others.append(u)
			(u, it) = p.nextUnit(it, False)
		c = p.initCity(sp.getX(), sp.getY())
		if c is None or c.isNone():
			F().aoaLog("crossing: player %d could not found a capital" % i)
			continue
		caps[i] = c
		try:
			c.setPopulation(2)      # 11.10: every capital starts at size 2
		except:
			F().logError("crossing capital size")
		if settlers:
			settlers[0].kill(False, -1)
			settlers = settlers[1:]
		# the fast start: one more settler to found a second city, two soldiers, one worker
		if len(settlers) < 1:
			give(i, eSettler, sp.getX(), sp.getY(), 1, UnitAITypes.UNITAI_SETTLE)
		fighters = 0
		workers = 0
		for v in others:
			if v.isNone():
				continue
			if gc.getUnitInfo(v.getUnitType()).getWorkRate() > 0:
				workers = workers + 1
			elif v.canFight() and v.getDomainType() == DomainTypes.DOMAIN_LAND:
				fighters = fighters + 1
		if fighters < 2:
			give(i, civUnit(i, "UNITCLASS_ARCHER"), sp.getX(), sp.getY(), 2 - fighters, UnitAITypes.UNITAI_CITY_DEFENSE)
		if workers < 1:
			give(i, civUnit(i, "UNITCLASS_WORKER"), sp.getX(), sp.getY(), 1, UnitAITypes.UNITAI_WORKER)
	# 2. the southern capitals: a holy city each (which faith goes where is random), a temple, a Missionary and a Cleric
	order = [0, 1]
	if game.getSorenRandNum(2, "AoA crossing faiths") == 1:
		order = [1, 0]
	alive = []                          # the southern players whose capital exists
	for i in south:
		if caps.get(i) is not None:
			alive.append(i)
	if not alive:
		alive = caps.keys()
	for k in range(2):
		if not alive:
			break
		# if a southern capital is missing, the other southern capital (or any capital) holds both faiths
		i = south[k]
		if caps.get(i) is None:
			i = alive[0]
		c = caps.get(i)
		(rel, temple, missionary, cleric) = FAITHS[order[k]]
		eRel = iid(rel)
		makeHoly(eRel, c)
		try:
			gc.getPlayer(i).setLastStateReligion(eRel)
		except:
			F().logError("crossing state religion")
		eT = iid(temple)
		if eT != -1:
			c.setNumRealBuilding(eT, 1)
		give(i, iid(missionary), c.getX(), c.getY(), 1, UnitAITypes.UNITAI_MISSIONARY)
		give(i, iid(cleric), c.getX(), c.getY(), 1)
	# 3. the northern capitals: a Warhall and a small army
	for i in north:
		c = caps.get(i)
		if c is None:
			continue
		eB = civBuilding(i, "BUILDINGCLASS_BARRACKS")
		if eB != -1:
			c.setNumRealBuilding(eB, 1)
		give(i, civUnit(i, "UNITCLASS_AXEMAN"), c.getX(), c.getY(), 2, UnitAITypes.UNITAI_ATTACK)
		give(i, civUnit(i, "UNITCLASS_ARCHER"), c.getX(), c.getY(), 1, UnitAITypes.UNITAI_CITY_DEFENSE)
		give(i, civUnit(i, "UNITCLASS_CHARIOT"), c.getX(), c.getY(), 1, UnitAITypes.UNITAI_ATTACK)
	# 4. the Ashen Hold
	if not game.isOption(GameOptionTypes.GAMEOPTION_NO_BARBARIANS):
		pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
		if F().pirateTown(pBarb, pMap.plot(HOLD[0], HOLD[1]), "Ashen Hold", 4, ("BUILDING_WALLS", S().BALLISTA), (), 40):
			hc = holdCity()
			if hc is not None:
				makeHoly(iid(HOLD_FAITH), hc)
			st = F().getState()
			guardsFill(st['cross'])
			F().putState(st)
			# 11.10: an Axeman joins the garrison at the start (not counted among the guards, so it is never replaced)
			eAxe = iid("UNIT_AXEMAN")
			if eAxe != -1:
				give(pBarb.getID(), eAxe, HOLD[0], HOLD[1], 1, UnitAITypes.UNITAI_CITY_DEFENSE)
	# 5. the sea beasts
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	for (x, y) in SERPENTS:
		give(pBarb.getID(), iid("UNIT_WILD_SERPENT"), x, y, 1, UnitAITypes.UNITAI_ANIMAL)
	for (x, y) in TURTLES:
		give(pBarb.getID(), iid("UNIT_WILD_TURTLE"), x, y, 1, UnitAITypes.UNITAI_ANIMAL)
	# 11.12: the game showed every civ the land around its slot's spot before the starts were dealt; once everyone is in
	# place, each team keeps only the tiles it can see now (otherwise you would see where the old spots were)
	if bScenario:
		fogReset()
	F().aoaLog("crossing: set up, %d capitals" % len(caps))

STARTS = ((5, 14), (5, 6), (26, 14), (26, 6))   # players 1-4: north-west, south-west, north-east, south-east

def fillSlots():
	"Gives every empty slot of the four an AI civ (a random civ nobody else plays) on its fixed start."
	game = gc.getGame()
	used = []
	for i in range(4):
		if gc.getPlayer(i).isAlive():
			used.append(gc.getPlayer(i).getCivilizationType())
	for i in range(4):
		p = gc.getPlayer(i)
		if p.isAlive():
			continue
		civs = []
		for c in range(gc.getNumCivilizationInfos()):
			ci = gc.getCivilizationInfo(c)
			if ci.isAIPlayable() and c not in used:
				civs.append(c)
		if not civs:
			continue
		eCiv = civs[game.getSorenRandNum(len(civs), "AoA crossing civ")]
		leaders = []
		for l in range(gc.getNumLeaderHeadInfos()):
			if gc.getCivilizationInfo(eCiv).isLeaders(l):
				leaders.append(l)
		if not leaders:
			continue
		eLeader = leaders[game.getSorenRandNum(len(leaders), "AoA crossing leader")]
		try:
			game.addPlayer(i, eLeader, eCiv)
		except:
			F().logError("crossing add player")
			continue
		p = gc.getPlayer(i)
		if not p.isAlive():
			F().aoaLog("crossing: slot %d could not be filled" % i)
			continue
		used.append(eCiv)
		(x, y) = STARTS[i]
		try:
			p.setStartingPlot(CyMap().plot(x, y), True)
		except:
			F().logError("crossing start plot")
		# the same starting techs as the civs already in the game
		iTeam = p.getTeam()
		for j in range(4):
			q = gc.getPlayer(j)
			if j == i or not q.isAlive() or q.getTeam() == iTeam:
				continue
			pFrom = gc.getTeam(q.getTeam())
			for t in range(gc.getNumTechInfos()):
				if pFrom.isHasTech(t) and not gc.getTeam(iTeam).isHasTech(t):
					gc.getTeam(iTeam).setHasTech(t, True, i, False, False)
			break
		give(i, civUnit(i, "UNITCLASS_SETTLER"), x, y, 1, UnitAITypes.UNITAI_SETTLE)

_dealt = {}

def shuffleStarts():
	"""Deals the four start spots: returns (north, south), each the [west, east] player. Moves every unit a player has
	to its new spot and makes it the player's starting plot."""
	game = gc.getGame()
	pairs = [[0, 1], [2, 3]]
	if game.getSorenRandNum(2, "AoA crossing sides") == 1:
		pairs = [[2, 3], [0, 1]]           # pairs[0] takes the west side, pairs[1] the east
	for pr in pairs:
		if game.getSorenRandNum(2, "AoA crossing north") == 1:
			pr.reverse()                   # pr[0] takes the north, pr[1] the south
	north = [pairs[0][0], pairs[1][0]]
	south = [pairs[0][1], pairs[1][1]]
	spots = {north[0]: STARTS[0], south[0]: STARTS[1], north[1]: STARTS[2], south[1]: STARTS[3]}
	_dealt.clear()
	_dealt.update(spots)
	pMap = CyMap()
	for i in range(4):
		p = gc.getPlayer(i)
		if not p.isAlive():
			continue
		(x, y) = spots[i]
		try:
			p.setStartingPlot(pMap.plot(x, y), True)
		except:
			F().logError("crossing start plot")
		units = []
		(u, it) = p.firstUnit(False)
		while u:
			units.append(u)
			(u, it) = p.nextUnit(it, False)
		for u in units:
			if u.getX() != x or u.getY() != y:
				try:
					u.setXY(x, y, False, True, False)
				except:
					F().logError("crossing move unit")
	return (north, south)

def fogReset():
	"Hides from every civ team each tile it has seen but cannot see now."
	pMap = CyMap()
	teams = []
	for i in range(4):
		p = gc.getPlayer(i)
		if p.isAlive() and p.getTeam() not in teams:
			teams.append(p.getTeam())
	for k in range(pMap.numPlots()):
		q = pMap.plotByIndex(k)
		for t in teams:
			try:
				if q.isRevealed(t, False) and not q.isVisible(t, False):
					q.setRevealed(t, False, False, -1)
			except:
				F().logError("crossing fog")
				return

def removeExtras():
	"""Removes every civ beyond the four (its units and any city) before the game begins. Returns True if there was one:
	only Play a Scenario brings a fifth civ (the map size asks for five), Custom Game seats exactly four."""
	found = False
	for i in range(4, gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if not p.isAlive():
			continue
		found = True
		try:
			units = []
			(u, it) = p.firstUnit(False)
			while u:
				units.append(u)
				(u, it) = p.nextUnit(it, False)
			for u in units:
				u.kill(False, -1)
			cities = []
			(c, it) = p.firstCity(False)
			while c:
				cities.append(c)
				(c, it) = p.nextCity(it, False)
			for c in cities:
				c.kill()
			F().aoaLog("crossing: removed extra civ %d" % i)
		except:
			F().logError("crossing remove extra civ")
	return found

def allianceTeams():
	for (a, b) in ((0, 1), (2, 3)):
		pa = gc.getPlayer(a)
		pb = gc.getPlayer(b)
		if not pa.isAlive() or not pb.isAlive() or pa.getTeam() == pb.getTeam():
			continue
		try:
			gc.getTeam(pa.getTeam()).addTeam(pb.getTeam())
		except:
			F().logError("crossing teams")
	# the alliances start at peace with each other and know each other
	try:
		t0 = gc.getPlayer(0).getTeam()
		t1 = gc.getPlayer(2).getTeam()
		if t0 != t1:
			gc.getTeam(t0).meet(t1, False)
	except:
		F().logError("crossing meet")

def makeHoly(eRel, c):
	"""Founds a faith in city c the way the game does when a tech founds it (the faith counts as founded, so the game
	never hands it out again). The city's owner has only this city at game start, so the faith lands there."""
	if eRel == -1 or c is None:
		return
	game = gc.getGame()
	try:
		if game.getReligionGameTurnFounded(eRel) < 0:
			gc.getPlayer(c.getOwner()).foundReligion(eRel, eRel, False)
	except:
		F().logError("crossing found faith")
	try:
		h = game.getHolyCity(eRel)
		if h is None or h.isNone() or h.getX() != c.getX() or h.getY() != c.getY():
			game.setHolyCity(eRel, c, False)
	except:
		F().logError("crossing holy city")
	try:
		if not c.isHasReligion(eRel):
			c.setHasReligion(eRel, True, False, False)
	except:
		F().logError("crossing religion")

# ---------------------------------------------------------------- the Hold's garrison while the barbarians hold it
def guardCount(era):
	return min(1 + max(era, 1), 4)

def guardsFill(cr):
	"Bring the Hold's defenders up to this era's number (2 in the Age of Banners, up to 4); a new era replaces them."
	hc = holdCity()
	if hc is None or hc.getOwner() != gc.getBARBARIAN_PLAYER():
		return
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	era = F().spireEra()
	if era != cr.get('era', -1):
		F().spireKill(cr.get('guards', []))
		cr['guards'] = []
		cr['era'] = era
	cr['guards'] = F().spireAlive(cr.get('guards', []))
	eU = F().spireUnit('def', era)
	if eU < 0:
		return
	while len(cr['guards']) < guardCount(era):
		u = pBarb.initUnit(eU, HOLD[0], HOLD[1], UnitAITypes.UNITAI_CITY_DEFENSE, DirectionTypes.DIRECTION_SOUTH)
		if u is None or u.isNone():
			break
		cr['guards'].append(u.getID())

def holdBallista(hc):
	"The barbarians' Ballista: at most every 3rd turn, a free shot at the strongest enemy unit within 4 tiles."
	if not S().hasBallista(hc):
		return
	st = F().getState()
	q = S().ballistaBest(hc)
	if q is not None:
		S().ballistaFire(hc, q, st)
		F().putState(st)

# ---------------------------------------------------------------- every turn
def gameTurn(iTurn):
	"Start of every game turn. Reads the state once; most turns nothing more happens."
	if not isCrossing():
		return
	st = F().peekState()
	if not st or not st.get('cross'):
		return
	cr = st['cross']
	if cr.get('over'):
		return
	hc = holdCity()
	if cr['taken'] < 0:
		if hc is not None and hc.getOwner() == gc.getBARBARIAN_PLAYER():
			if iTurn % BALLISTA_EVERY == 0:
				holdBallista(hc)
			if iTurn % 10 == 0 or F().spireEra() != cr.get('era', -1):
				st = F().getState()
				guardsFill(st['cross'])
				F().putState(st)
	else:
		since = iTurn - cr['taken']
		if hc is not None and since > 0 and since % REINFORCE == 0 and since < HOLD_TURNS:
			holder = gc.getPlayer(hc.getOwner()).getTeam()
			t = otherTeam(holder)
			if t != -1:
				ashsworn(t, 1)
		if since >= HOLD_TURNS and hc is not None:
			st = F().getState()
			st['cross']['over'] = 1
			F().putState(st)
			holder = gc.getPlayer(hc.getOwner()).getTeam()
			F().msgAllHumans("THE HOLD CHOOSES ITS MASTER\n\nA hundred years have passed since the gates of the Ashen Hold first broke. "
				"Its banners now fly for %s, and both sides of the wall answer to them." % teamName(holder))
			gc.getGame().setWinner(holder, iid("VICTORY_DOMINATION"))
			return
	raidCheck()

def raidCheck():
	"A Hellspawn raid through a side pass the first time the counter reaches 40, 80, 120 and so on; it splits west and east."
	st = F().peekState()
	cr = st['cross']
	n = st['arm'] // RAID_STEP
	if n <= cr.get('raids', 0):
		return
	st = F().getState()
	cr = st['cross']
	while cr['raids'] < n:
		cr['raids'] = cr['raids'] + 1
		k = cr.get('pass', 0)
		cr['pass'] = 1 - k
		passRaid(st, k)
	F().putState(st)

def passRaid(st, k):
	(x0, y0, x1, y1) = PASSES[k]
	size = F().raidSize(st['arm'])
	half = (size + 1) // 2
	for side in (0, 1):
		# the target: the player on this side of the wall whose capital is nearest the pass (north pass: the northern player)
		if k == 0:
			iTarget = st['cross'].get('north', NORTH)[side]
		else:
			iTarget = st['cross'].get('south', SOUTH)[side]
		p = gc.getPlayer(iTarget)
		if not p.isAlive():
			continue
		spots = []
		pMap = CyMap()
		for x in PASS_SIDES[side]:
			for y in range(y0, y1 + 1):
				q = pMap.plot(x, y)
				if not q.isNone() and not q.isWater() and not q.isPeak() and not q.isCity() and not q.isUnit():
					spots.append((x, y))
		if not spots:
			continue
		(sx, sy) = spots[gc.getGame().getSorenRandNum(len(spots), "AoA crossing raid")]
		iUnit = iid(F().RAID_UNITS[min(p.getCurrentEra(), len(F().RAID_UNITS) - 1)])
		if iUnit == -1:
			continue
		pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
		ids = []
		n = half
		if side == 1:
			n = size - half
		if n < 1:
			n = 1
		for j in range(n):
			u = pBarb.initUnit(iUnit, sx, sy, UnitAITypes.UNITAI_ATTACK, DirectionTypes.DIRECTION_SOUTH)
			try:
				u.setName("Hellspawn")
			except:
				pass
			F().weakenRaid(u, iTarget)
			ids.append(u.getID())
		F().registerBand(st, iTarget, ids)
	where = "northern"
	if k == 1:
		where = "southern"
	for i in range(4):
		if gc.getPlayer(i).isAlive() and gc.getPlayer(i).isHuman():
			F().fadeMessage(i, "Hellspawn pour out of the ash in the %s pass, on both sides of the wall." % where, x0, y0)

# ---------------------------------------------------------------- the Ashsworn
def ashsworn(iTeam, n):
	"n Ashsworn (the strongest melee unit of the current era) join the capital of every player on this team."
	era = F().spireEra()
	eU = F().spireUnit('foot', era)
	if eU < 0:
		return
	for i in teamPlayers(iTeam):
		p = gc.getPlayer(i)
		c = p.getCapitalCity()
		if c is None or c.isNone():
			continue
		eMine = civUnit(i, gc.getUnitClassInfo(gc.getUnitInfo(eU).getUnitClassType()).getType())
		if eMine < 0:
			eMine = eU
		for u in give(i, eMine, c.getX(), c.getY(), n, UnitAITypes.UNITAI_ATTACK):
			try:
				u.setName(u"Ashsworn " + gc.getUnitInfo(eMine).getDescription())
			except:
				pass
		if p.isHuman():
			if n == 1:
				F().fadeMessage(i, "An Ashsworn deserter from the Hold joins your army in %s." % c.getName(), c.getX(), c.getY())
			else:
				F().fadeMessage(i, "%d Ashsworn deserters from the Hold join your army in %s." % (n, c.getName()), c.getX(), c.getY())

# ---------------------------------------------------------------- the first capture
def cityAcquired(iOld, iNew, pCity):
	if not isHold(pCity):
		return
	st = F().getState()
	cr = st.get('cross')
	if not cr or cr['taken'] >= 0 or iOld != gc.getBARBARIAN_PLAYER() or iNew >= 4:
		F().putState(st)
		return
	cr['taken'] = gc.getGame().getGameTurn()
	F().spireKill(cr.get('guards', []))
	cr['guards'] = []
	st['arm'] = st['arm'] + 10
	F().putState(st)
	# the barbarians' Ballista does not survive this capture (later captures follow the usual rules)
	try:
		eB = S().ballistaId()
		if eB != -1:
			pCity.setNumRealBuilding(eB, 0)
	except:
		F().logError("crossing ballista")
	iTeam = gc.getPlayer(iNew).getTeam()
	eT = iid(F().CODEX_TECH)
	if eT != -1:
		try:
			gc.getTeam(iTeam).setHasTech(eT, True, iNew, False, False)
		except:
			F().logError("crossing codex")
	t = otherTeam(iTeam)
	if t != -1:
		try:
			if not gc.getTeam(t).isAtWar(iTeam):
				gc.getTeam(t).declareWar(iTeam, True, WarPlanTypes.NO_WARPLAN)
		except:
			F().logError("crossing war")
		ashsworn(t, FIRST_ASHSWORN)
	text = TAKEN % (teamName(iTeam), teamName(t))
	for i in range(4):
		if gc.getPlayer(i).isAlive() and gc.getPlayer(i).isHuman():
			F().msg(i, text, pCity.getX(), pCity.getY())
	F().aoaLog("crossing: the Hold taken by player %d on turn %d" % (iNew, gc.getGame().getGameTurn()))

def canRaze(pCity):
	return not isHold(pCity)

# ---------------------------------------------------------------- what the player sees
def hudText():
	"The line after the mana readout: who holds the Hold and how long is left. Empty outside this map."
	if not isCrossing():
		return u""
	st = F().peekState()
	if not st or not st.get('cross'):
		return u""
	cr = st['cross']
	hc = holdCity()
	if cr['taken'] < 0:
		return u"  |  Ashen Hold: held by the cultists"
	if hc is None:
		return u""
	if cr.get('over'):
		return u"  |  Ashen Hold: %s" % teamName(gc.getPlayer(hc.getOwner()).getTeam())
	left = HOLD_TURNS - (gc.getGame().getGameTurn() - cr['taken'])
	return u"  |  Ashen Hold: held by %s, %d turns left" % (teamName(gc.getPlayer(hc.getOwner()).getTeam()), max(0, left))
