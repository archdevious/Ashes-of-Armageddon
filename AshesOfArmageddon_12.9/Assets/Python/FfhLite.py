## FfhLite.py - "Ashes of Armageddon" for Civilization IV: Beyond the Sword
##
## A Python-only mod inspired by Fall from Heaven 2. Systems:
##   1. Mana Nodes   - hidden magical sites seeded on the map; owning one gives mana.
##   2. Rituals      - mana accumulates per civ and is spent on 13 rituals, each unlocked
##                     by a technology. Players buy them in the Ritual Advisor; the
##                     computer civs cast random ones.
##   3. Armageddon   - a world counter that rises over time, passes six stages,
##                     spawns Hellspawn raids and Ashfall.
##   4. Calendar     - Elder Age / Ember Age date in the top bar.
##   5. Ash Priest   - a unit that scrubs Ashfall and builds Ley Wells (double mana) on nodes.
##   6. Mana Advisor - a screen listing every source of mana you currently have.
##   7. Maps         - the Sundered Realm map script and the Five Wells world place the
##                     mana sources themselves (see makeNodes); other maps get random ones.
##
## Written for Python 2.4 (what BtS ships): no 'with', no 'x if y else z',
## no 'except E as e', no str.format. Every hook is wrapped so a bug in this
## mod logs to PythonErr.log instead of breaking the base game.

from CvPythonExtensions import *
import CvEventManager
import CvUtil
try:
	import cPickle as pickle    # the fast built-in packer; reads and writes the same format
except:
	import pickle
import time
import traceback
import sys
import math
import CvScreenEnums

gc = CyGlobalContext()

# ---------------------------------------------------------------- tuning
MANA_PER_NODE      = 3     # mana per turn for each owned node
LEY_WELL_MANA      = 6     # mana per turn for an owned node that has a Ley Well on it
RITUAL_COST_STEP   = 10    # Quick: every ritual cast raises the price of ALL rituals by this
RITUAL_COST_STEP_SLOW = 10  # Normal: the same, but by this
RITUAL_COST_STEP_EPIC = 10  # Epic
RITUAL_COST_STEP_MARATHON = 10  # Marathon
RITUAL_EXTRA_SLOW  = 20    # Normal, Epic, Marathon: every ritual but the Final Rite costs this much more
RITUAL_COOLDOWN    = 5     # turns before the same ritual can be cast again
RITUAL_COOLDOWN_OATH = 3   # the same, while you own The Standing Oath
OATH_EXTRA_MANA    = 2     # The Standing Oath gives this much on top of the 2 every world wonder gives (4 in all)
CIRCLE_MANA_PER_WELL = 2   # Binding Circle: mana per turn for each of your Ley Wells in the city's radius
CIRCLE_XP          = 2     # Binding Circle: experience given to every Aegis built there
CIRCLE = "BUILDING_BINDING_CIRCLE"
OATH = "BUILDING_STANDING_OATH"
MASTERY = "PROMOTION_LEY_MASTERY"
# Aegis III, IV and V are checked once, when built: +4% of base strength for every intact Ley Well their owner holds (up to 25 wells = +100%),
# given as the five promotions below (worth 4, 8, 16, 32 and 64 percent, so any count from 0 to 25 can be made) and never changed afterwards.
_AEGIS_KINDS = ("CELESTIAL", "LIFE", "MIND", "SPIRIT", "PRIMAL")   # the same order as SOURCE_TYPES
MANA_CHECK_UNITS = tuple(["UNIT_AEGIS_%s_%d" % (_k, _t) for _k in _AEGIS_KINDS for _t in (3, 4, 5)])
MANA_BOUND = ("PROMOTION_MANA_BOUND_1", "PROMOTION_MANA_BOUND_2", "PROMOTION_MANA_BOUND_3", "PROMOTION_MANA_BOUND_4", "PROMOTION_MANA_BOUND_5")
MANA_CHECK_MAX = 25
CIRCLE_BOUND = "PROMOTION_CIRCLE_BOUND"   # +20% of base strength: any Aegis built in a Binding Circle city once its owner knows the Art of War
CIRCLE_BOUND_TECH = "TECH_MILITARY_SCIENCE"
HEARTH_TECH = "TECH_UTOPIA"               # Common Hearth (9.6): any Aegis built afterwards takes a free promotion per connected source
# the free promotion for each kind of source (the same order as SOURCE_TYPES: Celestial, Life, Mind, Spirit, Primal)
HEARTH_PROMOTIONS = ("PROMOTION_SENTRY", "PROMOTION_MEDIC1", "PROMOTION_DRILL1", "PROMOTION_MARCH", "PROMOTION_WOODSMAN1")
BINDER = "SPECIALIST_LEY_BINDER"    # hidden free specialist, 2 hammers, one per Ley Well a Binding Circle reaches
# The Aegis (9.6): the kind of mana source (an index into SOURCE_TYPES) whose Ley Well each one needs. 5 = the white Aegis I, which needs a
# Ley Well of any kind. From Aegis II on every Aegis is one of the five kinds: UNIT_AEGIS_LIFE is Life Aegis II, UNIT_AEGIS_LIFE_3 Life Aegis III...
AEGIS_KIND = {"UNIT_AEGIS": 5}
for _i in range(len(_AEGIS_KINDS)):
	AEGIS_KIND["UNIT_AEGIS_%s" % _AEGIS_KINDS[_i]] = _i
	for _t in (3, 4, 5):
		AEGIS_KIND["UNIT_AEGIS_%s_%d" % (_AEGIS_KINDS[_i], _t)] = _i
BASTION_RELIEF     = 3     # The Hallowed Bastion (the good wonder) pushes the counter back when finished
EVENT_EXPIRE       = 3     # turns after which an unanswered event window is forgotten
RAZE_PENALTY       = 5     # a razed city pushes the counter forward
WHISPER_CHANCE     = 15    # percent per turn that Whispers at a Mana Source fires while an untriggered source type is yours
EVENT_CHANCE       = 4     # percent per turn that an eligible one-time event fires
EVENT_GAP          = 4     # 11.6: at most one event (Whispers included) every 4 turns for the same player
ASH_BARGAIN_AGE    = 10    # turns Ashfall must sit unscrubbed before the Ash Bargain event
STRONG_RATIO       = 1.3   # a Hellspawn force this many times a city's defense assaults it
BAND_REACH         = 12    # how far from a warband a city counts as within reach
BAND_STUCK_TURNS   = 6     # turns without progress before a Hellspawn unit is handed back to the game's own AI
USE_POPUPS         = True  # True: mod messages are windows you close with OK
                           # False: they fade out after 15 seconds instead
HUD_LEFT_MARGIN    = 15    # pixels between the mana readout and the left screen edge
HUD_Y              = 100   # pixels down from the top of the screen
DEBUG              = True  # True: show any mod error in a window (once per error)
DIAG               = False # True: on the first turn of each session, show a few lines on screen about what the mod sees, and send one test window
MOD_VERSION        = "12.8"
TIMING             = False # True: write how long each part of the mod took to PythonDbg.log every turn
                           # (needs LoggingEnabled = 1 in CivilizationIV.ini)
ELDER_START        = 362   # the Elder Age counts up from this year, one per turn
PREFIX             = "FFHL1:"

# Armageddon. The counter passes six stages; raids begin at the second one.
ARM_THRESHOLDS = [20, 40, 70, 100, 150, 200]
ARM_MESSAGES = [
	"The Veil grows thin and sulfur drifts on the wind. Darkness is gathering, and the Hellspawn will soon cross over. Prepare your defenses.",
	"Hellspawn gather at the edges of the world.",
	"The sky bleeds red and the dead stir in their graves.",
	"Armageddon is upon the world. The last age has begun.",
	"The Veil tears open. Hellspawn pour through in numbers, and no realm is safe.",
	"The Last Hour has come. Nothing stands between the realms and the dark."]
RAID_FIRST_COUNTER = 40    # raids can begin once the counter reaches this
RAID_CAP_PERCENT   = 25.0  # raid chance cap per turn on Normal speed
RAID_BONUS_PERCENT = 3.0   # extra chance for every missed roll (Normal speed)
ASHFALL_FIRST      = 20    # Ashfall starts at this counter value...
ASHFALL_EVERY      = 8     # ...and again every this many counter points (20, 28, 36...)

# (game speed, counter starts at turn, +1 every N turns, raid chance factor,
#  raid-free turns after a raid, turns of calm from one Seal the Veil); the second number is
# 'turns for each +1 on the counter' and may be fractional
SPEEDS = (("GAMESPEED_QUICK", 13, 2.7, 1.5, 1, 5),
          ("GAMESPEED_NORMAL", 20, 4.0, 1.0, 2, 8),
          ("GAMESPEED_EPIC", 30, 6.7, 2.0 / 3.0, 3, 12),
          ("GAMESPEED_MARATHON", 60, 12.0, 1.0 / 3.0, 4, 20))

RAID_UNITS = ["UNIT_HELLSPAWN_AXEMAN", "UNIT_HELLSPAWN_AXEMAN", "UNIT_HELLSPAWN_MACEMAN",
              "UNIT_HELLSPAWN_MUSKETMAN", "UNIT_HELLSPAWN_RIFLEMAN", "UNIT_HELLSPAWN_INFANTRY"]
HERO_UNITS = ["UNIT_PROPHET", "UNIT_ARTIST", "UNIT_MERCHANT", "UNIT_ENGINEER",
              "UNIT_GREAT_GENERAL", "UNIT_GREAT_SPY"]

# ---------------------------------------------------------------- helpers
_ids = {}

def iid(name):
	"The game's number for a type name (UNIT_..., BUILDING_...), looked up once and remembered."
	v = _ids.get(name)
	if v is None:
		v = gc.getInfoTypeForString(name)
		if v != -1:
			_ids[name] = v
	return v

# ---- timing switch (TIMING above). Each part adds its time here; the total is logged once per turn.
_times = {}
_counts = {}

def tAdd(key, t0):
	"Add the time since t0 (from time.clock()) to one part of the mod."
	dt = time.clock() - t0
	_times[key] = _times.get(key, 0.0) + dt
	_counts[key] = _counts.get(key, 0) + 1

TIMING_LABELS = (("armageddon", "Armageddon counter, raids and Ashfall"),
                 ("players", "Computer civs' turns (mana, rituals)"),
                 ("human", "Your turn start (mana, events, heroes)"),
                 ("hellspawn", "Hellspawn warband orders"),
                 ("canBuild", "Ley Well build checks"),
                 ("unitMove", "Unit move checks"),
                 ("state", "Reading and saving the mod's data"))

def timingReport(iTurn):
	"Write last turn's timings to PythonDbg.log and start counting again."
	if not TIMING:
		return
	try:
		total = 0.0
		lines = []
		for (key, label) in TIMING_LABELS:
			t = _times.get(key, 0.0)
			n = _counts.get(key, 0)
			if key not in ("state",):
				total = total + t
			lines.append("   %-40s %8.1f ms  (%d calls)" % (label, t * 1000.0, n))
		CvUtil.pyPrint("Ashes of Armageddon timing, turn %d: mod total %.1f ms" % (iTurn - 1, total * 1000.0))
		for l in lines:
			CvUtil.pyPrint(l)
	except:
		pass
	_times.clear()
	_counts.clear()

_shownErrors = {}

def aoaLog(msg):
	"Append one line to AoA_MapLog_1.txt, first beside this script (inside the mod folder), then Logs, then the game folder. Never raises."
	paths = []
	try:
		import os
		paths.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "AoA_MapLog_1.txt"))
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

try:
	import AoaMusic_1      # 10.22: loading it stops a song left playing from before a reload (quit to menu)
except:
	pass

def logError(where):
	tb = traceback.format_exc()
	try:
		sys.stderr.write("FfhLite error in %s:\n%s\n" % (where, tb))
	except:
		pass
	try:
		CvUtil.pyPrint("FfhLite error in %s:\n%s" % (where, tb))
	except:
		pass
	if DEBUG:
		try:
			last = tb.strip().split("\n")[-1]
			key = where + last
			if key not in _shownErrors:
				_shownErrors[key] = 1
				for i in range(gc.getMAX_CIV_PLAYERS()):
					p = gc.getPlayer(i)
					if p.isAlive() and p.isHuman():
						try:
							fadeMessage(i, "FfhLite error in %s: %s" % (where, last), -1, -1, 60)
						except:
							pass
						popup(i, "FfhLite error in %s:\n%s" % (where, last))
						break
		except:
			pass

def popup(iPlayer, text):
	"Show a window that stays until the player clicks OK."
	if isinstance(text, str) and hasattr(text, "decode"):
		text = text.decode("utf-8", "replace")
	info = CyPopupInfo()
	info.setButtonPopupType(ButtonPopupTypes.BUTTONPOPUP_TEXT)
	info.setText(text)
	info.addPopup(iPlayer)

def fadeMessage(iPlayer, text, x=-1, y=-1, secs=15):
	"Old-style message that fades after 15 seconds (clickable if it has a location)."
	color = ColorTypes(iid("COLOR_YELLOW"))
	CyInterface().addMessage(iPlayer, True, secs, text, "",
		InterfaceMessageTypes.MESSAGE_TYPE_MINOR_EVENT, None, color,
		x, y, x != -1, x != -1)

# Whose turn it is, as far as the mod has seen (-1: between turns, or just after loading a game).
_turnOf = [-1]

def isPlayersTurn(iPlayer):
	if _turnOf[0] != -1:
		return _turnOf[0] == iPlayer
	try:
		return gc.getPlayer(iPlayer).isTurnActive()
	except:
		return True

def flushMessages(iPlayer):
	"Start of a human turn: show the messages that arrived during other players' turns, oldest first."
	try:
		st = getState()
		q = st['msgq'].get(iPlayer, [])
		if not q:
			return
		del st['msgq'][iPlayer]
		putState(st)
		for (text, x, y) in q:
			popup(iPlayer, text)
			if x != -1:
				try:
					CyCamera().JustLookAtPlot(CyMap().plot(x, y))
				except:
					pass
	except:
		logError("flushMessages")

def msg(iPlayer, text, x=-1, y=-1):
	"""Tell a human player something. A popup with an OK button unless USE_POPUPS is off.
	A popup that arrives during someone else's turn waits until the start of the player's own turn
	(the game can drop popups added then)."""
	if not gc.getPlayer(iPlayer).isHuman():
		return
	if USE_POPUPS and not isPlayersTurn(iPlayer):
		try:
			st = getState()
			st['msgq'].setdefault(iPlayer, []).append((text, x, y))
			putState(st)
			return
		except:
			logError("msg queue")
	if USE_POPUPS:
		try:
			popup(iPlayer, text)
			if x != -1:
				try:
					CyCamera().JustLookAtPlot(CyMap().plot(x, y))
				except:
					pass
			return
		except:
			logError("popup")
	fadeMessage(iPlayer, text, x, y)

WELCOME_INTRO = ("ASHES OF ARMAGEDDON\n\n"
	"Welcome, ruler, to a world on the edge of ruin. It has been 362 winters since the Elders disappeared, and the Veil between realms is wearing thin.\n\n"
	"This mod was built by Devious and Claude, with help from Sylvan.")
WELCOME_MANA = ("MANA SOURCES\n"
	"Mana wells up from many hidden sources scattered across the land: fallen starlight, "
	"living springs, restless minds, the unquiet dead, and the raw elements themselves. "
	"Whoever claims them holds the power to turn back the dark. "
	"Go now, and wake what still sleeps beneath the ash.\n\n"
	"MANA\n"
	"Every city produces mana. Larger cities make more, and so do certain buildings, "
	"religion, and most world wonders. "
	"The Mana Advisor, the left most advisor with the university icon (or Ctrl+Shift+N), lists every source of it.")
WELCOME_RITUALS = ("RITUALS\n"
	"Spend your mana in the Ritual Advisor. Click the Archmage button at the top right "
	"of the screen, or press Ctrl+Shift+M. Each ritual is unlocked by a technology, and "
	"every ritual you cast makes all of them cost more. Rival civilizations cast random "
	"rituals on their own.")
WELCOME_ARM = ("ARMAGEDDON\n"
	"Darkness rises as the ages pass, and faster when cities are razed. "
	"As it climbs, Ashfall spreads across the land and Hellspawn raiders cross the Veil "
	"to attack the realms. Ash Readers can scrub the Ashfall away.")
WELCOME_PAGES = [
	WELCOME_INTRO + "\n\n" + WELCOME_MANA,
	WELCOME_RITUALS + "\n\n" + WELCOME_ARM + "\n\n"
	"Your mana and the Armageddon counter are always shown near the top left of the screen. Good luck."
]
# 12.7: a player without Arcane Lore is not told about mana until they learn it
WELCOME_PAGES_PLAIN = [
	WELCOME_INTRO + "\n\n" + WELCOME_ARM + "\n\n"
	"The Armageddon counter is always shown near the top left of the screen. Good luck."
]
ARCANE_PAGE = "ARCANE LORE\nYour scholars have learned to gather mana and hold it. Until now every drop of it was lost.\n\n" + WELCOME_MANA + "\n\n" + WELCOME_RITUALS

ARCANE_TECH = "TECH_MYSTICISM"     # 12.7: Arcane Lore. Without it, mana is lost each turn and nothing that costs mana can be cast

def hasArcane(iPlayer):
	"12.7: has this player's team learned Arcane Lore?"
	try:
		return gc.getTeam(gc.getPlayer(iPlayer).getTeam()).isHasTech(iid(ARCANE_TECH))
	except:
		return True

def arcaneLearned(eTech, iTeam, iPlayer):
	"12.7: learning Arcane Lore (after the game has begun) explains mana to every human player of the team."
	if eTech != iid(ARCANE_TECH) or gc.getGame().getGameTurn() <= gc.getGame().getStartTurn():
		return
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isAlive() and p.isHuman() and p.getTeam() == iTeam:
			msg(i, ARCANE_PAGE)

def welcomePages(iPlayer):
	"12.8: everyone gets the full opening windows again (mana and rituals explained); only the advisors wait for Arcane Lore."
	return WELCOME_PAGES

_diagDone = {}

def diagReport(iPlayer):
	"""First turn of each session: say on screen (not in a window) what the mod sees, then send one test window.
	If the yellow lines show but the test window does not, the game itself is hiding popups."""
	if iPlayer in _diagDone:
		return
	_diagDone[iPlayer] = 1
	lines = ["Ashes of Armageddon %s: the mod's scripts are running." % MOD_VERSION]
	pMap = CyMap()
	kind = "other"
	try:
		if isAethyn(pMap):
			kind = "Aethyn"
		elif isFiveWells(pMap):
			kind = "Five Wells"
		else:
			kind = pMap.getMapScriptName()
	except:
		kind = "unknown"
	humans = 0
	civs = 0
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isAlive():
			civs = civs + 1
			if p.isHuman():
				humans = humans + 1
	lines.append("Map: %s (%d x %d), %d civs, %d human." % (kind, pMap.getGridWidth(), pMap.getGridHeight(), civs, humans))
	try:
		st = getState()
		lines.append("Mana sources: %d." % len(st['nodes']))
		if st.get('aethynNote'):
			lines.append(st['aethynNote'])
	except:
		logError("diagReport state")
	lines.append("A test window is being sent now. If you do not see it, the game is hiding popups (Options, Game, Minimize Pop-ups).")
	for text in lines:
		fadeMessage(iPlayer, text, -1, -1, 45)
	popup(iPlayer, "TEST WINDOW from Ashes of Armageddon %s.\n\nIf you can read this, popups work. If you saw the yellow lines on screen but not this window, the game is hiding popups." % MOD_VERSION)

# The intro movie: wanted once per new game, started from the first redraw of the main screen
# (a screen opened during onGameStart is dropped by the game), the opening windows wait until it closes.
_movie = {'wanted': 0, 'open': 0, 't': 0.0}

def playIntroMovie():
	"Start the intro movie. Never raises. Returns 1 if the movie screen opened."
	try:
		if CyGame().isNetworkMultiPlayer():
			return 0
		import CvScreensInterface
		CvScreensInterface.showAoaIntro([])
		_movie['open'] = 1
		_movie['t'] = time.time()
		aoaLog("intro movie: started")
		return 1
	except:
		logError("intro movie")
		try:
			fadeMessage(gc.getGame().getActivePlayer(), "Ashes of Armageddon: the intro movie could not start (the game went on without it).")
		except:
			pass
	return 0

def introMovieOpen():
	"Is the movie still up? Safe: if the screen is gone, or after 90 seconds, the opening windows go ahead."
	if not _movie['open']:
		return 0
	try:
		if time.time() - _movie['t'] > 90:
			_movie['open'] = 0
			return 0
		import CvScreensInterface
		if not CvScreensInterface.aoaIntro.getScreen().isActive():
			_movie['open'] = 0
			return 0
	except:
		_movie['open'] = 0
		return 0
	return 1

def introMovieClosed():
	_movie['open'] = 0

# The Way of the Hidden Current takes a coastal holy city when its founder has one. The game picks the holy city inside
# its own founding code (and reports the founding from inside it), so the move waits for the next player's turn start.
SEA_FAITH = "RELIGION_TAOISM"
_seaHolyPending = []

def seaHolyTarget(eRel):
	"The founder's best coastal city for the faith, or None when the holy city is already coastal or there is no coastal city."
	pHoly = gc.getGame().getHolyCity(eRel)
	if pHoly is None or pHoly.isNone():
		return None
	water = gc.getMIN_WATER_SIZE_FOR_OCEAN()
	if pHoly.isCoastal(water):
		return None
	best = None
	bestV = -1
	for c in cityList(pHoly.getOwner()):
		if not c.isCoastal(water):
			continue
		n = 1
		for r in range(gc.getNumReligionInfos()):
			if c.isHasReligion(r):
				n = n + 1
		v = (10 + c.getPopulation()) * 10 / n
		if c.isCapital():
			v = v / 8
		if v > bestV:
			bestV = v
			best = c
	return best

def seaHolyCheck():
	"Turn start: move a newly founded Hidden Current holy city to the coast. Costs nothing when nothing is waiting."
	if not _seaHolyPending:
		return
	try:
		while _seaHolyPending:
			eRel = _seaHolyPending.pop()
			c = seaHolyTarget(eRel)
			if c is not None:
				old = gc.getGame().getHolyCity(eRel).getName()
				gc.getGame().setHolyCity(eRel, c, False)
				iOwner = c.getOwner()
				if gc.getPlayer(iOwner).isHuman():
					msg(iOwner, "The %s will not stay inland. Its faithful carry the holy relics from %s down to the sea, and %s is now its holy city." % (gc.getReligionInfo(eRel).getDescription(), old, c.getName()), c.getX(), c.getY())
	except:
		logError("seaHolyCheck")

# The Hall of Heroes (the Eternal Wheel shrine): fighting units trained in its city get the Mark of the Wheel. The first time a marked
# unit is killed in battle it comes back in that city, whole, with its experience and promotions but without the mark.
# Runs only when a unit is trained or loses a fight.
WHEEL_SHRINE = "BUILDING_HINDU_SHRINE"
WHEEL_MARK = "PROMOTION_WHEEL_MARK"
WHEEL_NO_MARK = ("UNIT_EMBER_PRELATE", "UNIT_DREAD_MARSHAL")
WHEEL_FAITH = "RELIGION_HINDUISM"   # the mark is only given while the Eternal Wheel is the owner's State religion

def wheelMarkBuilt(pCity, pUnit):
	iS = iid(WHEEL_SHRINE)
	iM = iid(WHEEL_MARK)
	if iS == -1 or iM == -1:
		return
	if pCity.getNumRealBuilding(iS) <= 0:
		return
	if pUnit.getUnitCombatType() == -1 or not pUnit.canFight():
		return      # 10.16: missionaries and Ash Readers now have a type but never fight
	if unitTypeName(pUnit) in WHEEL_NO_MARK:
		return
	if gc.getPlayer(pCity.getOwner()).getStateReligion() != iid(WHEEL_FAITH):
		return
	pUnit.setHasPromotion(iM, True)

def wheelReturn(pLoser):
	iM = iid(WHEEL_MARK)
	if iM == -1 or not pLoser.isHasPromotion(iM):
		return
	iOwner = pLoser.getOwner()
	iS = iid(WHEEL_SHRINE)
	pPlayer = gc.getPlayer(iOwner)
	if pPlayer.countNumBuildings(iS) <= 0:
		return
	home = None
	for c in cityList(iOwner):
		if c.getNumRealBuilding(iS) > 0:
			home = c
			break
	if home is None:
		return
	u = pPlayer.initUnit(pLoser.getUnitType(), home.getX(), home.getY(), UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
	for i in range(gc.getNumPromotionInfos()):
		if i != iM and pLoser.isHasPromotion(i) and not u.isHasPromotion(i):
			u.setHasPromotion(i, True)
	u.setLevel(pLoser.getLevel())
	u.setExperience(pLoser.getExperience(), -1)
	if pPlayer.isHuman():
		msg(iOwner, "The Wheel turns. Your %s, fallen in battle, returns to %s." % (gc.getUnitInfo(pLoser.getUnitType()).getDescription(), home.getName()), home.getX(), home.getY())

def showWelcome(iPlayer):
	for page in welcomePages(iPlayer):
		msg(iPlayer, page)

# Players waiting for their opening windows. They are shown from the first redraw of the main screen
# (windows sent from the very first turn-start event can be dropped by the game).
_introPending = {}

def showDawnOfMan(iPlayer):
	"Open the game's own 'Dawn of Man' screen (the game skips it for scenario and fixed maps)."
	info = CyPopupInfo()
	info.setButtonPopupType(ButtonPopupTypes.BUTTONPOPUP_PYTHON_SCREEN)
	info.setText(u"showDawnOfMan")
	info.addPopup(iPlayer)

def centerOnStart(iPlayer):
	"Put the camera on the player's starting units, so they are visible behind the opening windows."
	try:
		pPlayer = gc.getPlayer(iPlayer)
		pl = None
		(u, it) = pPlayer.firstUnit(False)
		if u:
			pl = u.plot()
		if pl is None or pl.isNone():
			pl = pPlayer.getStartingPlot()
		if pl is not None and not pl.isNone():
			CyCamera().JustLookAtPlot(pl)
	except:
		logError("centerOnStart")

def introTick():
	"Called from the main screen redraw. Shows Dawn of Man (fixed maps only), then the welcome pages, once."
	if not _introPending:
		return
	try:
		iPlayer = gc.getGame().getActivePlayer()
	except:
		return
	if iPlayer not in _introPending:
		return
	if introMovieOpen():
		return
	if _movie['wanted']:
		_movie['wanted'] = 0
		if playIntroMovie():
			return
	del _introPending[iPlayer]
	try:
		st = getState()
		welcomed = st.get('welcomed', [])
		if iPlayer in welcomed:
			return
		welcomed.append(iPlayer)
		st['welcomed'] = welcomed
		putState(st)
		pMap = CyMap()
		centerOnStart(iPlayer)
		if isUnbowed():
			# the scenario has its own opening: no Dawn of Man, no welcome pages
			popup(iPlayer, UNBOWED_REFUSAL)
			return
		if crossing().isCrossing():
			popup(iPlayer, crossing().LORE)      # 11.7: Ashen Crossing's own opening
			return
		if isAethyn(pMap) or isFiveWells(pMap):
			try:
				showDawnOfMan(iPlayer)
			except:
				logError("showDawnOfMan")
		# straight to the screen (not through msg(), which holds windows back until the player's next turn)
		for page in welcomePages(iPlayer):
			popup(iPlayer, page)
	except:
		logError("introTick")


HUD_NAME = "FfhLiteHud"

def updateHud():
	"Draw or refresh the permanent mana readout on the main game screen."
	try:
		iPlayer = gc.getGame().getActivePlayer()
		if iPlayer < 0 or not gc.getPlayer(iPlayer).isAlive():
			return
		if CyInterface().isCityScreenUp():
			CyGInterfaceScreen("MainInterface", CvScreenEnums.MAIN_INTERFACE).hide(HUD_NAME)
			return
		st = getState()
		mana = st['mana'].get(iPlayer, 0)
		income = st.get('income', {}).get(iPlayer, 0)
		seal = st.get('seal', 0)
		note = u""
		if seal > 0:
			left = seal + st.get('gap', 0)
			if left == 1:
				note = u"  (Veil sealed: 1 turn)"
			else:
				note = u"  (Veil sealed: %d turns)" % left
		cross = u""
		try:
			cross = crossing().hudText()
		except:
			pass
		if hasArcane(iPlayer):
			text = u"<font=3>Mana %d (+%d)  |  Armageddon counter: %d%s%s</font>" % (
				mana, income, st['arm'], note, cross)
		else:
			text = u"<font=3>Armageddon counter: %d%s%s</font>" % (st['arm'], note, cross)
		screen = CyGInterfaceScreen("MainInterface", CvScreenEnums.MAIN_INTERFACE)
		x = HUD_LEFT_MARGIN
		screen.setText(HUD_NAME, "Background", text, CvUtil.FONT_LEFT_JUSTIFY,
			x, HUD_Y, -0.3, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.show(HUD_NAME)
	except:
		logError("updateHud")

def msgAllHumans(text):
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isAlive() and p.isHuman():
			msg(i, text)

# The Five Wells world: (x, y, source type) for every mana source. The types are fixed:
# 0 Celestial Nexus (the heartland), 1 Life Fountain (south), 2 Mind Mirror (north),
# 3 Spirit Gate (west), 4 Primal Convergence (east).
FIVE_WELLS_SIZE = (84, 52)
FIVE_WELLS_NODES = [
	(43, 39, 2), (56, 41, 2), (30, 45, 2), (33, 35, 2), (22, 45, 2), (46, 14, 1), (29, 13, 1),
	(60, 12, 1), (72, 9, 1), (38, 8, 1), (61, 29, 4), (73, 23, 4), (73, 38, 4), (61, 21, 4),
	(64, 37, 4), (15, 20, 3), (15, 33, 3), (24, 27, 3), (24, 35, 3), (22, 18, 3), (47, 26, 0),
	(34, 24, 0), (40, 31, 0)]
# (x, y, plot type) for 40 tiles that identify the Five Wells map, FiveWells_2 (0 peak, 1 hills, 2 flat, 3 water)
FIVE_WELLS_PRINT = [
	(29, 1, 3), (8, 36, 3), (3, 22, 3), (39, 36, 1), (61, 27, 2), (43, 47, 3), (80, 31, 3),
	(83, 13, 3), (23, 7, 3), (65, 37, 2), (47, 40, 2), (52, 51, 3), (72, 43, 3), (69, 3, 3),
	(60, 23, 2), (19, 42, 0), (39, 34, 0), (70, 40, 2), (53, 43, 2), (70, 31, 2), (20, 24, 2),
	(24, 26, 2), (63, 34, 2), (56, 36, 0), (52, 14, 1), (66, 14, 0), (29, 13, 1), (54, 26, 1),
	(56, 34, 0), (20, 13, 0), (61, 37, 0), (40, 43, 1), (55, 21, 0), (42, 20, 1), (26, 43, 1),
	(41, 18, 1), (27, 40, 1), (29, 27, 0), (49, 20, 0), (29, 37, 1)]

# The Aethyn world: (x, y, source type) for every mana source. 0 Celestial, 1 Life, 2 Mind, 3 Spirit, 4 Primal.
# Celestial lies in the northern tundra, Life and Primal in the jungle, Mind in the grassland and around the
# hill lake, Spirit in the desert; two island sources have fixed types.
AETHYN_SIZE = (104, 64)
AETHYN_NODES = [
	(14, 10, 3), (28, 15, 3), (42, 9, 3), (52, 15, 3), (60, 8, 3), (74, 12, 3), (37, 33, 1),
	(47, 34, 1), (58, 36, 1), (70, 26, 1), (83, 28, 1), (94, 27, 1), (45, 29, 4), (53, 29, 4),
	(62, 32, 4), (78, 27, 4), (89, 26, 4), (36, 41, 2), (48, 42, 2), (58, 47, 2), (70, 48, 2),
	(86, 49, 2), (44, 50, 2), (14, 45, 2), (23, 40, 2), (10, 31, 2), (9, 59, 0), (26, 58, 0),
	(42, 58, 0), (58, 57, 0), (74, 59, 0), (89, 58, 0), (98, 9, 0), (99, 17, 4)]
# The eight starting spots, in the order the map file lists them
AETHYN_STARTS = [(35, 16), (67, 8), (32, 29), (56, 33), (14, 32), (36, 47), (60, 50), (83, 47)]
# With fewer civs than spots, these are the spots used (indices into AETHYN_STARTS), chosen so the civs sit as far apart as possible
AETHYN_SETS = {2: (4, 7), 3: (1, 4, 6), 4: (0, 1, 5, 7), 5: (0, 1, 4, 5, 7), 6: (0, 1, 3, 4, 5, 7),
	7: (0, 1, 3, 4, 5, 6, 7), 8: (0, 1, 2, 3, 4, 5, 6, 7)}
# (x, y, plot type) for 40 tiles that identify the Aethyn map, Aethyn_1 (0 peak, 1 hills, 2 flat, 3 water)
AETHYN_PRINT = [
	(75, 60, 1), (94, 1, 3), (80, 56, 2), (64, 28, 2), (49, 41, 2), (20, 45, 1), (103, 14, 3),
	(42, 23, 0), (80, 28, 2), (0, 60, 0), (77, 46, 2), (102, 27, 3), (47, 42, 2), (98, 49, 3),
	(35, 43, 2), (45, 21, 2), (85, 40, 3), (57, 36, 1), (57, 35, 2), (31, 1, 2), (10, 11, 2),
	(12, 11, 2), (68, 43, 2), (48, 20, 2), (6, 20, 0), (18, 47, 1), (95, 5, 3), (54, 20, 1),
	(79, 8, 3), (2, 61, 3), (26, 34, 1), (79, 60, 0), (9, 44, 1), (48, 1, 3), (20, 38, 3),
	(80, 21, 0), (69, 38, 3), (78, 11, 1), (21, 51, 1), (98, 63, 3)]

MAP_SOURCE_TAG = "AOA_SOURCE:"

def mapNodes():
	"""Mana sources chosen by the map itself: the Sundered Realm script marks its source tiles,
	and the Five Wells world is recognised by its shape. Returns (nodes, types) or (None, None)."""
	try:
		pMap = CyMap()
		w = pMap.getGridWidth()
		h = pMap.getGridHeight()
		# 1. tiles marked by a map script
		nodes = []
		types = []
		for i in range(pMap.numPlots()):
			p = pMap.plotByIndex(i)
			sd = p.getScriptData()
			if sd and sd[:len(MAP_SOURCE_TAG)] == MAP_SOURCE_TAG:
				try:
					t = int(sd[len(MAP_SOURCE_TAG):]) % len(SOURCE_TYPES)
				except:
					continue
				nodes.append((p.getX(), p.getY()))
				types.append(t)
		if nodes:
			return (nodes, types)
		# 2. the Five Wells world
		if FIVE_WELLS_NODES and isFiveWells(pMap):
			nodes = []
			types = []
			for (x, y, t) in FIVE_WELLS_NODES:
				nodes.append((x, y))
				types.append(t)
			return (nodes, types)
		# 3. the Aethyn world
		if isAethyn(pMap):
			nodes = []
			types = []
			for (x, y, t) in AETHYN_NODES:
				nodes.append((x, y))
				types.append(t)
			return (nodes, types)
	except:
		logError("mapNodes")
	return (None, None)

def fiveWellsStartSwap():
	"""Five Wells: the map file lists its starting spots in a fixed order and the game always gives you the
	first (the western desert). At the start of a new game, trade places with a random civ instead
	(you may also keep your own spot)."""
	try:
		st = getState()
		if st.get('startswap'):
			return
		st['startswap'] = 1
		putState(st)
		pMap = CyMap()
		if isAethyn(pMap):
			aethynStarts()
			return
		if not isFiveWells(pMap):
			return
		human = -1
		players = []
		for i in range(gc.getMAX_CIV_PLAYERS()):
			p = gc.getPlayer(i)
			if not p.isAlive():
				continue
			sp = p.getStartingPlot()
			if sp is None or sp.isNone():
				continue
			players.append(i)
			if p.isHuman() and human == -1:
				human = i
		if human == -1 or len(players) < 2:
			return
		other = players[gc.getGame().getSorenRandNum(len(players), "ffhl five wells start")]
		if other != human:
			swapStarts(human, other)
	except:
		logError("fiveWellsStartSwap")

def swapStarts(a, b):
	"Two players trade starting spots, starting units and all; the land seen around the old spots is hidden again."
	pA = gc.getPlayer(a)
	pB = gc.getPlayer(b)
	sA = pA.getStartingPlot()
	sB = pB.getStartingPlot()
	(ax, ay, bx, by) = (sA.getX(), sA.getY(), sB.getX(), sB.getY())
	def take(pPlayer):
		units = []
		got = []
		(u, it) = pPlayer.firstUnit(False)
		while u:
			units.append((u.getUnitType(), u.getUnitAIType()))
			got.append(u)
			(u, it) = pPlayer.nextUnit(it, False)
		for u in got:
			u.kill(False, -1)
		return units
	uA = take(pA)
	uB = take(pB)
	pMap = CyMap()
	pA.setStartingPlot(pMap.plot(bx, by), True)
	pB.setStartingPlot(pMap.plot(ax, ay), True)
	for (t, ai) in uA:
		pA.initUnit(t, bx, by, UnitAITypes(ai), DirectionTypes.DIRECTION_SOUTH)
	for (t, ai) in uB:
		pB.initUnit(t, ax, ay, UnitAITypes(ai), DirectionTypes.DIRECTION_SOUTH)
	for (pPlayer, ox, oy) in ((pA, ax, ay), (pB, bx, by)):
		iTeam = pPlayer.getTeam()
		for dx in range(-4, 5):
			for dy in range(-4, 5):
				p = pMap.plot(ox + dx, oy + dy)
				if (not p.isNone()) and p.isRevealed(iTeam, False) and not p.isVisible(iTeam, False):
					p.setRevealed(iTeam, False, False, -1)
	if pA.isHuman():
		try:
			CyCamera().JustLookAtPlot(pMap.plot(bx, by))
		except:
			pass

def isAethyn(pMap):
	if pMap.getGridWidth() != AETHYN_SIZE[0] or pMap.getGridHeight() != AETHYN_SIZE[1]:
		return False
	for (x, y, pt) in AETHYN_PRINT:
		if int(pMap.plot(x, y).getPlotType()) != pt:
			return False
	return True

def aethynNote(text):
	try:
		st = getState()
		st['aethynNote'] = text
		putState(st)
	except:
		pass

def aethynStarts():
	"""Aethyn: the map file lists eight starting spots and the game hands them out in order. With fewer
	than eight civs, use the set of spots that keeps everyone as far apart as possible (AETHYN_SETS), then
	deal the civs out to those spots at random, you included."""
	try:
		spots = {}
		for i in range(len(AETHYN_STARTS)):
			spots[AETHYN_STARTS[i]] = i
		players = []
		for i in range(gc.getMAX_CIV_PLAYERS()):
			p = gc.getPlayer(i)
			if not p.isAlive():
				continue
			sp = p.getStartingPlot()
			if sp is None or sp.isNone():
				continue
			if (sp.getX(), sp.getY()) in spots:
				players.append(i)
		n = len(players)
		if n < 2 or n not in AETHYN_SETS:
			aethynNote("Aethyn start shuffle: %d civs on the map's spots, nothing to shuffle." % n)
			return
		targets = []
		for k in AETHYN_SETS[n]:
			targets.append(AETHYN_STARTS[k])
		game = gc.getGame()
		i = len(targets) - 1
		while i > 0:
			j = game.getSorenRandNum(i + 1, "ffhl aethyn start")
			t = targets[i]
			targets[i] = targets[j]
			targets[j] = t
			i = i - 1
		moves = []
		for i in range(n):
			sp = gc.getPlayer(players[i]).getStartingPlot()
			if (sp.getX(), sp.getY()) != targets[i]:
				moves.append((players[i], targets[i][0], targets[i][1]))
		if moves:
			moveStarts(moves)
		aethynNote("Aethyn start shuffle: %d civs, %d moved to new spots." % (n, len(moves)))
	except:
		logError("aethynStarts")

def moveStarts(moves):
	"""moves is a list of (player, x, y). Each civ listed leaves its starting spot, starting units and all, and
	arrives at the new one; the land seen around the old spots is hidden again."""
	pMap = CyMap()
	old = {}
	units = {}
	for (pl, x, y) in moves:
		pPlayer = gc.getPlayer(pl)
		sp = pPlayer.getStartingPlot()
		old[pl] = (sp.getX(), sp.getY())
		got = []
		lst = []
		(u, it) = pPlayer.firstUnit(False)
		while u:
			lst.append((u.getUnitType(), u.getUnitAIType()))
			got.append(u)
			(u, it) = pPlayer.nextUnit(it, False)
		for u in got:
			u.kill(False, -1)
		units[pl] = lst
	for (pl, x, y) in moves:
		pPlayer = gc.getPlayer(pl)
		pPlayer.setStartingPlot(pMap.plot(x, y), True)
		for (t, ai) in units[pl]:
			pPlayer.initUnit(t, x, y, UnitAITypes(ai), DirectionTypes.DIRECTION_SOUTH)
	for (pl, x, y) in moves:
		pPlayer = gc.getPlayer(pl)
		(ox, oy) = old[pl]
		iTeam = pPlayer.getTeam()
		for dx in range(-4, 5):
			for dy in range(-4, 5):
				p = pMap.plot(ox + dx, oy + dy)
				if (not p.isNone()) and p.isRevealed(iTeam, False) and not p.isVisible(iTeam, False):
					p.setRevealed(iTeam, False, False, -1)
		if pPlayer.isHuman():
			try:
				CyCamera().JustLookAtPlot(pMap.plot(x, y))
			except:
				pass

def smugSpotOk(w, h, x, y):
	"Smugglers' Maw: a start is acceptable when it is not at the map's edge and not in one of the four corners."
	row = h - 1 - y
	if not (0.06 * w <= x <= w - 1 - 0.06 * w and 0.08 * h <= row <= 0.9 * h):
		return False
	if min(x, w - 1 - x) < 0.10 * w and min(row, h - 1 - row) < 0.14 * h:
		return False
	return True

def smugQuality(pMap, ids, x, y):
	"Rough worth of the 21 tiles round a would-be capital (same idea as the map script's score)."
	total = 0.0
	for dx in range(-2, 3):
		for dy in range(-2, 3):
			if abs(dx) == 2 and abs(dy) == 2:
				continue
			p = pMap.plot(x + dx, y + dy)
			if p.isNone():
				continue
			if p.isWater():
				total = total + 0.8
				continue
			if p.isPeak():
				continue
			t = p.getTerrainType()
			if t == ids[0]:
				v = 2.0
			elif t == ids[1]:
				v = 1.8
			elif t == ids[2]:
				v = 0.8
			elif t == ids[3]:
				v = 0.3
			else:
				v = 0.5
			if p.isHills():
				v = v + 0.5
			if p.isRiver():
				v = v + 0.5
			if p.getBonusType(-1) != -1:
				v = v + 2.0
			sd = p.getScriptData()
			if sd and sd[:11] == "AOA_SOURCE:":
				v = v + 3.0
			total = total + v
	return total

_smugNote = [""]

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

def smugBonusCount(pMap, x, y):
	"How many resources lie in the 21 tiles round a would-be capital, and how many of them are food."
	n = 0
	f = 0
	for dx in range(-2, 3):
		for dy in range(-2, 3):
			if abs(dx) == 2 and abs(dy) == 2:
				continue
			p = pMap.plot(x + dx, y + dy)
			if p.isNone():
				continue
			b = p.getBonusType(-1)
			if b != -1:
				n = n + 1
				try:
					if gc.getBonusInfo(b).getYieldChange(0) >= 1:
						f = f + 1
				except:
					pass
	return (n, f)

def smugAddFood(pMap, x, y, kind=0):
	"""Put one resource on a free land tile near a start: kind 0 = a food resource, kind 1 = a luxury (happiness) resource.
	Returns True if one was placed."""
	game = gc.getGame()
	foods = []
	try:
		for b in range(gc.getNumBonusInfos()):
			bi = gc.getBonusInfo(b)
			if bi.getTechReveal() != -1:
				continue
			if kind == 0:
				if bi.getYieldChange(0) >= 1:
					foods.append(b)
			else:
				nm = bi.getType()
				if bi.getHappiness() >= 1 and bi.getYieldChange(0) == 0 and nm.find("MANA") < 0 and nm not in ("BONUS_ALE", "BONUS_FINE_CLOTHES", "BONUS_JEWELS", "BONUS_FRUIT_OF_YGGDRASIL"):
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
			p = pMap.plot(x + dx, y + dy)
			if p.isNone() or p.isWater() or p.isPeak() or p.isCity():
				continue
			if p.getBonusType(-1) != -1 or p.getImprovementType() != -1:
				continue
			sd = p.getScriptData()
			if sd and sd[:11] == "AOA_SOURCE:":
				continue
			spots.append(p)
	for tries in range(12):
		if not spots:
			return False
		p = spots[game.getSorenRandNum(len(spots), "AoA smug food")]
		b = foods[game.getSorenRandNum(len(foods), "AoA smug food type")]
		try:
			if p.canHaveBonus(b, False):
				p.setBonusType(b)
				return True
		except:
			pass
	return False

def smugComfort(pMap, ids, x, y):
	"""Compensation for a harsh start: in the tundra a few grassland and plains tiles close by, in the desert flood plains on the
	river tiles close by (or plains where there is no river), plus a couple of extra resources."""
	game = gc.getGame()
	tundra = []
	desert = []
	for dx in range(-2, 3):
		for dy in range(-2, 3):
			if (dx == 0 and dy == 0) or (abs(dx) == 2 and abs(dy) == 2):
				continue
			p = pMap.plot(x + dx, y + dy)
			if p.isNone() or p.isWater() or p.isPeak() or p.isCity():
				continue
			t = p.getTerrainType()
			if t == ids[2] or t == ids[3]:
				if t == ids[2] and (p.isHills() or p.getFeatureType() != -1):
					continue
				if p.getBonusType(-1) != -1:
					continue
				if t == ids[2]:
					tundra.append(p)
				else:
					desert.append(p)
	here = pMap.plot(x, y).getTerrainType()
	added = 0
	if len(tundra) >= 6 or here == ids[2]:
		for k in range(min(5, len(tundra))):
			p = tundra[k]
			try:
				if k % 2 == 0:
					p.setTerrainType(ids[0], True, True)
				else:
					p.setTerrainType(ids[1], True, True)
			except:
				pass
	if len(desert) >= 5 or here == ids[3]:
		flood = iid("FEATURE_FLOOD_PLAINS")
		n = 0
		rest = []
		for p in desert:
			try:
				if n < 4 and p.isRiver() and flood != -1 and p.canHaveFeature(flood):
					p.setFeatureType(flood, 0)
					n = n + 1
					continue
			except:
				pass
			rest.append(p)
		for k in range(min(max(0, 4 - n), len(rest))):
			try:
				if not rest[k].isRiver():
					rest[k].setTerrainType(ids[1], True, True)
			except:
				pass
		for k in range(2):
			smugAddFood(pMap, x, y)

def isSmugglersMap(pMap):
	"True on Smugglers' Maw. The map script's name is not trusted (the game may report a different spelling), so the pirate marks the script leaves on the map count too."
	try:
		name = pMap.getMapScriptName()
		if name and name.lower().find("smuggler") >= 0:
			return True
	except:
		pass
	for i in range(pMap.numPlots()):
		sd = pMap.plotByIndex(i).getScriptData()
		if sd and sd[:11] == "AOA_PIRATE:":
			return True
	return False

def smugBorderRivers(pMap, w, h):
	"""Smugglers' Maw, once per new game: no river may run within 3 tiles of the map's edge (the game itself sometimes laid
	one along the bottom of the world). Any such river edge is removed, with the flood plains it fed."""
	cut = 0
	try:
		noDir = CardinalDirectionTypes.NO_CARDINALDIRECTION
		flood = iid("FEATURE_FLOOD_PLAINS")
		M = 3
		hit = []
		for i in range(pMap.numPlots()):
			p = pMap.plotByIndex(i)
			x = p.getX()
			y = p.getY()
			if M < x < w - 1 - M and M < y < h - 1 - M:
				continue
			if p.isNOfRiver():
				p.setNOfRiver(False, noDir)
				cut = cut + 1
			if p.isWOfRiver():
				p.setWOfRiver(False, noDir)
				cut = cut + 1
			hit.append(p)
		if cut and flood != -1:
			for p in hit:
				if p.getFeatureType() == flood and not p.isRiver():
					p.setFeatureType(-1, -1)
		aoaLog("start check: %d river edges removed at the map's border" % cut)
	except:
		logError("smugBorderRivers")
	return cut

def smugglersStarts():
	"""Smugglers' Maw safety net, once per new game: any civ whose start is in a corner, at the map's edge, on a
	different landmass from the rest or too close to another civ is moved to a good spot on the continent, and if the civs are bunched up everyone is respaced, picked
	to be far from the others and about as rich as the starts that stay. Everything is written to the log (no on-screen message)."""
	st = getState()
	if st.get('smugstart'):
		return
	pMap = CyMap()
	if not isSmugglersMap(pMap):
		return
	st['smugstart'] = 1
	putState(st)
	w = pMap.getGridWidth()
	h = pMap.getGridHeight()
	smugBorderRivers(pMap, w, h)
	game = gc.getGame()
	players = []
	human = -1
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if not p.isAlive():
			continue
		sp = p.getStartingPlot()
		if sp is None or sp.isNone():
			continue
		players.append((i, sp.getX(), sp.getY()))
		if p.isHuman() and human == -1:
			human = i
	n = len(players)
	if n < 1:
		return
	ids = (iid("TERRAIN_GRASS"), iid("TERRAIN_PLAINS"), iid("TERRAIN_TUNDRA"), iid("TERRAIN_DESERT"))
	biggest = pMap.findBiggestArea(False)
	mainArea = -1
	if biggest is not None and not biggest.isNone():
		mainArea = biggest.getID()
	spacing = math.sqrt((w * h) / float(max(n, 1)))
	minDist = 0.4 * spacing
	nn = []
	for (i, x, y) in players:
		best = 9999.0
		for (j, kx, ky) in players:
			if j != i:
				d = math.hypot(x - kx, y - ky)
				if d < best:
					best = d
		nn.append(best)
	badSpot = 0
	for (i, x, y) in players:
		if not (smugSpotOk(w, h, x, y) and (mainArea == -1 or pMap.plot(x, y).getArea() == mainArea)):
			badSpot = badSpot + 1
	uneven = (n > 1 and min(nn) < 0.65 * spacing)
	aoaLog("start check: map %dx%d, %d civs, %d in a bad spot, closest pair %.0f tiles (want at least %.0f): %s" % (w, h, n, badSpot, min(nn + [9999.0]), 0.65 * spacing, str(players)))
	moves = []
	# Smugglers' Maw always gets this check: one civ per arc of the continent, each on good flat ground, on a river where there is one
	rows = []
	land = []
	cands = []
	for need in (2, 1):
		cands = []
		land = []
		for x in range(w):
			for y in range(h):
				p = pMap.plot(x, y)
				if p.isWater() or p.isNone():
					continue
				if mainArea != -1 and p.getArea() != mainArea:
					continue
				land.append((x, y))
				if not smugSpotOk(w, h, x, y):
					continue
				if p.isPeak() or p.isHills() or p.isCity() or p.getFeatureType() != -1:
					continue
				t = p.getTerrainType()
				if t == ids[3] and not p.isRiver():
					continue
				sd = p.getScriptData()
				if sd and sd[:11] == "AOA_SOURCE:":
					continue
				near = False
				for dx in range(-need, need + 1):
					for dy in range(-need, need + 1):
						if pMap.plot(x + dx, y + dy).isWater():
							near = True
				if near:
					continue
				cands.append((x, y))
		if len(cands) >= 3 * n:
			break
	# no start near a pirate city on the mainland
	pirates = []
	for (x, y) in land:
		sd = pMap.plot(x, y).getScriptData()
		if sd and sd[:11] == "AOA_PIRATE:":
			pirates.append((x, y))
	if pirates:
		keep = []
		clear = max(6.0, 10.0 * w / 104.0)
		for c in cands:
			ok = True
			for q in pirates:
				if math.hypot(c[0] - q[0], c[1] - q[1]) <= clear:
					ok = False
					break
			if ok:
				keep.append(c)
		if len(keep) >= 3 * n:
			cands = keep
	if len(cands) > 700:
		pick = {}
		for k in range(700):
			pick[cands[game.getSorenRandNum(len(cands), "AoA smug cand")]] = 1
		cands = list(pick.keys())
		cands.sort()
	# second-choice spots (hills, desert away from rivers, beside the coast): only used where the good spots leave a gap
	have = {}
	for c in cands:
		have[c] = 1
	extra = []
	for (x, y) in land:
		if (x, y) in have or not smugSpotOk(w, h, x, y):
			continue
		p = pMap.plot(x, y)
		if p.isPeak() or p.isCity() or p.getFeatureType() != -1:
			continue
		sd = p.getScriptData()
		if sd and sd[:11] == "AOA_SOURCE:":
			continue
		ok = True
		for q in pirates:
			if math.hypot(x - q[0], y - q[1]) <= max(6.0, 10.0 * w / 104.0):
				ok = False
				break
		if ok:
			extra.append((x, y))
	if len(extra) > 400:
		pick = {}
		for k in range(400):
			pick[extra[game.getSorenRandNum(len(extra), "AoA smug cand2")]] = 1
		extra = list(pick.keys())
		extra.sort()
	soft = {}
	for c in extra:
		soft[c] = 1
	cands = cands + extra
	if len(cands) >= n and len(land) > 0:
		qual = {}
		riv = {}
		for c in cands:
			qual[c] = smugQuality(pMap, ids, c[0], c[1])
			if pMap.plot(c[0], c[1]).isRiver():
				riv[c] = 1
		def rnd(k):
			if k <= 1:
				return 0
			return game.getSorenRandNum(k, "AoA smug sector")
		spots = sectorStarts(land, cands, qual, riv, n, rnd, soft)
		# each civ takes the nearest free spot, so nobody travels further than needed
		free = spots[:]
		for (i, x, y) in players:
			bi = 0
			bd = 9999.0
			for k in range(len(free)):
				d = math.hypot(free[k][0] - x, free[k][1] - y)
				if d < bd:
					bd = d
					bi = k
			c = free[bi]
			del free[bi]
			if c != (x, y):
				moves.append((i, c[0], c[1]))
		if moves:
			moveStarts(moves)
		for c in spots:
			smugComfort(pMap, ids, c[0], c[1])
		# every start gets about the same number of resources: at least 3 (the median if higher, never more than 4), 2 of them food, 4 added at most
		cn = []
		for c in spots:
			cn.append(smugBonusCount(pMap, c[0], c[1])[0])
		srt = cn[:]
		srt.sort()
		goal = min(4, max(3, srt[len(srt) // 2]))
		for k in range(len(spots)):
			added = 0
			while added < 4:
				(nb, nf) = smugBonusCount(pMap, spots[k][0], spots[k][1])
				if nb >= goal and nf >= 2:
					break
				kind = 0
				if nf >= 2:
					kind = 1
				if not smugAddFood(pMap, spots[k][0], spots[k][1], kind):
					if kind == 1 or not smugAddFood(pMap, spots[k][0], spots[k][1], 1):
						break
				added = added + 1
		# a start that is poor next to the rest gets a food resource or two
		sc = []
		for c in spots:
			sc.append(smugQuality(pMap, ids, c[0], c[1]))
		srt = sc[:]
		srt.sort()
		target = srt[len(srt) // 2]
		for k in range(len(spots)):
			added = 0
			while added < 5 and smugQuality(pMap, ids, spots[k][0], spots[k][1]) < 0.9 * target:
				if not smugAddFood(pMap, spots[k][0], spots[k][1]):
					break
				added = added + 1
	aoaLog("start check: moved %s" % str(moves))
	_smugNote[0] = "%d civs, %d moved" % (n, len(moves))

def isFiveWells(pMap):
	if pMap.getGridWidth() != FIVE_WELLS_SIZE[0] or pMap.getGridHeight() != FIVE_WELLS_SIZE[1]:
		return False
	for (x, y, pt) in FIVE_WELLS_PRINT:
		if int(pMap.plot(x, y).getPlotType()) != pt:
			return False
	return True

# ---------------- the Unbowed scenario (PublicMaps/Unbowed) ----------------
UNBOWED_CITIES = ((35, 63), (25, 70), (43, 59))   # capital first
UNBOWED_YEARS = 80          # the calendar starts this many years later than a normal game (about when the Classical age arrives)
UNBOWED_LAST_TURN = 200     # win before this turn ends, or lose
UNBOWED_FREE = (("CIVILIZATION_MALI", "Golden Caravans",
	"A caravan master in sun-faded silk reaches your border, astonished that anyone lives this far north. \"The Emberthrone taxes every road we walk,\" he says. \"A road that goes around them would be worth a great deal.\""),
	("CIVILIZATION_ARABIA", "Sandglass",
	"The scholars of Sandglass send a single rider with a glass full of red sand. \"We have counted the hours since the Elders left,\" the note reads. \"We would like to know how you count them in the north.\""),
	("CIVILIZATION_VIKING", "Hrimvald Clans",
	"A longship noses out of the ice floes, its rune-carved prow white with frost. The dwarves aboard laugh to find anyone else mad enough to live up here, and ask what you will trade for walrus ivory and good steel."),
	("CIVILIZATION_INCA", "Sky Terraces",
	"Beyond the glacier your scouts find terraced fields in a hidden valley and dwarves who have not seen an outsider in a generation. Their elders ask only one question: does the Emberthrone know this valley exists?"),
	("CIVILIZATION_KHMER", "Voidhold",
	"Pale elves with eyes like empty night step out of the forest below your ridges. \"The Veil kept us from home for an age,\" their speaker says. \"We have no love for walls. Do you?\""),
	("CIVILIZATION_GREECE", "Ithilar",
	"Robed sages from the west arrive with satchels full of scrolls and more questions than you can answer. \"The Elders left us their lore,\" their leader says. \"Tell us what the north remembers of them.\""))
UNBOWED_REFUSAL = ("THE REFUSAL\n\n"
	"The Emberthrone envoy rode north through the snow with a gilded collar on a velvet cushion. \"Kneel,\" he said, \"and the Sultan will keep the Hellspawn from your door.\" You sent him back without the collar and without his escort.\n\n"
	"The Emberthrone has declared war. Its vassal, the Thunderspear orcs, holds a tribute post far down your own river to the east, and a ragged band of their collectors is already camped near your cities. "
	"They came upriver as tribute collectors, weak-willed servants sent to squeeze grain and furs from you so their masters stay pleased with them. Now that you have refused, they have orders to take by force what you would not give.\n\n"
	"Beyond your basin lie peoples you have never met. The north is free on the day all of this is true at once: your three cities stand, you hold open borders with every free people still alive, and an Archmage of true power (100 experience) walks among you. "
	"You have 200 years. Lose even one of your three cities and the north falls.\n\n"
	"Keep the free peoples happy: give in to their requests and never break a deal. Radiant Knights, Harmonious Scroll Clerics, and the Edict of Harmony can help win them over.\n\n"
	"A people wiped from the world needs no treaty, but every free people lost is one fewer ally against the Emberthrone.\n\n"
	"A Ley Well on a Mind source already stands beside your capital; use it.")
UNBOWED_TURNS = ((50, "THE SECOND ENVOY\n\nThe Emberthrone sends another envoy. The collar is larger this time. Your answer is the same."),
	(100, "HALFWAY\n\nA hundred years of war, and the river still flows past your three cities. The Emberthrone's generals have started calling the north \"the Sultan's winter.\""),
	(150, "THE LONG WATCH\n\nFifty years remain. Your people no longer remember a time before the war, only the watch fires along the river."))
_unbowed = [None]

def crossing():
	"11.7: the Ashen Crossing scenario module."
	import AoaCrossing_1
	return AoaCrossing_1

def isUnbowed():
	if _unbowed[0] is None:
		try:
			_unbowed[0] = (CyMap().plot(0, 0).getScriptData() == "AOA_UNBOWED")
		except:
			_unbowed[0] = False
	return _unbowed[0]

def unbowedNewState():
	return {'met': [], 'ob': 0, 'am50': 0, 'am100': 0, 'turns': [], 'siege': {}, 'over': 0}

def unbowedFree():
	"The free civs still alive: [(player, name, contact text)]."
	out = []
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if not p.isAlive() or p.getCivilizationType() == -1:
			continue
		t = gc.getCivilizationInfo(p.getCivilizationType()).getType()
		for (civ, name, text) in UNBOWED_FREE:
			if civ == t:
				out.append((i, name, text))
	return out

def unbowedHeralds(iPlayer, u, free):
	"10.15: a Radiant Knight in or at the border of a free people's land gives +1 attitude with them while one stays (at most +1 each)."
	eKnight = iid("UNIT_BYZANTINE_CATAPHRACT")
	hosts = {}
	if eKnight >= 0:
		freeIds = [f[0] for f in free]
		pMap = CyMap()
		(pUnit, loop) = gc.getPlayer(iPlayer).firstUnit(False)
		while pUnit:
			if not pUnit.isDead() and pUnit.getUnitType() == eKnight:
				# inside their land, or right at its border (next to one of their tiles)
				x = pUnit.getX()
				y = pUnit.getY()
				for dx in (-1, 0, 1):
					for dy in (-1, 0, 1):
						q = pMap.plot(x + dx, y + dy)
						if not q.isNone():
							o = q.getOwner()
							if o in freeIds:
								hosts[o] = 1
			(pUnit, loop) = gc.getPlayer(iPlayer).nextUnit(loop, False)
	had = u.get('herald', [])
	now = []
	for i in had + list(hosts.keys()):
		if i in now:
			continue
		want = (i in hosts) and gc.getPlayer(i).isAlive()
		was = i in had
		if want != was:
			try:
				if want:
					gc.getPlayer(i).AI_changeAttitudeExtra(iPlayer, 1)
				else:
					gc.getPlayer(i).AI_changeAttitudeExtra(iPlayer, -1)
			except:
				want = was
		if want:
			now.append(i)
	u['herald'] = now

def radiantLore(iPlayer, eTech):
	"10.15: a lore window the first time the Galdanari can build the Radiant Knight."
	p = gc.getPlayer(iPlayer)
	eUnit = iid("UNIT_BYZANTINE_CATAPHRACT")
	eClass = iid("UNITCLASS_KNIGHT")
	if eUnit < 0 or eClass < 0 or not p.isHuman():
		return
	if gc.getCivilizationInfo(p.getCivilizationType()).getCivilizationUnits(eClass) != eUnit:
		return
	if gc.getUnitInfo(eUnit).getPrereqAndTech() != eTech:
		return
	text = ("THE RADIANT KNIGHTS\n\n"
		"In the cold halls of Galdanar the oldest oath is spoken again. Knights kneel in gilded plate and swear to carry the light "
		"into every land the Dominion's law has not yet reached: by peace if they can, and by the lance if they must.")
	if isUnbowed():
		text = text + "\n\nWhile a Radiant Knight stands in or at the border of a free people's land, that people thinks a little better of you (+1 attitude)."
	popup(iPlayer, text)

UNBOWED_LEGEND_TURN = 95
UNBOWED_LEGEND = ("THE UNREACHED\n\n"
	"Old travelers tell of peoples somewhere beyond the known world whom no envoy of yours has ever reached. "
	"If the stories are true, they could be valuable allies in the war against the empire.\n\n"
	"The old songs may hold the way. Build the Saga Hall to learn where they live.")
# what the Saga Hall's songs say of each free people (the direction is worked out from your capital)
UNBOWED_SAGA_LINES = {
	"CIVILIZATION_MALI": "the Golden Caravans, merchant princes whose gold roads cross the dry lands",
	"CIVILIZATION_ARABIA": "Sandglass, scholars of the dunes who have counted every hour since the Elders left",
	"CIVILIZATION_VIKING": "the Hrimvald Clans, dwarves on a frozen isle who have never knelt to anyone",
	"CIVILIZATION_INCA": "the Sky Terraces, dwarves farming a hidden valley beyond the glaciers",
	"CIVILIZATION_KHMER": "the Voidhold, elves returned from beyond the Veil who would tear it down",
	"CIVILIZATION_GREECE": "the Heirs of Ithilar, sages of the west who guard the Elders' lost lore"}

def unbowedUnmet(iPlayer):
	"The free peoples the player has not met: [(player, civ type)]."
	pTeam = gc.getTeam(gc.getPlayer(iPlayer).getTeam())
	out = []
	for (i, name, text) in unbowedFree():
		if not pTeam.isHasMet(gc.getPlayer(i).getTeam()):
			out.append((i, gc.getCivilizationInfo(gc.getPlayer(i).getCivilizationType()).getType()))
	return out

def unbowedDirection(fromX, fromY, toX, toY):
	"Words for where a place lies: 'far to the northeast'. North is up (higher y)."
	dx = toX - fromX
	dy = toY - fromY
	ns = ""
	ew = ""
	if dy * 5 > abs(dx) * 2:
		ns = "north"
	elif -dy * 5 > abs(dx) * 2:
		ns = "south"
	if dx * 5 > abs(dy) * 2:
		ew = "east"
	elif -dx * 5 > abs(dy) * 2:
		ew = "west"
	d = max(abs(dx), abs(dy))
	if d > 30:
		return "far to the " + ns + ew
	return "to the " + ns + ew

UNBOWED_SAGA_LATE = 105     # a Saga Hall built before the legend (turn 95) shows the way on this turn instead

def unbowedSagaBuilt(pCity):
	"10.15: a Saga Hall built after the legend popup tells where the free peoples not yet met live."
	if not isUnbowed():
		return
	iPlayer = pCity.getOwner()
	if not gc.getPlayer(iPlayer).isHuman():
		return
	st = getState()
	u = st.get('unb')
	if u is None or not u.get('legendShown') or u.get('sagaDone'):
		return
	if unbowedReveal(iPlayer):
		u['sagaDone'] = 1
		putState(st)

def unbowedReveal(iPlayer):
	"The Saga popup: each free people not yet met, with a few words and the direction from your capital. False if none."
	pPlayer = gc.getPlayer(iPlayer)
	unmet = unbowedUnmet(iPlayer)
	if not unmet:
		return False
	pCap = pPlayer.getCapitalCity()
	if pCap is None or pCap.isNone():
		(pCap, it) = pPlayer.firstCity(False)
	lines = []
	for (i, civ) in unmet:
		desc = UNBOWED_SAGA_LINES.get(civ)
		if desc is None:
			desc = gc.getPlayer(i).getCivilizationDescription(0)
		where = ""
		# the middle of their cities, so a people spread over an isle is placed where the isle is
		sx = 0
		sy = 0
		n = 0
		(c, it) = gc.getPlayer(i).firstCity(False)
		while c:
			sx = sx + c.getX()
			sy = sy + c.getY()
			n = n + 1
			(c, it) = gc.getPlayer(i).nextCity(it, False)
		if pCap and not pCap.isNone() and n:
			where = " They live " + unbowedDirection(pCap.getX(), pCap.getY(), sx / n, sy / n) + "."
		lines.append(desc[0].upper() + desc[1:] + "." + where)
	if len(lines) == 1:
		ask = "Send an ambassador in that direction."
	else:
		ask = "Send ambassadors in those directions."
	popup(iPlayer, "THE SAGA OF THE UNREACHED\n\nYour skalds have pieced the old songs together.\n\n" + "\n\n".join(lines)
		+ "\n\n" + ask + " If they can be found, they could be valuable allies against the empire.")
	return True

def unbowedArchmage(pPlayer):
	"The living Archmage with the most experience: (unit, experience), or (None, 0)."
	eArch = [iid(n) for n in MAGE_HIGH]
	best = None
	bx = 0
	(un, it) = pPlayer.firstUnit(False)
	while un:
		if un.getUnitType() in eArch and un.getExperience() >= bx:
			best = un
			bx = un.getExperience()
		(un, it) = pPlayer.nextUnit(it, False)
	return (best, bx)

def unbowedStatus(iPlayer, free, xp):
	"What is true right now: (open borders, free civs alive, archmage ready)."
	pTeam = gc.getTeam(gc.getPlayer(iPlayer).getTeam())
	ob = 0
	for (i, name, text) in free:
		if pTeam.isOpenBorders(gc.getPlayer(i).getTeam()):
			ob = ob + 1
	return (ob, len(free), xp >= 100)

def unbowedLine(status, turn, archName=None):
	(ob, nfree, am) = status
	if am and archName:
		a = "your Archmage %s has reached 100 experience" % archName
	elif am:
		a = "your Archmage has reached 100 experience"
	else:
		a = "none of your Archmages has reached 100 experience yet"
	left = UNBOWED_LAST_TURN - turn
	return "\n\nYou hold open borders with %d of the %d free peoples, and %s. %d years remain." % (ob, nfree, a, left)

def unbowedRows(iPlayer):
	"Rows for the Unbowed section of the Victory screen: [(goal, now)]. Empty outside the scenario. Worked out only when the screen opens."
	if not isUnbowed():
		return []
	try:
		pMap = CyMap()
		held = 0
		for (x, y) in UNBOWED_CITIES:
			pl = pMap.plot(x, y)
			if pl.isCity() and pl.getOwner() == iPlayer:
				held = held + 1
		free = unbowedFree()
		(arch, xp) = unbowedArchmage(gc.getPlayer(iPlayer))
		(ob, nfree, am) = unbowedStatus(iPlayer, free, xp)
		if arch is not None:
			a = u"%s: %d" % (arch.getName(), xp)
		else:
			a = u"none yet"
		left = UNBOWED_LAST_TURN - gc.getGame().getElapsedGameTurns()
		return [(u"Hold your first three cities", u"%d of 3" % held),
		        (u"Open borders with every free people still alive", u"%d of %d" % (ob, nfree)),
		        (u"An Archmage with 100 experience", a),
		        (u"Years remaining", u"%d" % max(0, left))]
	except:
		logError("unbowedRows")
	return []

def unbowedLose(iPlayer, text):
	st = getState()
	u = st.setdefault('unb', unbowedNewState())
	if u.get('over'):
		return
	u['over'] = 1
	putState(st)
	popup(iPlayer, text)
	iEnemy = -1
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isAlive() and p.getCivilizationType() != -1 and gc.getCivilizationInfo(p.getCivilizationType()).getType() == "CIVILIZATION_OTTOMAN":
			iEnemy = p.getTeam()
	if iEnemy == -1:
		for i in range(gc.getMAX_CIV_PLAYERS()):
			p = gc.getPlayer(i)
			if p.isAlive() and i != iPlayer and p.getTeam() != gc.getPlayer(iPlayer).getTeam():
				iEnemy = p.getTeam()
				break
	if iEnemy != -1:
		gc.getGame().setWinner(iEnemy, iid("VICTORY_CONQUEST"))

def unbowedCityLost(iOld, pCity):
	if not isUnbowed() or not gc.getPlayer(iOld).isHuman():
		return
	if (pCity.getX(), pCity.getY()) in UNBOWED_CITIES:
		unbowedLose(iOld, "THE COLLAR\n\n%s has fallen. The envoy returns, and this time there is no one left to refuse him." % pCity.getName())

def unbowedCalm():
	"10.15: in Unbowed the war with the Emberthrone and its vassal costs you no war weariness. Run after fights and each turn."
	if not isUnbowed():
		return
	try:
		pTeam = gc.getTeam(0)
		for t in (1, 2):
			if pTeam.getWarWeariness(t):
				pTeam.setWarWeariness(t, 0)
	except:
		pass

def unbowedTurn(iPlayer):
	"Start of the human player's turn in Unbowed: popups, then win or lose. A handful of checks and one pass over your units."
	if not isUnbowed():
		return
	st = getState()
	u = st.get('unb')
	if u is None:
		u = unbowedNewState()
		st['unb'] = u
	if u['over']:
		return
	unbowedCalm()
	pPlayer = gc.getPlayer(iPlayer)
	pTeam = gc.getTeam(pPlayer.getTeam())
	turn = gc.getGame().getElapsedGameTurns()     # turns played in this scenario (a Classical start moves the game turn ahead)
	pMap = CyMap()
	texts = []
	# the three starting cities
	for k in range(len(UNBOWED_CITIES)):
		(x, y) = UNBOWED_CITIES[k]
		pl = pMap.plot(x, y)
		if not pl.isCity() or pl.getOwner() != iPlayer:
			putState(st)
			unbowedLose(iPlayer, "THE COLLAR\n\nOne of your three cities is gone. The envoy returns, and this time there is no one left to refuse him.")
			return
		pCity = pl.getPlotCity()
		if turn - u['siege'].get(k, -99) >= 5:
			for dx in (-1, 0, 1):
				for dy in (-1, 0, 1):
					if (dx or dy):
						q = pMap.plot(x + dx, y + dy)
						if not q.isNone() and q.isVisibleEnemyUnit(iPlayer):
							u['siege'][k] = turn
			if u['siege'].get(k) == turn:
				texts.append("%s is under siege. If it falls, the north falls with it." % pCity.getName())
	# first contacts with the free civs
	free = unbowedFree()
	for (i, name, text) in free:
		if i not in u['met'] and pTeam.isHasMet(gc.getPlayer(i).getTeam()):
			u['met'].append(i)
			texts.append(name.upper() + "\n\n" + text)
	unbowedHeralds(iPlayer, u, free)
	# 10.15: the legend of the unreached peoples
	if turn >= UNBOWED_LEGEND_TURN and not u.get('legend'):
		u['legend'] = 1
		eEpic = iid("BUILDINGCLASS_NATIONAL_EPIC")
		if unbowedUnmet(iPlayer) and eEpic >= 0 and pPlayer.getBuildingClassCount(eEpic) == 0:
			texts.append(UNBOWED_LEGEND)
			u['legendShown'] = 1
	if turn >= UNBOWED_SAGA_LATE and u.get('legend') and not u.get('legendShown') and not u.get('sagaDone'):
		# the Saga Hall was built before the legend: its songs are understood now
		u['sagaDone'] = 1
		eEpic = iid("BUILDINGCLASS_NATIONAL_EPIC")
		if eEpic >= 0 and pPlayer.getBuildingClassCount(eEpic) > 0:
			unbowedReveal(iPlayer)
	# the Archmage
	(arch, xp) = unbowedArchmage(pPlayer)
	if arch is not None:
		if xp >= 50 and not u['am50']:
			u['am50'] = 1
			texts.append("Your Archmage %s has walked deep into the Mind source. The other mages lower their eyes when he passes." % arch.getName())
		if xp >= 100 and not u['am100']:
			u['am100'] = 1
			texts.append("%s has become a power in the world. Even the Emberthrone's sorcerers speak his name carefully now." % arch.getName())
	status = unbowedStatus(iPlayer, free, xp)
	(ob, nfree, am) = status
	archName = None
	if arch is not None and am:
		archName = arch.getName()
	if nfree and ob >= nfree and not u['ob']:
		u['ob'] = 1
		texts.append("OPEN ROADS\n\nFor the first time, every free people still standing has opened its borders to you at once. Envoys, traders and refugees move freely across the north.")
	for (t, text) in UNBOWED_TURNS:
		if turn >= t and t not in u['turns']:
			u['turns'].append(t)
			texts.append(text + unbowedLine(status, turn, archName))
	won = (ob >= nfree and am)
	lost = (not won) and turn >= UNBOWED_LAST_TURN
	if won or lost:
		u['over'] = 1
	putState(st)
	for t in texts:
		popup(iPlayer, t)
	if won:
		popup(iPlayer, "THE FREE NORTH\n\nYour three cities stand, every free people keeps its borders open to you, and your Archmage stands beside you. The collar is still on its cushion in the Sultan's hall. The north is free.")
		eWin = iid("VICTORY_DIPLOMATIC")     # 10.18: Free North counts as a Concord victory
		if eWin < 0:
			eWin = iid("VICTORY_CONQUEST")
		gc.getGame().setWinner(pPlayer.getTeam(), eWin)
	elif lost:
		u['over'] = 0
		putState(st)
		unbowedLose(iPlayer, "THE LONG WINTER\n\nTwo hundred years have passed and the north stands alone. Without allies, the Emberthrone's patience outlasts yours." + unbowedLine(status, turn, archName))

def makeNodes():
	"Pick spread-out land plots to be mana nodes."
	game = gc.getGame()
	pMap = CyMap()
	w = pMap.getGridWidth()
	h = pMap.getGridHeight()
	want = max(6, min(24, (w * h) // 150))
	nodes = []
	tries = 0
	while len(nodes) < want and tries < 2000:
		tries = tries + 1
		x = game.getSorenRandNum(w, "ffhl node x")
		y = game.getSorenRandNum(h, "ffhl node y")
		p = pMap.plot(x, y)
		if p.isNone() or p.isWater() or p.isPeak() or p.isCity():
			continue
		if p.getBonusType(-1) != -1 or p.getImprovementType() != -1:
			continue
		ok = True
		for (nx, ny) in nodes:
			if max(abs(nx - x), abs(ny - y)) < 4:
				ok = False
				break
		if ok:
			nodes.append((x, y))
	return nodes

# ---------------------------------------------------------------- mana source types
# (name, flavor line shown when you first find one, opening text of the Whispers event)
SOURCE_TYPES = [
	("Celestial Nexus",
	 "Stars that fell long ago still glow beneath the soil, and the night sky hangs closer here than anywhere else.",
	 "As your borders close around the Celestial Nexus, the stars seem to lean down and listen. A thin, bright voice speaks in a tongue older than the Elders, counting the names of lights that fell long ago."),
	("Life Fountain",
	 "Green shoots rise through any season. Wounds knit, seeds sprout overnight, and the air smells of rain.",
	 "As your borders close around the Life Fountain, the grass bends toward it though there is no wind. A warm voice, like many children laughing underwater, offers you a taste of its green."),
	("Mind Mirror",
	 "Faint thoughts drift on the air here, the half-remembered learning of the vanished Elders, never quite a word.",
	 "As your borders close around the Mind Mirror, your scouts report hearing their own thoughts spoken back to them, and a few they have never had."),
	("Spirit Gate",
	 "Pale lights drift between the stones. The dead linger here, and the Veil is thinner than a held breath.",
	 "As your borders close around the Spirit Gate, every lamp in the nearest village gutters at once. Pale voices ask, very politely, to be remembered."),
	("Primal Convergence",
	 "The oldest powers of the world gather here. Embers drift in the falling rain, and the wind smells of fresh-turned earth.",
	 "As your borders close around the Primal Convergence, embers and rain fall together on the same patch of ground. Something vast and patient asks whether you are strong enough to be given a little of the world's first fire."),
]
FIRST_SOURCE_NOTE = "Own a mana source inside your borders and it gives you +%d mana every turn. Once you have learned the proper rites, an Ash Reader can build a Ley Well on it to double that."

def aOrAn(name):
	if name and name[0].upper() in "AEIOU":
		return "an " + name
	return "a " + name

def defaultTypes(n):
	out = []
	for i in range(n):
		out.append(i % len(SOURCE_TYPES))
	return out

def assignTypes(n):
	"Give each mana source one of the five types, as evenly as possible, in a random order."
	types = defaultTypes(n)
	game = gc.getGame()
	i = len(types) - 1
	while i > 0:
		j = game.getSorenRandNum(i + 1, "ffhl source type")
		t = types[i]
		types[i] = types[j]
		types[j] = t
		i = i - 1
	return types

def sourceTypeOf(st, idx):
	try:
		return st['ntypes'][idx] % len(SOURCE_TYPES)
	except:
		return idx % len(SOURCE_TYPES)

def ensureState(st):
	"Fill in any value an older save does not have."
	for (k, v) in (('arm', 0), ('mana', {}), ('rituals', {}), ('seen', {}), ('stage', 0),
	               ('last', {}), ('ward', {}), ('lastTargets', []), ('missed', 0),
	               ('gap', 0), ('ashmax', ASHFALL_FIRST - ASHFALL_EVERY), ('income', {}),
	               ('seal', 0), ('ashmem', {}), ('pend', []), ('ashturn', {}), ('armfrac', 0.0),
	               ('typeseen', {}), ('whisper', {}), ('evdone', {}), ('evctx', {}), ('evlast', {}),
	               ('timers', []), ('bands', []), ('heroes', {}), ('visits', {}), ('firstbuilt', {}),
	               ('msgq', {}), ('tpnote', {}), ('mastery', {}), ('chron', {}), ('throne', {}), ('emberfall', {}),
               ('faithhap', {}), ('faithband', None), ('edict', {}), ('ekin', {}), ('gates', {}), ('stub', [])):
		if k not in st:
			st[k] = v
	if 'ntypes' not in st:
		st['ntypes'] = defaultTypes(len(st.get('nodes', [])))
	return st

# The mod's data lives in the save game as one packed string. Unpacking it is slow, so the
# unpacked copy is kept in memory and only unpacked again when the saved string changes
# (a game was loaded or started).
_cacheStr = None
_cacheSt = None

def _unpack(s):
	global _cacheStr, _cacheSt
	if _cacheSt is not None and s == _cacheStr:
		return _cacheSt
	t0 = time.clock()
	st = pickle.loads(s[len(PREFIX):])
	_cacheStr = s
	_cacheSt = st
	if TIMING:
		tAdd("state", t0)
	return st

def getState():
	s = gc.getGame().getScriptData()
	if s and s[:len(PREFIX)] == PREFIX:
		try:
			return ensureState(_unpack(s))
		except:
			pass
	(nodes, ntypes) = mapNodes()
	if nodes is None:
		nodes = makeNodes()
		ntypes = assignTypes(len(nodes))
	st = ensureState({'nodes': nodes, 'ntypes': ntypes})
	putState(st)
	return st

def putState(st):
	global _cacheStr, _cacheSt
	if 'nodes' not in st:
		# 11.15: never save a state that has lost its mana sources (that would break every mana feature for good)
		logError("putState: state without mana sources not saved")
		return
	t0 = time.clock()
	s = PREFIX + pickle.dumps(st)
	gc.getGame().setScriptData(s)
	_cacheStr = s
	_cacheSt = st
	if TIMING:
		tAdd("state", t0)

def peekState():
	"Read the saved state without creating one (safe to call from interface code)."
	try:
		s = gc.getGame().getScriptData()
		if s and s[:len(PREFIX)] == PREFIX:
			return _unpack(s)
	except:
		pass
	return None

GREAT_TEMPLES = ("BUILDING_BUDDHIST_CATHEDRAL", "BUILDING_CHRISTIAN_CATHEDRAL", "BUILDING_CONFUCIAN_CATHEDRAL",
                 "BUILDING_HINDU_CATHEDRAL", "BUILDING_ISLAMIC_CATHEDRAL", "BUILDING_JEWISH_CATHEDRAL",
                 "BUILDING_TAOIST_CATHEDRAL")
CORP_HQS = ("BUILDING_CORPORATION_1", "BUILDING_CORPORATION_2", "BUILDING_CORPORATION_3", "BUILDING_CORPORATION_4",
            "BUILDING_CORPORATION_5", "BUILDING_CORPORATION_6", "BUILDING_CORPORATION_7")

def hasBuilding(pCity, name):
	b = iid(name)
	if b != -1 and pCity.getNumRealBuilding(b) > 0:
		return True
	if name == "BUILDING_BLASPHEMOUS_ALTAR":
		b = iid("BUILDING_AOA_ABYSSAL_OBELISK")      # 11.17: the Voidhold's Altar counts as an Altar everywhere
		return b != -1 and pCity.getNumRealBuilding(b) > 0
	return False

_classBuildings = {}

def buildingsOfClass(className):
	"Every building of one kind (BUILDINGCLASS_...), unique buildings included. Worked out once."
	lst = _classBuildings.get(className)
	if lst is None:
		lst = []
		iClass = iid(className)
		if iClass != -1:
			for i in range(gc.getNumBuildingInfos()):
				if gc.getBuildingInfo(i).getBuildingClassType() == iClass:
					lst.append(i)
			_classBuildings[className] = lst
	return lst

def hasBuildingClass(pCity, className):
	for b in buildingsOfClass(className):
		if pCity.getNumRealBuilding(b) > 0:
			return True
	return False

# ---- The repeating techs of the last column (6.6) ----
PERP_LEGION = "TECH_PERPETUAL_LEGION"
PERP_LEGION_XP = 2      # experience per level for new fighting units (9.1: stated as +2; it used to be +1 counted twice)
PERP_INDUSTRY = "TECH_PERPETUAL_INDUSTRY"
PERP_COMMERCE = "TECH_PERPETUAL_COMMERCE"
PERP_HARMONY = "TECH_PERPETUAL_HARMONY"
PERP_VITALITY = "TECH_PERPETUAL_VITALITY"
PERP_LEGACY = "TECH_LEY_LEGACY"
PERP_TECHS = (PERP_LEGION, PERP_INDUSTRY, PERP_COMMERCE, PERP_HARMONY, PERP_VITALITY, PERP_LEGACY)
PERP_HAMMERS = 2        # Industry: hammers per city per turn, per level
PERP_BEAKERS = 5        # Industry: beakers per city per turn, per level
PERP_CROWNS = 3         # Commerce: crowns per city per turn, per level
PERP_FREE_UNITS = 3     # Legion: units free of upkeep, per level
_legionFree = {}        # 10.21: player -> free units already added for Legion (kept in the saved state too)
PERP_COST_STEP = 2000   # each level of a tech costs this much more than the one before (base 10000)
PERP_COST_BASE = 10000
_perpCache = [-1, {}]
_perpC0Done = {}
_perpTrimDone = {}
_perpAny = {}
_perpIds = []

def perpReset():
	"A new or loaded game: forget everything remembered about the repeating techs."
	_perpCache[0] = -1
	_perpC0Done.clear()
	_perpTrimDone.clear()
	_perpAny.clear()
	del _perpIds[:]

def perpLevels(iPlayer):
	"How many times this player has researched each repeating tech (a dictionary by tech type)."
	try:
		turn = gc.getGame().getGameTurn()
		if _perpCache[0] != turn:
			_perpCache[0] = turn
			st = peekState()
			if st is None:
				_perpCache[1] = {}
			else:
				_perpCache[1] = st.get('perp', {})
		return _perpCache[1].get(iPlayer, {})
	except:
		return {}

def perpLevel(iPlayer, name):
	if _perpAny.get(iPlayer) == 0:
		return 0
	return perpLevels(iPlayer).get(name, 0)

def perpAcquired(iTech, iPlayer):
	"Called when a tech is learned: count one more level if it is one of the repeating techs."
	if iPlayer < 0 or iTech < 0:
		return
	name = gc.getTechInfo(iTech).getType()
	if name not in PERP_TECHS:
		return
	st = getState()
	d = st.setdefault('perp', {})
	p = d.setdefault(iPlayer, {})
	p[name] = p.get(name, 0) + 1
	if name == PERP_LEGACY:
		try:
			if gc.getPlayer(iPlayer).isHuman():
				dd = throneData(st, iPlayer)
				if dd['on']:
					throneEarn(st, iPlayer, dd, 'legacy')
		except:
			logError("legacy throne")
	putState(st)
	_perpCache[0] = -1
	_perpAny[iPlayer] = 1

def perpExperience(pCity, pUnit):
	"Perpetual Legion: each level gives a new fighting unit +2 experience."
	lv = perpLevel(pCity.getOwner(), PERP_LEGION)
	if lv > 0 and pUnit.baseCombatStr() > 0:
		pUnit.changeExperience(PERP_LEGION_XP * lv, -1, False, False, False)

def perpCostTrim(iPlayer, cur, name, L, turn):
	"Keep the cost of the tech being researched at base + 2000 per earlier level of that same tech."
	key = "%d:%s:%d" % (iPlayer, name, L)
	if key in _perpTrimDone and turn % 3 != 0:
		return
	_perpTrimDone[key] = 1
	pTeam = gc.getTeam(gc.getPlayer(iPlayer).getTeam())
	st = getState()
	c0 = st.get('perpc0', {}).get(iPlayer, {}).get(name)
	if not c0:
		return
	target = c0 * (PERP_COST_BASE + PERP_COST_STEP * L) // PERP_COST_BASE
	now = pTeam.getResearchCost(cur)
	want = now - target
	trim = st.setdefault('perptrim', {})
	have = trim.get(key, 0)
	delta = want - have
	if delta == 0:
		return
	prog = pTeam.getResearchProgress(cur)
	if delta < 0 and prog + delta < 0:
		delta = -prog
	if delta == 0:
		return
	pTeam.changeResearchProgress(cur, delta, iPlayer)
	trim[key] = have + delta
	putState(st)

def perpRecordCost(iPlayer, cur, name):
	"Note what a repeating tech costs at level 0 (once per player and tech, when it is first being researched)."
	st = getState()
	if st.get('perp', {}).get(iPlayer, {}).get(name, 0) > 0:
		return
	d = st.setdefault('perpc0', {}).setdefault(iPlayer, {})
	if name not in d:
		d[name] = gc.getTeam(gc.getPlayer(iPlayer).getTeam()).getResearchCost(cur)
		putState(st)

def perpTurn(iPlayer):
	"""The per-turn part of the repeating techs, once per player turn. A player with none of them costs one
	look at what is being researched. Hammers and culture are paid every third turn, three times over."""
	pPlayer = gc.getPlayer(iPlayer)
	cur = pPlayer.getCurrentResearch()
	if not _perpIds:
		for n in PERP_TECHS:
			_perpIds.append(iid(n))
	curPerp = cur >= 0 and cur in _perpIds
	if curPerp:
		name = PERP_TECHS[_perpIds.index(cur)]
		k = "%d:%s" % (iPlayer, name)
		if k not in _perpC0Done:
			_perpC0Done[k] = 1
			perpRecordCost(iPlayer, cur, name)
	if not _perpAny:
		st = peekState()
		have = {}
		if st is not None:
			have = st.get('perp', {})
		for i in range(gc.getMAX_CIV_PLAYERS()):
			if have.get(i):
				_perpAny[i] = 1
		_perpAny[-1] = 0
	if not _perpAny.get(iPlayer):
		_perpAny[iPlayer] = 0
		return
	lv = perpLevels(iPlayer)
	if not lv:
		return
	turn = gc.getGame().getGameTurn()
	ind = lv.get(PERP_INDUSTRY, 0)
	com = lv.get(PERP_COMMERCE, 0)
	leg = lv.get(PERP_LEGACY, 0)
	lgn = lv.get(PERP_LEGION, 0)
	n = pPlayer.getNumCities()
	if n > 0 and turn % 3 == 0 and (ind > 0 or leg > 0):
		(c, it) = pPlayer.firstCity(False)
		while c is not None:
			if ind > 0:
				c.changeProduction(PERP_HAMMERS * ind * 3)
			if leg > 0:
				c.changeCulture(iPlayer, leg * 3, True)
			(c, it) = pPlayer.nextCity(it, False)
	if ind > 0 and n > 0 and cur >= 0:
		gc.getTeam(pPlayer.getTeam()).changeResearchProgress(cur, PERP_BEAKERS * ind * n, iPlayer)
	if com > 0 and n > 0:
		pPlayer.changeGold(PERP_CROWNS * com * n)
	# 10.21: Legion makes 3 units per level free of upkeep by raising the free-unit allowance (it used to
	# pay gold back each turn, worked out from the military units only)
	# 10.23: the game has no script call to raise the free-unit allowance, so the upkeep of these
	# units is paid back in gold instead (upkeepRefund, together with Self-Sufficient units)
	_legionFree[iPlayer] = PERP_FREE_UNITS * lgn
	if curPerp:
		L = lv.get(name, 0)
		if L > 0:
			perpCostTrim(iPlayer, cur, name, L, turn)


# ---- worn walls: at the old obsolete tech, Ramparts and Stronghold are swapped for their worn versions ----
# (plain building, worn building, tech that wears it); Thorn Hold, Artificer's Forge and Dragonhold never wear
WORN = (("BUILDING_WALLS", "BUILDING_WALLS_WORN", "TECH_RIFLING"),
        ("BUILDING_CASTLE", "BUILDING_CASTLE_WORN", "TECH_ECONOMICS"))

def wornPlayer(iPlayer):
	pPlayer = gc.getPlayer(iPlayer)
	pTeam = gc.getTeam(pPlayer.getTeam())
	for plain, worn, tech in WORN:
		iPlain = iid(plain)
		iWorn = iid(worn)
		if iPlain < 0 or iWorn < 0 or not pTeam.isHasTech(iid(tech)):
			continue
		(pCity, it) = pPlayer.firstCity(False)
		while pCity:
			if pCity.getNumRealBuilding(iPlain) > 0:
				pCity.setNumRealBuilding(iPlain, 0)
				pCity.setNumRealBuilding(iWorn, 1)
			(pCity, it) = pPlayer.nextCity(it, False)

def wornTech(iTech, iTeam):
	for plain, worn, tech in WORN:
		if iTech == iid(tech):
			for iPlayer in range(gc.getMAX_PLAYERS()):
				p = gc.getPlayer(iPlayer)
				if p.isAlive() and p.getTeam() == iTeam:
					wornPlayer(iPlayer)
			return

# ---- 11.17: the Heirs of Ithilar ----
# Elder Academy research and Veil Keeper strength follow the Armageddon counter in steps of 10 (0-9, 10-19, ... 90-99; 100+ = nothing).
VEIL_UNIT = "UNIT_AOA_VEIL_KEEPER"
ACADEMY = "BUILDING_AOA_ELDER_ACADEMY"
LORE_PCT = (45, 40, 35, 27, 20, 17, 13, 10, 7, 3)     # matches BUILDING_AOA_ELDER_LORE_0..9
VEIL_PCT = (25, 23, 20, 18, 15, 13, 10, 8, 5, 3)      # matches PROMOTION_AOA_VEILSWORN_0..9

def veilBand(arm):
	return min(int(arm) // 10, 10)

VILLA = "BUILDING_AOA_VILLA"        # 12.5: Aristocratic Villa (Valaria): production by the counter
VILLA_PCT = (20, 15, 10, 5, 0, -5, -10)   # BUILDING_AOA_VILLA_VIGOR_0..6 (no marker for 0%)

def villaBand(arm):
	a = int(arm)
	if a < 100:
		return max(0, a) // 25
	if a < 150:
		return 4
	if a < 200:
		return 5
	return 6

def villaSync(pCity, band):
	"The city's Villa marker matches the counter band (only while it has an Aristocratic Villa)."
	has = pCity.getNumRealBuilding(iid(VILLA)) > 0
	for k in range(len(VILLA_PCT)):
		e = iid("BUILDING_AOA_VILLA_VIGOR_%d" % k)
		if e == -1:
			continue
		want = 0
		if has and k == band:
			want = 1
		if pCity.getNumRealBuilding(e) != want:
			pCity.setNumRealBuilding(e, want)

def villaSyncAll(band):
	e = iid(VILLA)
	if e == -1:
		return
	for iPlayer in range(gc.getMAX_PLAYERS()):
		p = gc.getPlayer(iPlayer)
		if not p.isAlive() or p.countNumBuildings(e) == 0:
			continue
		(c, it) = p.firstCity(False)
		while c:
			villaSync(c, band)
			(c, it) = p.nextCity(it, False)

def academySync(pCity, band):
	"The city's Elder Lore marker matches the counter band (only while it has an Elder Academy)."
	has = pCity.getNumRealBuilding(iid(ACADEMY)) > 0
	for k in range(10):
		e = iid("BUILDING_AOA_ELDER_LORE_%d" % k)
		if e == -1:
			continue
		want = 0
		if has and k == band:
			want = 1
		if pCity.getNumRealBuilding(e) != want:
			pCity.setNumRealBuilding(e, want)

VEILSWORN = "PROMOTION_AOA_VEILSWORN"     # learned by holy Religious units, free for Veil Keepers

def veilUnitSync(pUnit, band):
	"A unit with Veilsworn carries the one strength promotion for the band; any other unit carries none."
	eBase = iid(VEILSWORN)
	isKeeper = eBase != -1 and pUnit.isHasPromotion(eBase)
	for k in range(10):
		e = iid("PROMOTION_AOA_VEILSWORN_%d" % k)
		if e == -1:
			continue
		want = isKeeper and k == band
		if pUnit.isHasPromotion(e) != want:
			pUnit.setHasPromotion(e, want)

def veilSyncAll(band):
	"Runs only when the counter crosses a step of 10."
	eAcad = iid(ACADEMY)
	eKeeper = iid(VEIL_UNIT)
	for iPlayer in range(gc.getMAX_PLAYERS()):
		p = gc.getPlayer(iPlayer)
		if not p.isAlive():
			continue
		if eAcad != -1:
			(c, it) = p.firstCity(False)
			while c:
				academySync(c, band)
				(c, it) = p.nextCity(it, False)
		eBase = iid(VEILSWORN)
		if eBase != -1:
			(u, it) = p.firstUnit(False)
			while u:
				if u.isHasPromotion(eBase) or veilAny(u):
					veilUnitSync(u, band)
				(u, it) = p.nextUnit(it, False)

def veilAny(pUnit):
	"Does the unit carry any Veilsworn strength promotion (e.g. kept through an upgrade)?"
	for k in range(10):
		e = iid("PROMOTION_AOA_VEILSWORN_%d" % k)
		if e != -1 and pUnit.isHasPromotion(e):
			return True
	return False

VOID_TRAIT = "TRAIT_VOIDTOUCHED"     # 11.17: the Voidhold leader's trait
VOID_CALM = "BUILDING_AOA_VOID_CALM"   # -50% war weariness, kept in a Void-Touched leader's capital

def armRaise(st, iPlayer, n):
	"11.17: raise the Armageddon counter for a player's own action; a Void-Touched leader's actions count double."
	add = n
	try:
		e = iid(VOID_TRAIT)
		if n > 0 and iPlayer >= 0 and e != -1 and gc.getPlayer(iPlayer).hasTrait(e):
			add = n * 2
			if gc.getPlayer(iPlayer).isHuman():
				msg(iPlayer, "Void-Touched: the Armageddon counter rises by %d more." % n)
	except:
		logError("armRaise")
	st['arm'] = st['arm'] + add
	_armNow[0] = st['arm']
	return add

def voidCalmTurn(iPlayer):
	"Start of a Void-Touched leader's turn: the war weariness marker sits in the capital (moves with the Palace)."
	e = iid(VOID_TRAIT)
	b = iid(VOID_CALM)
	if e == -1 or b == -1:
		return
	pPlayer = gc.getPlayer(iPlayer)
	if not pPlayer.hasTrait(e):
		return
	cap = pPlayer.getCapitalCity()
	if cap is None or cap.isNone() or cap.getNumRealBuilding(b) > 0:
		return
	(c, it) = pPlayer.firstCity(False)
	while c:
		if c.getNumRealBuilding(b) > 0:
			c.setNumRealBuilding(b, 0)
		(c, it) = pPlayer.nextCity(it, False)
	cap.setNumRealBuilding(b, 1)

VOIDTOUCHED = "PROMOTION_AOA_VOIDTOUCHED"     # 11.17: learned by unholy Religious units; Voidbringers and Abyssal Obelisk units get it
VOID_PCT = (1, 3, 6, 8, 11, 13, 15, 18, 20, 23, 25)  # matches PROMOTION_AOA_VOIDTOUCHED_0..10: counter 50, 60, ... 150+

def voidBand(arm):
	"-1 below 50, then 0 for 50-59 up to 10 for 150 or more."
	if arm < 50:
		return -1
	return min((int(arm) - 50) // 10, 10)

def voidUnitSync(pUnit, band):
	eBase = iid(VOIDTOUCHED)
	has = eBase != -1 and pUnit.isHasPromotion(eBase)
	for k in range(len(VOID_PCT)):
		e = iid("PROMOTION_AOA_VOIDTOUCHED_%d" % k)
		if e == -1:
			continue
		want = has and k == band
		if pUnit.isHasPromotion(e) != want:
			pUnit.setHasPromotion(e, want)

def voidAny(pUnit):
	for k in range(len(VOID_PCT)):
		e = iid("PROMOTION_AOA_VOIDTOUCHED_%d" % k)
		if e != -1 and pUnit.isHasPromotion(e):
			return True
	return False

def voidSyncAll(band):
	"Runs only when the counter crosses a step of 10 (from 50 up)."
	eBase = iid(VOIDTOUCHED)
	if eBase == -1:
		return
	for iPlayer in range(gc.getMAX_PLAYERS()):
		p = gc.getPlayer(iPlayer)
		if not p.isAlive():
			continue
		(u, it) = p.firstUnit(False)
		while u:
			if u.isHasPromotion(eBase) or voidAny(u):
				voidUnitSync(u, band)
			(u, it) = p.nextUnit(it, False)

def veilBandTurn(st):
	band = veilBand(st['arm'])
	if st.get('veilband') != band:
		st['veilband'] = band
		veilSyncAll(band)
	wb = villaBand(st['arm'])
	if st.get('villaband', -1) != wb:
		st['villaband'] = wb
		villaSyncAll(wb)
	vb = voidBand(st['arm'])
	if st.get('voidband', -2) != vb:
		st['voidband'] = vb
		voidSyncAll(vb)
	_armNow[0] = st['arm']
	eb = embraceBand(st['arm'])
	if st.get('embraceband', -1) != eb:
		st['embraceband'] = eb
		embraceSyncAll(eb)
	try:
		cycle().bandTurn(st)      # 12.8: the Garden of the World's food (only when the counter crosses a band)
	except:
		logError("garden band")

# 12.6 Heralds of the End (Ethiopia slot)
HERALDS = "CIVILIZATION_ETHIOPIA"
HERALDS_FAITH = "RELIGION_HINDUISM"      # the Eternal Wheel
MORTUARY = "BUILDING_OTTOMAN_HAMMAM"     # Mortuary Garden
MORTUARY_ARM = 100                       # can be started only while the counter is above this
EMBRACE_STEP = 50                        # Embrace the End: +5% strength per 50 of the counter, up to +20%
EMBRACE_MAX = 4
EMBRACE_PROMOS = ("PROMOTION_AOA_EMBRACE_END_0", "PROMOTION_AOA_EMBRACE_END_1", "PROMOTION_AOA_EMBRACE_END_2",
                  "PROMOTION_AOA_EMBRACE_END_3", "PROMOTION_AOA_EMBRACE_END_4")
_armNow = [None]     # the counter as of the last turn start or raise (not saved: read once after a load)

def armNow():
	"The Armageddon counter, without unpickling the state each time (build list checks)."
	if _armNow[0] is None:
		try:
			st = peekState()
			if st is not None:
				_armNow[0] = st['arm']
		except:
			pass
	if _armNow[0] is None:
		return 0
	return _armNow[0]

def embraceBand(arm):
	b = int(arm) / EMBRACE_STEP
	if b > EMBRACE_MAX:
		b = EMBRACE_MAX
	if b < 0:
		b = 0
	return b

def embraceHas(u):
	for n in EMBRACE_PROMOS:
		e = iid(n)
		if e != -1 and u.isHasPromotion(e):
			return True
	return False

def embraceSet(u, band):
	for k in range(len(EMBRACE_PROMOS)):
		e = iid(EMBRACE_PROMOS[k])
		if e != -1:
			u.setHasPromotion(e, k == band)

def embraceSyncAll(band):
	"Runs only when the counter crosses a step of 50: units with Embrace the End get the matching strength."
	for iPlayer in range(gc.getMAX_PLAYERS()):
		p = gc.getPlayer(iPlayer)
		if not p.isAlive():
			continue
		(u, it) = p.firstUnit(False)
		while u:
			if embraceHas(u):
				embraceSet(u, band)
			(u, it) = p.nextUnit(it, False)

def isHeralds(iPlayer):
	try:
		return iPlayer >= 0 and gc.getPlayer(iPlayer).getCivilizationType() == iid(HERALDS)
	except:
		return False

def heraldsCityBuilt(pCity):
	"The Heralds' first city founds the Eternal Wheel there (if no one has yet), and they take it as their faith for good."
	iPlayer = pCity.getOwner()
	if not isHeralds(iPlayer) or gc.getPlayer(iPlayer).getNumCities() != 1:
		return
	r = iid(HERALDS_FAITH)
	if r == -1:
		return
	g = gc.getGame()
	if g.getReligionGameTurnFounded(r) < 0:
		gc.getPlayer(iPlayer).foundReligion(r, r, True)
		h = g.getHolyCity(r)
		if h is None or h.isNone() or h.getX() != pCity.getX() or h.getY() != pCity.getY():
			g.setHolyCity(r, pCity, False)
	if not pCity.isHasReligion(r):
		pCity.setHasReligion(r, True, True, False)
	gc.getPlayer(iPlayer).setLastStateReligion(r)

def heraldsReligionChanged(iPlayer, iNew):
	"The Heralds can never leave the Eternal Wheel: any change of faith is turned back."
	if not isHeralds(iPlayer):
		return
	r = iid(HERALDS_FAITH)
	if r == -1 or iNew == r or gc.getGame().getReligionGameTurnFounded(r) < 0:
		return
	gc.getPlayer(iPlayer).setLastStateReligion(r)
	if gc.getPlayer(iPlayer).isHuman():
		msg(iPlayer, "The Heralds of the End follow the Eternal Wheel forever.")

# Diplomatic trait: +2 attitude from every civ; +1 Legacy and +1 Crown in every city per Open Borders agreement.
DIPLOMATIC = "TRAIT_DIPLOMATIC"
DIPLO_ATTITUDE = 2
OPEN_DOORS = "BUILDING_AOA_OPEN_DOORS"

def diplomaticStart():
	"Game start: every civ likes a Diplomatic leader 2 more."
	eTrait = iid(DIPLOMATIC)
	if eTrait == -1:
		return
	for iDip in range(gc.getMAX_CIV_PLAYERS()):
		pDip = gc.getPlayer(iDip)
		if not pDip.isAlive() or not pDip.hasTrait(eTrait):
			continue
		for i in range(gc.getMAX_CIV_PLAYERS()):
			if i != iDip and gc.getPlayer(i).isAlive():
				gc.getPlayer(i).AI_changeAttitudeExtra(iDip, DIPLO_ATTITUDE)

def diplomaticTurn(st, iPlayer):
	"Start of a Diplomatic player's turn: count Open Borders; cities change only when the count or city count changes."
	pPlayer = gc.getPlayer(iPlayer)
	eTrait = iid(DIPLOMATIC)
	if eTrait == -1 or not pPlayer.hasTrait(eTrait):
		return
	eB = iid(OPEN_DOORS)
	if eB == -1:
		return
	iTeam = pPlayer.getTeam()
	pTeam = gc.getTeam(iTeam)
	n = 0
	for t2 in range(gc.getMAX_CIV_TEAMS()):
		if t2 != iTeam and gc.getTeam(t2).isAlive() and pTeam.isOpenBorders(t2):
			n = n + 1
	key = (n, pPlayer.getNumCities())
	od = st.setdefault('opendoors', {})
	if od.get(iPlayer) == key:
		return
	od[iPlayer] = key
	eClass = gc.getBuildingInfo(eB).getBuildingClassType()
	(c, it) = pPlayer.firstCity(False)
	while c:
		if n > 0:
			if c.getNumRealBuilding(eB) == 0:
				c.setNumRealBuilding(eB, 1)
			c.setBuildingCommerceChange(eClass, CommerceTypes.COMMERCE_CULTURE, n)
			c.setBuildingCommerceChange(eClass, CommerceTypes.COMMERCE_GOLD, n)
		elif c.getNumRealBuilding(eB) > 0:
			c.setNumRealBuilding(eB, 0)
		(c, it) = pPlayer.nextCity(it, False)

UB_MANA = {"BUILDING_AZTEC_SACRIFICIAL_ALTAR": 1, "BUILDING_EGYPTIAN_OBELISK": 1, "BUILDING_KHMER_BARAY": 1, "BUILDING_MAYA_BALL_COURT": 2, "BUILDING_AOA_VILLA": 1,
           "BUILDING_NATIVE_AMERICA_TOTEM": 1, "BUILDING_PERSIAN_APOTHECARY": 1, "BUILDING_RUSSIAN_RESEARCH_INSTITUTE": 1,
           "BUILDING_AOA_CYCLE_ARCHIVES": 1, "BUILDING_AOA_GARDEN_SANCTUARY": 2, "BUILDING_AOA_GARDEN_SPRING": 2}     # 12.8

def cityManaParts(pCity):
	"""Every source of mana in one city, for the Mana Advisor: a dictionary of numbers
	(base, pop, lore, college, tower, temples, wonders, faith, altar, circle) plus 'total'."""
	parts = {'base': 1 + perpLevel(pCity.getOwner(), PERP_LEGACY), 'pop': pCity.getPopulation() // 4, 'lore': 0, 'college': 0, 'tower': 0,
	         'temples': 0, 'wonders': 0, 'faith': 0, 'altar': 0, 'circle': 0}
	if hasBuildingClass(pCity, "BUILDINGCLASS_LIBRARY"):
		parts['lore'] = 1
	if hasBuildingClass(pCity, "BUILDINGCLASS_AOA_MAGE_GUILD"):
		parts['lore'] = parts['lore'] + 1    # 10.5: the Mage Guild (counted with the other mana buildings)
		if pCity.getNumActiveBuilding(iid("BUILDING_AOA_ARCANE_COLLEGE")) > 0:
			parts['lore'] = parts['lore'] + 2    # 12.4: the Arcane College gives 3 in all
	if hasBuildingClass(pCity, "BUILDINGCLASS_AOA_ARCANE_BALLISTA"):
		parts['lore'] = parts['lore'] + 1    # 11.7: the Arcane Ballista
	for name, n in UB_MANA.items():             # 10.6: civs' unique buildings that make mana
		if hasBuilding(pCity, name):
			parts['lore'] = parts['lore'] + n
	if hasBuildingClass(pCity, "BUILDINGCLASS_UNIVERSITY"):
		parts['college'] = 1
	if hasBuildingClass(pCity, "BUILDINGCLASS_OBSERVATORY"):
		parts['tower'] = 1
	for name in GREAT_TEMPLES:
		if hasBuilding(pCity, name):
			parts['temples'] = parts['temples'] + 1
	# 9.1: the Wellspring Conflux makes 2; a Holy Shrine makes 1 more for the owner of the Basilica of the Dawn
	if hasBuilding(pCity, FAITH_CONFLUX):
		parts['temples'] = parts['temples'] + 1
	if hasBuilding(pCity, SHRINE_HOLY) and faithOwns(pCity.getOwner(), FAITH_BASILICA):
		parts['temples'] = parts['temples'] + 1
	try:
		n = pCity.getNumWorldWonders()
		for name in CORP_HQS:
			if hasBuilding(pCity, name):
				n = n - 1
		parts['wonders'] = max(0, n) * 2
		if hasBuilding(pCity, OATH):
			parts['wonders'] = parts['wonders'] + OATH_EXTRA_MANA
	except:
		pass
	if hasBuilding(pCity, CIRCLE):
		parts['circle'] = CIRCLE_MANA_PER_WELL * wellsInRadius(pCity)
	try:
		for r in range(gc.getNumReligionInfos()):
			if pCity.isHasReligion(r):
				parts['faith'] = 1
				break
	except:
		pass
	if hasBuilding(pCity, "BUILDING_BLASPHEMOUS_ALTAR"):
		parts['altar'] = 1
	parts['total'] = (parts['base'] + parts['pop'] + parts['lore'] + parts['college'] + parts['tower']
	                  + parts['temples'] + parts['wonders'] + parts['faith'] + parts['altar'] + parts['circle'])
	return parts

def cityMana(pCity):
	"Mana a single city produces each turn."
	return cityManaParts(pCity)['total']

def leyWell():
	return iid("IMPROVEMENT_LEY_WELL")

# 10.0: each civ's favorite mana source: 25% off its spells (AoaSpells_1.spellCost) and +1 food/hammer/crown on its Ley Wells
FAVORITE_SOURCE = {"CIVILIZATION_ARABIA": 2, "CIVILIZATION_AZTEC": 3, "CIVILIZATION_BABYLON": 4, "CIVILIZATION_BYZANTIUM": 0, "CIVILIZATION_CARTHAGE": 2, "CIVILIZATION_CELT": 1, "CIVILIZATION_CHINA": 0, "CIVILIZATION_EGYPT": 1, "CIVILIZATION_ENGLAND": 2, "CIVILIZATION_ETHIOPIA": 0, "CIVILIZATION_FRANCE": 1, "CIVILIZATION_GREECE": 2, "CIVILIZATION_HOLY_ROMAN": 0, "CIVILIZATION_INCA": 1, "CIVILIZATION_INDIA": 2, "CIVILIZATION_JAPAN": 3, "CIVILIZATION_KHMER": 0, "CIVILIZATION_KOREA": 2, "CIVILIZATION_MALI": 3, "CIVILIZATION_MAYA": 1, "CIVILIZATION_MONGOL": 4, "CIVILIZATION_NATIVE_AMERICA": 3, "CIVILIZATION_NETHERLANDS": 1, "CIVILIZATION_OTTOMAN": 4, "CIVILIZATION_PERSIA": 1, "CIVILIZATION_PORTUGAL": 2, "CIVILIZATION_ROME": 3, "CIVILIZATION_RUSSIA": 4, "CIVILIZATION_SPAIN": 0, "CIVILIZATION_SUMERIA": 1, "CIVILIZATION_VIKING": 1, "CIVILIZATION_ZULU": 3}
_favCache = {}

# 11.13: the Arcana civics. A source pact makes its source the player's favorite; the Pact of Rites gives none.
PACT_SOURCE = {"CIVIC_PACT_CELESTIAL": 0, "CIVIC_PACT_LIFE": 1, "CIVIC_PACT_MIND": 2, "CIVIC_PACT_SPIRIT": 3,
               "CIVIC_PACT_PRIMAL": 4, "CIVIC_PACT_RITES": -1}
_pactSrc = {}

def pactSource(iPlayer):
	"The source the player's Arcana pact names, -1 for the Pact of Rites, or None when its Arcana civic is not a pact."
	if not _pactSrc:
		for name in PACT_SOURCE.keys():
			c = iid(name)
			if c != -1:
				_pactSrc[c] = PACT_SOURCE[name]
				_pactSrc['opt'] = gc.getCivicInfo(c).getCivicOptionType()
	if 'opt' not in _pactSrc:
		return None
	try:
		return _pactSrc.get(gc.getPlayer(iPlayer).getCivics(_pactSrc['opt']))
	except:
		return None

def favoriteSource(iPlayer):
	"The source number (0 Celestial, 1 Life, 2 Mind, 3 Spirit, 4 Primal) this player favors, or -1. Set by its Arcana pact (11.13)."
	src = pactSource(iPlayer)
	if src is not None:
		return src
	got = _favCache.get(iPlayer)
	if got is None:
		got = -1
		try:
			e = gc.getPlayer(iPlayer).getCivilizationType()
			if e != -1:
				got = FAVORITE_SOURCE.get(gc.getCivilizationInfo(e).getType(), -1)
		except:
			got = -1
		_favCache[iPlayer] = got
	return got

def favYield(x, y, iSign):
	g = CyGame()
	g.setPlotExtraYield(x, y, YieldTypes.YIELD_FOOD, iSign)
	g.setPlotExtraYield(x, y, YieldTypes.YIELD_PRODUCTION, iSign)
	g.setPlotExtraYield(x, y, YieldTypes.YIELD_COMMERCE, iSign)

def nodeMana(p):
	"Mana an owned node tile gives each turn: doubled by a Ley Well."
	w = leyWell()
	if w != -1 and p.getImprovementType() == w:
		if hasCivic(p.getOwner(), DEVO_CONCORD):
			return LEY_WELL_MANA + CONCORD_MANA
		return LEY_WELL_MANA
	return MANA_PER_NODE

_wellCache = {}
_aegisIds = {}
_connWarned = [False]

def wellIntact(p):
	"True if this tile has a Ley Well that has not been pillaged."
	w = leyWell()
	if w == -1 or p.isNone() or p.getImprovementType() != w:
		return False
	try:
		if p.isImprovementPillaged():
			return False
	except:
		pass
	return True

def ownedWells(iPlayer):
	"""A player's intact Ley Wells grouped by kind of source: {kind: [(x, y), ...]}. Worked out once per game
	turn and per player (it is dropped when a Ley Well is built and at the start of the player's turn)."""
	turn = gc.getGame().getGameTurn()
	got = _wellCache.get(iPlayer)
	if got is not None and got[0] == turn:
		return got[1]
	out = {}
	st = peekState()
	if st is not None:
		pMap = CyMap()
		idx = 0
		for (x, y) in st['nodes']:
			t = sourceTypeOf(st, idx)
			idx = idx + 1
			p = pMap.plot(x, y)
			if p.getOwner() == iPlayer and wellIntact(p):
				if t not in out:
					out[t] = []
				out[t].append((x, y))
	_wellCache[iPlayer] = (turn, out)
	return out

def hasAllWells(iPlayer):
	"True if the player owns an intact Ley Well on every kind of mana source."
	w = ownedWells(iPlayer)
	for t in range(len(SOURCE_TYPES)):
		if not w.get(t):
			return False
	return True

def aegisKindOf(eUnit):
	"The kind of source this unit's Aegis needs (0-4), 5 for the plain Aegis, or None for any other unit."
	if not _aegisIds:
		for name in AEGIS_KIND.keys():
			i = iid(name)
			if i != -1:
				_aegisIds[i] = AEGIS_KIND[name]
	return _aegisIds.get(eUnit)

def sourceStatus(iPlayer):
	"10.11, Mana Advisor: for each kind of source, (name, joined?, text): whether a Ley Well of it is joined to your capital, and if not, why."
	out = []
	st = peekState()
	cap = gc.getPlayer(iPlayer).getCapitalCity()
	pMap = CyMap()
	for k in range(len(SOURCE_TYPES)):
		name = SOURCE_TYPES[k][0]
		why = "none found"
		ok = False
		if st is not None:
			best = 0
			idx = 0
			for (x, y) in st['nodes']:
				t = sourceTypeOf(st, idx)
				idx = idx + 1
				if t != k:
					continue
				p = pMap.plot(x, y)
				if p.getOwner() != iPlayer:
					if best < 1:
						best = 1
						why = "not in your borders"
					continue
				if p.getImprovementType() != leyWell():
					if best < 2:
						best = 2
						why = "no Ley Well built"
					continue
				if not wellIntact(p):
					if best < 3:
						best = 3
						why = "Ley Well pillaged"
					continue
				conn = False
				try:
					conn = (cap is not None and not cap.isNone() and p.isConnectedTo(cap))
				except:
					conn = True
				if conn:
					ok = True
					why = "joined"
					break
				if best < 4:
					best = 4
					why = "no road or river to capital"
		out.append((name, ok, why))
	return out

def wellConnected(pCity, kind):
	"""True if the city's owner has an intact Ley Well on this kind of source that is joined to the city by road,
	railroad, river or ocean (the same link a strategic resource needs)."""
	wells = ownedWells(pCity.getOwner()).get(kind)
	if not wells:
		return False
	pMap = CyMap()
	for (x, y) in wells:
		try:
			if pMap.plot(x, y).isConnectedTo(pCity):
				return True
		except:
			# if the game cannot answer, do not lock the player out of the unit
			if not _connWarned[0]:
				_connWarned[0] = True
				logError("wellConnected")
			return True
	return False

def aegisUnits(iPlayer):
	out = []
	if not _aegisIds:
		aegisKindOf(-1)
	pPlayer = gc.getPlayer(iPlayer)
	(u, it) = pPlayer.firstUnit(False)
	while u:
		if u.getUnitType() in _aegisIds:
			out.append(u)
		(u, it) = pPlayer.nextUnit(it, False)
	return out

def updateMastery(st, iPlayer):
	"""Start of a player's turn: while they own a Ley Well on all five kinds of source every Aegis they have carries
	Ley Mastery (+1 move). It is only handed out or taken back when the answer changes."""
	m = st.get('mastery', {})
	on = hasAllWells(iPlayer)
	if m.get(iPlayer, False) == on:
		return
	pro = iid(MASTERY)
	if pro != -1:
		for u in aegisUnits(iPlayer):
			if u.isHasPromotion(pro) != on:
				u.setHasPromotion(pro, on)
	m[iPlayer] = on
	st['mastery'] = m

def givePromotion(pUnit, name):
	pro = iid(name)
	if pro != -1 and not pUnit.isHasPromotion(pro):
		pUnit.setHasPromotion(pro, True)

def totalWells(iPlayer):
	"How many intact Ley Wells the player owns, of every kind."
	n = 0
	w = ownedWells(iPlayer)
	for k in w.keys():
		n = n + len(w[k])
	return n

def aegisBuilt(pCity, pUnit):
	"""A finished Aegis. A Binding Circle gives +2 experience, and (once its owner knows the Art of War) +20% strength for good.
	Aegis III, IV and V are checked once for the Ley Wells their owner holds. A plain Aegis built after Common Hearth takes a
	free promotion for each kind of source its city is connected to. Ley Mastery if its owner holds all five wells."""
	if aegisKindOf(pUnit.getUnitType()) is None:
		return
	iOwner = pUnit.getOwner()
	inCircle = hasBuilding(pCity, CIRCLE)
	if inCircle:
		pUnit.changeExperience(CIRCLE_XP, -1, False, False, False)
		if hasTech(iOwner, CIRCLE_BOUND_TECH):
			givePromotion(pUnit, CIRCLE_BOUND)
	if hasBuilding(pCity, FAITH_WELL_MONASTERY):
		pUnit.changeExperience(FAITH_AEGIS_XP, -1, False, False, False)
	name = unitTypeName(pUnit)
	if name in MANA_CHECK_UNITS:
		extra = 0
		if hasBuilding(pCity, FAITH_FONT):
			extra = FAITH_FONT_WELLS
		n = min(totalWells(iOwner) + extra, MANA_CHECK_MAX)
		for bit in range(len(MANA_BOUND)):
			if n % (2 * (1 << bit)) >= (1 << bit):
				givePromotion(pUnit, MANA_BOUND[bit])
	if hasTech(iOwner, HEARTH_TECH):
		for kind in range(len(HEARTH_PROMOTIONS)):
			if wellConnected(pCity, kind):
				givePromotion(pUnit, HEARTH_PROMOTIONS[kind])
	pro = iid(MASTERY)
	if pro != -1 and hasAllWells(iOwner):
		pUnit.setHasPromotion(pro, True)

# ---------------------------------------------------------------- Beastmaster (7.0)
# The Beastmaster has one worker-style build per beast. Each build puts a hidden "mark" improvement on a tile that has no improvement;
# the moment the mark appears (onImprovementBuilt) it is removed again, the beast is created on the tile and the mana is spent.
# A Beastmaster remembers the unit numbers of his beasts in his own script data (a short list, checked only when a button is used),
# so nothing runs each turn. The Eagle's carry promotion is given once when Farsight Lenses is learned and once to each new Eagle.
BEASTMASTER = "UNIT_BEASTMASTER"
TAME_MAX = 3
TAME = {"BUILD_TAME_WOLF": ("IMPROVEMENT_TAME_WOLF", "UNIT_TAMED_WOLF", 15, 0),
        "BUILD_TAME_LION": ("IMPROVEMENT_TAME_LION", "UNIT_TAMED_LION", 25, 0),
        "BUILD_TAME_PANTHER": ("IMPROVEMENT_TAME_PANTHER", "UNIT_TAMED_PANTHER", 35, 0),
        "BUILD_TAME_BEAR": ("IMPROVEMENT_TAME_BEAR", "UNIT_TAMED_BEAR", 45, 0),
        "BUILD_TAME_EAGLE": ("IMPROVEMENT_TAME_EAGLE", "UNIT_TAMED_EAGLE", 55, 0),
        "BUILD_TAME_TURTLE": ("IMPROVEMENT_TAME_TURTLE", "UNIT_TAMED_TURTLE", 65, 1)}
TAME_ORDER = ("BUILD_TAME_WOLF", "BUILD_TAME_LION", "BUILD_TAME_PANTHER", "BUILD_TAME_BEAR", "BUILD_TAME_EAGLE", "BUILD_TAME_TURTLE")
BEAST_TAG = "AoAB:"     # 10.0: a tamed beast's script data names its Beastmaster (unit numbers can be reused)
EAGLE_UNIT = "UNIT_TAMED_EAGLE"
EAGLE_CARRY = "PROMOTION_EAGLE_CARRY"
CARRY_TECH = "TECH_OPTICS"
_tameBuild = {}
_tameImp = {}
_tameTypes = {}

def tameLoad():
	if _tameBuild:
		return
	for b in TAME.keys():
		bi = iid(b)
		imp = iid(TAME[b][0])
		un = iid(TAME[b][1])
		if bi == -1 or imp == -1 or un == -1:
			continue
		rec = (imp, un, TAME[b][2], TAME[b][3])
		_tameBuild[bi] = rec
		_tameImp[imp] = rec
		_tameTypes[un] = 1

def nearPlot(x, y):
	"The plot at x, y (wrapping round the map edge if the map does), or None if it is off the map."
	pMap = CyMap()
	w = pMap.getGridWidth()
	h = pMap.getGridHeight()
	if pMap.isWrapX():
		x = x % w
	elif x < 0 or x >= w:
		return None
	if pMap.isWrapY():
		y = y % h
	elif y < 0 or y >= h:
		return None
	return pMap.plot(x, y)

def seaSpot(pPlot, iPlayer):
	"An empty water tile next to this plot where a sea beast can be put, or None."
	iTeam = gc.getPlayer(iPlayer).getTeam()
	for dx in (-1, 0, 1):
		for dy in (-1, 0, 1):
			if dx == 0 and dy == 0:
				continue
			q = nearPlot(pPlot.getX() + dx, pPlot.getY() + dy)
			if q is None or q.isNone() or not q.isWater() or q.isCity() or q.getNumUnits() > 0:
				continue
			iOwn = q.getOwner()
			if iOwn != -1 and gc.getPlayer(iOwn).getTeam() != iTeam:
				continue
			return q
	return None

def beastKept(pUnit):
	"The (unit number, type) of every beast this Beastmaster still has alive."
	out = []
	s = pUnit.getScriptData()
	if not s:
		return out
	pPlayer = gc.getPlayer(pUnit.getOwner())
	parts = s.split("|")[0].split(",")
	for part in parts:
		if not part:
			continue
		try:
			i = int(part)
			u = pPlayer.getUnit(i)
			if u is not None and not u.isNone() and u.getUnitType() in _tameTypes and u.getScriptData() == BEAST_TAG + str(pUnit.getID()):
				out.append((i, u.getUnitType()))
		except:
			pass
	return out

def beastCanTame(pUnit, eUnit):
	"True if this Beastmaster has room for this beast: at most one of each kind and three in all."
	kept = beastKept(pUnit)
	if len(kept) >= TAME_MAX:
		return False
	for (i, t) in kept:
		if t == eUnit:
			return False
	return True

def canBuildTame(iX, iY, iBuild, iPlayer):
	"""Used by the game's can-build check for the Beastmaster's buttons. The tile must have no improvement (roads are fine), must not
	belong to someone else, you must hold the mana, and a Beastmaster of yours on the tile must have room for that beast."""
	try:
		tameLoad()
		rec = _tameBuild.get(iBuild)
		if rec is None:
			return -1
		p = CyMap().plot(iX, iY)
		if p.isNone() or p.isCity() or p.getImprovementType() != -1:
			return 0
		iOwn = p.getOwner()
		if iOwn != -1 and iOwn != iPlayer and gc.getPlayer(iOwn).getTeam() != gc.getPlayer(iPlayer).getTeam():
			return 0
		st = peekState()
		if st is None or st['mana'].get(iPlayer, 0) < rec[2]:
			return 0
		if rec[3] and seaSpot(p, iPlayer) is None:
			return 0
		iBeast = iid(BEASTMASTER)
		for i in range(p.getNumUnits()):
			u = p.getUnit(i)
			if u.getOwner() == iPlayer and u.getUnitType() == iBeast and beastCanTame(u, rec[1]):
				return -1
		return 0
	except:
		logError("canBuildTame")
		return 0

def spawnTamed(iX, iY, iImprovement):
	"The spawn mark has appeared: remove it, create the beast, spend the mana and note the beast on its Beastmaster."
	tameLoad()
	rec = _tameImp.get(iImprovement)
	if rec is None:
		return
	p = CyMap().plot(iX, iY)
	if p.getImprovementType() != -1:
		p.setImprovementType(ImprovementTypes.NO_IMPROVEMENT)
	iBeast = iid(BEASTMASTER)
	for i in range(p.getNumUnits()):
		u = p.getUnit(i)
		if u.getUnitType() != iBeast:
			continue
		iOwner = u.getOwner()
		if not beastCanTame(u, rec[1]):
			continue
		st = getState()
		if st['mana'].get(iOwner, 0) < rec[2]:
			continue
		iSX = iX
		iSY = iY
		if rec[3]:
			q = seaSpot(p, iOwner)
			if q is None:
				continue
			iSX = q.getX()
			iSY = q.getY()
		n = gc.getPlayer(iOwner).initUnit(rec[1], iSX, iSY, UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
		if n is None or n.isNone():
			return
		st['mana'][iOwner] = st['mana'].get(iOwner, 0) - rec[2]
		putState(st)
		keep = u.getScriptData()
		if keep:
			keep = keep + ","
		else:
			keep = ""
		u.setScriptData(keep + str(n.getID()))
		givePromotion(n, SELF_SUFFICIENT)       # 10.21: tamed beasts cost no upkeep
		if rec[1] == iid(EAGLE_UNIT):
			if hasTech(iOwner, CARRY_TECH):
				givePromotion(n, EAGLE_CARRY)
		updateHud()
		return

# ---- 10.0: taming from bottom-bar buttons (AoaSpells_1 draws them; BTN 7760 + beast). Every button always shows; a grayed one
# says why on hover. Clicks go through the network message, so every computer in the game tames the same way.
def beastRec(b):
	"(build number, (improvement, unit, mana, sea)) for beast button b, or None."
	tameLoad()
	if b < 0 or b >= len(TAME_ORDER):
		return None
	bi = iid(TAME_ORDER[b])
	rec = _tameBuild.get(bi)
	if rec is None:
		return None
	return (bi, rec)

def beastBlock(pUnit, b):
	"Why this Beastmaster cannot tame beast b right now ('' if he can)."
	r = beastRec(b)
	if r is None:
		return "This beast is not in the game."
	(bi, rec) = r
	iPlayer = pUnit.getOwner()
	eTech = gc.getBuildInfo(bi).getTechPrereq()
	if eTech != -1 and not gc.getTeam(gc.getPlayer(iPlayer).getTeam()).isHasTech(eTech):
		return "Requires %s." % gc.getTechInfo(eTech).getDescription()
	if not pUnit.canMove():
		return "No moves left this turn."
	p = pUnit.plot()
	iOwn = p.getOwner()
	if iOwn != -1 and gc.getPlayer(iOwn).getTeam() != gc.getPlayer(iPlayer).getTeam():
		return "Can't tame in another realm's lands."
	kept = beastKept(pUnit)
	for (i, t) in kept:
		if t == rec[1]:
			return "Already has a %s (one of each kind)." % gc.getUnitInfo(rec[1]).getDescription()
	if len(kept) >= TAME_MAX:
		return "Already has %d beasts." % TAME_MAX
	st = peekState()
	have = 0
	if st is not None:
		have = st['mana'].get(iPlayer, 0)
	cost = beastCost(pUnit, b, rec)
	if have < cost:
		return "Not enough mana: costs %d, you have %d." % (cost, have)
	if rec[3] and seaSpot(p, iPlayer) is None:
		return "No empty water tile next to him (it must have no units and not lie in another realm's waters)."
	return ""

TAME_STEP = 10      # 10.1: each call raises that beast's price for that Beastmaster by 10% of its base price

def beastCounts(pUnit):
	"How many times this Beastmaster has called each beast: {beast button: count} (kept after '|' in his script data)."
	out = {}
	s = pUnit.getScriptData()
	if not s or "|" not in s:
		return out
	for part in s.split("|")[1].split(","):
		if ":" in part:
			try:
				(k, v) = part.split(":")
				out[int(k)] = int(v)
			except:
				pass
	return out

def beastCost(pUnit, b, rec=None):
	if rec is None:
		rec = beastRec(b)[1]
	base = rec[2]
	return base + base * TAME_STEP * beastCounts(pUnit).get(b, 0) / 100

def beastHelp(pUnit, b):
	r = beastRec(b)
	if r is None:
		return u""
	(bi, rec) = r
	name = gc.getUnitInfo(rec[1]).getDescription()
	where = "on his tile"
	if rec[3]:
		where = "on an empty water tile next to him"
	s = u"<color=255,215,120>Call a %s</color>\nCalls a %s %s. It is yours for good, even if the Beastmaster falls.\nCost: %d mana for this Beastmaster (+10%% of the base price each time he calls one). One of each kind and %d beasts at most per Beastmaster. Does not use up his move." % (
		name, name, where, beastCost(pUnit, b, rec), TAME_MAX)
	why = beastBlock(pUnit, b)
	if why:
		s = s + u"\n<color=255,90,90>" + why + u"</color>"
	return s

def beastTame(pUnit, b):
	"Tame beast b now (checks everything again). Returns '' on success or the reason it failed."
	why = beastBlock(pUnit, b)
	if why:
		return why
	(bi, rec) = beastRec(b)
	iOwner = pUnit.getOwner()
	p = pUnit.plot()
	iSX = p.getX()
	iSY = p.getY()
	if rec[3]:
		q = seaSpot(p, iOwner)
		iSX = q.getX()
		iSY = q.getY()
	n = gc.getPlayer(iOwner).initUnit(rec[1], iSX, iSY, UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
	if n is None or n.isNone():
		return "The beast could not be placed."
	n.setScriptData(BEAST_TAG + str(pUnit.getID()))
	givePromotion(n, SELF_SUFFICIENT)           # 10.21: tamed beasts cost no upkeep
	st = getState()
	cost = beastCost(pUnit, b, rec)
	st['mana'][iOwner] = st['mana'].get(iOwner, 0) - cost
	ids = []
	for (i, t) in beastKept(pUnit):
		if i != n.getID():
			ids.append(str(i))
	ids.append(str(n.getID()))
	cnt = beastCounts(pUnit)
	cnt[b] = cnt.get(b, 0) + 1
	cs = []
	for k in cnt.keys():
		cs.append("%d:%d" % (k, cnt[k]))
	putState(st)
	pUnit.setScriptData(",".join(ids) + "|" + ",".join(cs))
	if rec[1] == iid(EAGLE_UNIT) and hasTech(iOwner, CARRY_TECH):
		givePromotion(n, EAGLE_CARRY)
	return ""

# ---- Sea creatures (7.1): a Sea Strider that wins against a wild sea creature captures it; wild creatures are placed once at game start.
CAPTURE_CLASS = "UNITCLASS_CARAVEL"
CAPTURES = {"UNIT_WILD_TURTLE": "UNIT_CAPTURED_TURTLE", "UNIT_WILD_SERPENT": "UNIT_CAPTURED_SERPENT"}
_capIds = {}
_capCls = []

def captureSea(pWinner, pLoser):
	"A Sea Strider has beaten a wild sea creature: its owner gets a captured one on the Strider's tile (with no moves left)."
	if not _capIds:
		for k in CAPTURES.keys():
			a = iid(k)
			b = iid(CAPTURES[k])
			if a != -1 and b != -1:
				_capIds[a] = b
		_capIds[-99] = 0
		_capCls.append(iid(CAPTURE_CLASS))
	cap = _capIds.get(pLoser.getUnitType())
	if cap is None or not _capCls:
		return
	if gc.getUnitInfo(pWinner.getUnitType()).getUnitClassType() != _capCls[0]:
		return
	pPlayer = gc.getPlayer(pWinner.getOwner())
	if pPlayer.isBarbarian():
		return
	n = pPlayer.initUnit(cap, pWinner.getX(), pWinner.getY(), UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
	if n is not None and not n.isNone():
		n.finishMoves()

WILD_TURTLE_PER = 400      # one wild Giant Turtle per this many deep-ocean tiles
WILD_SERPENT_PER = 600     # one wild Sea Serpent per this many deep-ocean tiles
WILD_EAGLE_PER = 120       # one wild Eagle per this many mountain peaks

def spawnWild():
	"Once, when a new game starts: put a few wild turtles and sea serpents in the deep ocean and wild eagles on mountain peaks."
	pMap = CyMap()
	iOcean = gc.getInfoTypeForString("TERRAIN_OCEAN")
	oceans = []
	peaks = []
	for x in range(pMap.getGridWidth()):
		for y in range(pMap.getGridHeight()):
			p = pMap.plot(x, y)
			if p.isWater():
				if p.getTerrainType() == iOcean:
					oceans.append((x, y))
			elif p.isPeak():
				peaks.append((x, y))
	game = gc.getGame()
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	plan = ((iid("UNIT_WILD_TURTLE"), oceans, WILD_TURTLE_PER, 2), (iid("UNIT_WILD_SERPENT"), oceans, WILD_SERPENT_PER, 1),
	        (iid("UNIT_WILD_EAGLE"), peaks, WILD_EAGLE_PER, 2))
	for (eUnit, spots, per, least) in plan:
		if eUnit == -1 or len(spots) < 1:
			continue
		n = len(spots) // per
		if n < least:
			n = least
		tries = 0
		while n > 0 and tries < 1000:
			tries = tries + 1
			(x, y) = spots[game.getSorenRandNum(len(spots), "AoA wild")]
			p = pMap.plot(x, y)
			if p.getNumUnits() > 0 or (p.isOwned() and tries < 800):
				continue
			pBarb.initUnit(eUnit, x, y, UnitAITypes.UNITAI_ANIMAL, DirectionTypes.DIRECTION_SOUTH)
			n = n - 1

PIRATE_TAG = "AOA_PIRATE:"     # set by the Smugglers' Maw map script: "C" is Blackwater Hold, "I" an island town
PIRATE_NAMES = ["Gallows Point", "Driftwood", "Salt Reef", "Cannon Cay", "Rumrunner's Rest", "Skull Shoals", "Powder Key",
                "Tidewrack", "Cutlass Bay", "Barnacle Bluff", "Crow's Nest", "Dead Man's Drop", "Brimstone Wharf",
                "Kraken's Reach", "Jolly Landing", "Mutineer's Cove"]

def pirateTown(pBarb, pPlot, name, size, buildings, garrison, culture):
	"Found one barbarian city with its buildings and defenders. Returns True if the city was founded."
	x = pPlot.getX()
	y = pPlot.getY()
	pCity = pBarb.initCity(x, y)
	if pCity is None or pCity.isNone():
		aoaLog("pirates: the game would not found %s at %d,%d" % (name, x, y))
		return False
	try:
		pCity.setName(name, False)
	except:
		pass
	try:
		pCity.setPopulation(size)
	except:
		pass
	for b in buildings:
		eB = iid(b)
		if eB != -1:
			try:
				pCity.setNumRealBuilding(eB, 1)
			except:
				pass
	try:
		pCity.setCulture(pBarb.getID(), culture, True)
	except:
		pass
	made = 0
	for (uName, ai, n) in garrison:
		eU = iid(uName)
		if eU == -1:
			aoaLog("pirates: unknown unit type %s for %s" % (uName, name))
			continue
		for k in range(n):
			try:
				pBarb.initUnit(eU, x, y, ai, DirectionTypes.DIRECTION_SOUTH)
				made = made + 1
			except:
				logError("pirate unit " + uName)
	aoaLog("pirates: founded %s at %d,%d (size %d, %d defenders)" % (name, x, y, size, made))
	return True

def pirateShip(pBarb, pPlot, uName="UNIT_TRIREME", ai=None):
	"One early ship (a Trireme or a Galley) in the water beside a pirate city, so the pirates can sail. True if one was made."
	if ai is None:
		ai = UnitAITypes.UNITAI_ATTACK_SEA
	eU = iid(uName)
	if eU == -1:
		return False
	pMap = CyMap()
	for (dx, dy) in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
		q = pMap.plot(pPlot.getX() + dx, pPlot.getY() + dy)
		if q.isNone() or not q.isWater() or q.isLake():
			continue
		try:
			pBarb.initUnit(eU, q.getX(), q.getY(), ai, DirectionTypes.DIRECTION_SOUTH)
			return True
		except:
			logError("pirate ship")
			return False
	return False

_pirateNote = [""]

def spawnPirates():
	"""Once, when a new game starts: the pirate cities marked by the Smugglers' Maw map. Blackwater Hold is the stronghold
	(size 6; Walls, Barracks, Harbor; 5 defenders, 4 on small maps); the island towns are size 2 with two Archers each.
	Each city is founded on its own, so a failure in one cannot stop the others."""
	game = gc.getGame()
	if game.isOption(GameOptionTypes.GAMEOPTION_NO_BARBARIANS):
		return
	pMap = CyMap()
	capital = None
	towns = []
	for i in range(pMap.numPlots()):
		p = pMap.plotByIndex(i)
		sd = p.getScriptData()
		if sd and sd[:len(PIRATE_TAG)] == PIRATE_TAG:
			if sd[len(PIRATE_TAG):] == "C":
				capital = p
			else:
				towns.append(p)
	if capital is None and not towns:
		return
	wanted = len(towns)
	if capital is not None:
		wanted = wanted + 1
	aoaLog("pirates: the map marks %d pirate cities (%s capital, %d towns)" % (wanted, capital is not None, len(towns)))
	founded = 0
	holdAt = None
	townAt = []
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	DEF = UnitAITypes.UNITAI_CITY_DEFENSE
	if capital is not None:
		spear = 3
		if pMap.getGridWidth() < 58:
			spear = 2
		try:
			if pirateTown(pBarb, capital, "Blackwater Hold", 6, ("BUILDING_WALLS", "BUILDING_BARRACKS", "BUILDING_HARBOR"),
			              (("UNIT_SPEARMAN", DEF, spear), ("UNIT_ARCHER", DEF, 1), ("UNIT_HORSE_ARCHER", UnitAITypes.UNITAI_CITY_COUNTER, 1)), 60):
				founded = founded + 1
				holdAt = (capital.getX(), capital.getY())
		except:
			logError("pirate capital")
			aoaLog("pirates: error founding Blackwater Hold, see the on-screen error text")
	names = PIRATE_NAMES[:]
	i = len(names) - 1
	while i > 0:
		j = game.getSorenRandNum(i + 1, "AoA pirate names")
		names[i], names[j] = names[j], names[i]
		i = i - 1
	for k in range(len(towns)):
		try:
			if pirateTown(pBarb, towns[k], names[k % len(names)], 2, (), (("UNIT_ARCHER", DEF, 2),), 20):
				founded = founded + 1
				townAt.append((towns[k].getX(), towns[k].getY()))
		except:
			logError("pirate town")
			aoaLog("pirates: error founding the town at %d,%d" % (towns[k].getX(), towns[k].getY()))
	# ships so the pirates can sail: one for Blackwater Hold if it is on the coast, and one for every coastal pirate town
	ships = 0
	try:
		if capital is not None and pirateShip(pBarb, capital, "UNIT_CARAVEL", UnitAITypes.UNITAI_EXPLORE_SEA):
			ships = ships + 1
		order = towns[:]
		i = len(order) - 1
		while i > 0:
			j = game.getSorenRandNum(i + 1, "AoA pirate ships")
			order[i], order[j] = order[j], order[i]
			i = i - 1
		# every coastal pirate town gets a ship: Caravels (they cross the deep water of the bay and explore), Triremes and Galleys (coast only) in turn
		kinds = (("UNIT_CARAVEL", UnitAITypes.UNITAI_EXPLORE_SEA), ("UNIT_TRIREME", UnitAITypes.UNITAI_ATTACK_SEA), ("UNIT_GALLEY", UnitAITypes.UNITAI_ASSAULT_SEA))
		made = 0
		for k in range(len(order)):
			(uName, ai) = kinds[made % 3]
			if pirateShip(pBarb, order[k], uName, ai):
				made = made + 1
				ships = ships + 1
	except:
		logError("pirate ships")
	aoaLog("pirates: %d ships" % ships)
	try:
		if holdAt is not None:
			st = getState()
			st['phold'] = holdAt
			st['ptowns'] = townAt
			st['pfleet'] = 0      # 1 once Blackwater Hold has been taken: no more pirate ships are sent
			putState(st)
	except:
		logError("pirate fleet state")
	_pirateNote[0] = "pirate cities %d of %d founded" % (founded, wanted)

# ---- 11.1: Ashen Spire (Sundered Realm only) -----------------------------------------------------
# The map marks one tile on the large island. When a new game starts the barbarians found Ashen Spire
# there: Gorvath the Ashborn (never leaves the city), archers inside, foot guards and riders on the
# island around it, and Ashfall close by. Each time the most advanced civilization enters a new era the
# garrison and minions are replaced by that era's units, Gorvath gains 2 strength, one more defender,
# foot guard and rider join (up to 7 / 4 / 4) and the Ashfall spreads one ring wider (up to 3).
# Every 10 turns lost minions come back. The first civilization to take the city gets the Ancient Codex
# (+25% mana income); keeping it lowers the Armageddon counter by 10, razing it raises it by 10.
SPIRE_TAG = "AOA_SPIRE"
CODEX_TECH = "TECH_ANCIENT_CODEX"
CODEX_MANA_PCT = 25
GORVATH = "UNIT_GORVATH"
GORVATH_BASE = 12
SPIRE_RUMOR = ("RUMORS OF A CURSED CITY\n\n"
	"Sailors returning from the far waters speak of a great island where the sky is gray with ash. "
	"On it stands Ashen Spire, a fortress ruled by the warlord Gorvath the Ashborn, whose riders cut down "
	"anyone who lands there. The old tales say the Spire guards knowledge lost since the Elders vanished.\n\n"
	"The sailors disagree about the rest. Some say that freeing the thralls of the Spire would lift a shadow "
	"from the world. Others say that burning it to the ground would only feed the dark.")
SPIRE_TAKEN = ("ASHEN SPIRE HAS FALLEN\n\n"
	"Gorvath the Ashborn is dead. In the deepest vault of his fortress your soldiers find a codex older than "
	"the Elders, its pages written in ember.\n\n"
	"You have gained the Ancient Codex: +25% mana income for the rest of the game.")
SPIRE_KEPT = "The thralls of Ashen Spire are free. The shadow over the world lifts a little: the Armageddon counter falls by 10."
SPIRE_RAZED = "Ashen Spire burns. The dark feeds on its ruin: the Armageddon counter rises by 10."
_codexId = [-2]
_spireUnits = {}

def spireCodex(iTeam):
	"True if this team has the Ancient Codex."
	if _codexId[0] == -2:
		_codexId[0] = iid(CODEX_TECH)
	if _codexId[0] < 0:
		return False
	try:
		return gc.getTeam(iTeam).isHasTech(_codexId[0])
	except:
		return False

def spireEra():
	"The era of the most advanced living civilization."
	e = 0
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isAlive() and not p.isMinorCiv():
			if p.getCurrentEra() > e:
				e = p.getCurrentEra()
	return e

SPIRE_ROLES = {'def': ("UNITCOMBAT_ARCHER", "UNITCOMBAT_GUN"),
               'foot': ("UNITCOMBAT_MELEE", "UNITCOMBAT_GUN"),
               'ride': ("UNITCOMBAT_MOUNTED",)}

def spireUnit(role, era):
	"The strongest ordinary unit of this kind (no unique units, no limited ones) whose technology is in this era or earlier."
	key = (role, era)
	if key in _spireUnits:
		return _spireUnits[key]
	combats = []
	for c in SPIRE_ROLES[role]:
		k = gc.getInfoTypeForString(c)
		if k != -1:
			combats.append(k)
	civ = gc.getCivilizationInfo(gc.getPlayer(gc.getBARBARIAN_PLAYER()).getCivilizationType())
	best = -1
	bestKey = (-1, -1)
	for iClass in range(gc.getNumUnitClassInfos()):
		cl = gc.getUnitClassInfo(iClass)
		if cl.getMaxGlobalInstances() != -1 or cl.getMaxPlayerInstances() != -1 or cl.getMaxTeamInstances() != -1:
			continue
		eU = cl.getDefaultUnitIndex()
		if eU < 0:
			continue
		u = gc.getUnitInfo(eU)
		if u.getUnitCombatType() not in combats or u.getDomainType() != DomainTypes.DOMAIN_LAND:
			continue
		if u.getProductionCost() <= 0 or u.getCombat() <= 0 or u.getPrereqReligion() != -1:
			continue
		eT = u.getPrereqAndTech()
		if eT != -1 and gc.getTechInfo(eT).getEra() > era:
			continue
		k = (u.getCombat(), u.getProductionCost())
		if k > bestKey:
			bestKey = k
			best = eU
	_spireUnits[key] = best
	return best

def spireCounts(era):
	"(defenders, foot guards, riders) for this era."
	return (min(3 + era, 7), min(2 + era, 4), min(2 + era, 4))

def spireIsland(x0, y0):
	"Every land tile joined to the city's tile: the island."
	pMap = CyMap()
	seen = {(x0, y0): 1}
	todo = [(x0, y0)]
	while todo:
		(x, y) = todo.pop()
		for dx in (-1, 0, 1):
			for dy in (-1, 0, 1):
				q = pMap.plot(x + dx, y + dy)
				if q.isNone() or q.isWater():
					continue
				k = (q.getX(), q.getY())
				if k not in seen:
					seen[k] = 1
					todo.append(k)
	return seen.keys()

def spireAlive(ids):
	"The ids in this list that are still barbarian units."
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	out = []
	for i in ids:
		try:
			u = pBarb.getUnit(i)
			if u is not None and not u.isNone() and not u.isDead():
				out.append(i)
		except:
			pass
	return out

def spireKill(ids):
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	for i in ids:
		try:
			u = pBarb.getUnit(i)
			if u is not None and not u.isNone():
				u.kill(False, -1)
		except:
			pass

def spireHold(u):
	"Keep a unit where it is (Gorvath and the foot guards)."
	try:
		u.setImmobileTimer(999)
	except:
		pass

def spireSpots(sp, radius):
	"Free island tiles within radius of the city (not the city itself, no units of other players)."
	(cx, cy) = sp['at']
	isl = sp['islset']
	pMap = CyMap()
	barb = gc.getBARBARIAN_PLAYER()
	out = []
	for dx in range(-radius, radius + 1):
		for dy in range(-radius, radius + 1):
			if dx == 0 and dy == 0:
				continue
			q = pMap.plot(cx + dx, cy + dy)
			if q.isNone() or q.isWater() or q.isPeak() or (q.getX(), q.getY()) not in isl:
				continue
			ok = True
			for k in range(q.getNumUnits()):
				if q.getUnit(k).getOwner() != barb:
					ok = False
					break
			if ok:
				out.append((q.getX(), q.getY()))
	return out

def spireFill(sp, era):
	"Bring the garrison, foot guards and riders up to this era's numbers (lost ones come back)."
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	game = gc.getGame()
	(cx, cy) = sp['at']
	(nDef, nFoot, nRide) = spireCounts(era)
	for (role, n, ai, inside) in (('def', nDef, UnitAITypes.UNITAI_CITY_DEFENSE, True),
	                              ('foot', nFoot, UnitAITypes.UNITAI_DEFENSE, False),
	                              ('ride', nRide, UnitAITypes.UNITAI_ATTACK, False)):
		sp[role] = spireAlive(sp.get(role, []))
		eU = spireUnit(role, era)
		if eU < 0:
			continue
		spots = []
		if not inside:
			spots = spireSpots(sp, 2)
			if not spots:
				continue
		while len(sp[role]) < n:
			if inside:
				(x, y) = (cx, cy)
			else:
				(x, y) = spots[game.getSorenRandNum(len(spots), "AoA spire spot")]
			u = pBarb.initUnit(eU, x, y, ai, DirectionTypes.DIRECTION_SOUTH)
			if u is None or u.isNone():
				break
			if role == 'foot':
				spireHold(u)
			sp[role].append(u.getID())

SPIRE_ASH_PCT = (0, 60, 40, 25)     # 11.2: chance a tile 1 / 2 / 3 steps out is ashen: patches, not a clean square

def spireAsh(st, sp, era):
	"""Patchy Ashfall on the island around the city, reaching one step further each era (1 to 3 tiles out).
	Each era rolls again for the tiles still clear, so the patches thicken over time."""
	r = min(1 + era, 3)
	(cx, cy) = sp['at']
	pMap = CyMap()
	game = gc.getGame()
	iFall = fallout()
	for dx in range(-r, r + 1):
		for dy in range(-r, r + 1):
			d = max(abs(dx), abs(dy))
			if d == 0:
				continue
			q = pMap.plot(cx + dx, cy + dy)
			if q.isNone() or q.isWater() or q.isPeak() or (q.getX(), q.getY()) not in sp['islset']:
				continue
			if q.getFeatureType() != iFall and game.getSorenRandNum(100, "AoA spire ash") < SPIRE_ASH_PCT[d]:
				placeAshfall(st, q)

def spireGorvath(sp, era):
	"Gorvath's strength: 12, plus 2 for each era."
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	try:
		u = pBarb.getUnit(sp.get('gid', -1))
		if u is not None and not u.isNone():
			u.setBaseCombatStr(GORVATH_BASE + 2 * era)
	except:
		logError("spireGorvath")

def spawnSpire():
	"""Once, when a new game starts on the Sundered Realm: found Ashen Spire where the map marked it."""
	game = gc.getGame()
	if game.isOption(GameOptionTypes.GAMEOPTION_NO_BARBARIANS):
		return
	pMap = CyMap()
	at = None
	for i in range(pMap.numPlots()):
		p = pMap.plotByIndex(i)
		if p.getScriptData() == SPIRE_TAG:
			at = p
			break
	if at is None:
		return
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	if not pirateTown(pBarb, at, "Ashen Spire", 5, ("BUILDING_WALLS",), (), 40):
		return
	(x, y) = (at.getX(), at.getY())
	st = getState()
	isl = spireIsland(x, y)
	sp = {'at': (x, y), 'era': spireEra(), 'gid': -1, 'def': [], 'foot': [], 'ride': [], 'done': 0, 'pend': 0,
	      'islset': dict([(k, 1) for k in isl]), 'told': {}}
	eG = iid(GORVATH)
	if eG != -1:
		u = pBarb.initUnit(eG, x, y, UnitAITypes.UNITAI_CITY_DEFENSE, DirectionTypes.DIRECTION_SOUTH)
		if u is not None and not u.isNone():
			sp['gid'] = u.getID()
			spireHold(u)
	spireGorvath(sp, sp['era'])
	spireFill(sp, sp['era'])
	spireAsh(st, sp, sp['era'])
	st['spire'] = sp
	putState(st)
	aoaLog("spire: Ashen Spire founded at %d,%d, island %d tiles, era %d" % (x, y, len(isl), sp['era']))

def spireTurn(iTurn):
	"""Start of every game turn, Sundered Realm only: a new era makes the Spire stronger; every 10 turns lost minions return.
	Costs one look at each civilization's era per turn."""
	st = peekState()
	if not st:
		return
	sp = st.get('spire')
	if not sp or sp.get('done'):
		return
	c = CyMap().plot(sp['at'][0], sp['at'][1]).getPlotCity()
	if c.isNone() or c.getOwner() != gc.getBARBARIAN_PLAYER():
		return
	era = spireEra()
	if era > sp['era']:
		st = getState()
		sp = st['spire']
		sp['era'] = era
		# the old units make way for this era's
		for role in ('def', 'foot', 'ride'):
			spireKill(sp.get(role, []))
			sp[role] = []
		spireGorvath(sp, era)
		spireFill(sp, era)
		spireAsh(st, sp, era)
		putState(st)
		aoaLog("spire: era %d, the Spire grows stronger" % era)
	elif iTurn % 10 == 0:
		st = getState()
		sp = st['spire']
		spireFill(sp, sp['era'])
		putState(st)

def spireRumor(iPlayer):
	"Start of a human's turn: the rumor window the first time the player's civ sees any tile of the island."
	st = peekState()
	if not st:
		return
	sp = st.get('spire')
	if not sp or sp.get('done'):
		return
	iTeam = gc.getPlayer(iPlayer).getTeam()
	if iTeam in sp.get('told', {}):
		return
	pMap = CyMap()
	for (x, y) in sp['islset'].keys():
		if pMap.plot(x, y).isRevealed(iTeam, False):
			st = getState()
			st['spire'].setdefault('told', {})[iTeam] = 1
			putState(st)
			msg(iPlayer, SPIRE_RUMOR, x, y)
			return

def spireTaken(iOld, iNew, pCity):
	"A civilization took Ashen Spire: the Ancient Codex, and the minions scatter."
	if iOld != gc.getBARBARIAN_PLAYER() or iNew == iOld:
		return
	st = getState()
	sp = st.get('spire')
	if not sp or sp.get('done') or (pCity.getX(), pCity.getY()) != tuple(sp['at']):
		return
	sp['done'] = 1
	sp['pend'] = iNew + 1
	for role in ('foot', 'ride'):
		spireKill(sp.get(role, []))
		sp[role] = []
	eT = iid(CODEX_TECH)
	if eT != -1:
		try:
			gc.getTeam(gc.getPlayer(iNew).getTeam()).setHasTech(eT, True, iNew, False, False)
		except:
			logError("spire codex")
	putState(st)
	msg(iNew, SPIRE_TAKEN, pCity.getX(), pCity.getY())
	aoaLog("spire: taken by player %d" % iNew)

def spireKept(iPlayer, pCity):
	"The taker kept Ashen Spire: the counter falls by 10."
	st = getState()
	sp = st.get('spire')
	if not sp or not sp.get('pend') or (pCity.getX(), pCity.getY()) != tuple(sp['at']):
		return
	sp['pend'] = 0
	st['arm'] = max(0, st['arm'] - 10)
	putState(st)
	msg(iPlayer, SPIRE_KEPT, pCity.getX(), pCity.getY())

def spireRazed(pCity, iPlayer, st):
	"""The taker razed Ashen Spire: the counter rises by 10 in all (the usual razing penalty is part of it).
	Uses the caller's state; returns True if this was the Spire."""
	sp = st.get('spire')
	if not sp or not sp.get('pend') or (pCity.getX(), pCity.getY()) != tuple(sp['at']):
		return False
	sp['pend'] = 0
	armRaise(st, iPlayer, 10 - RAZE_PENALTY)
	msg(iPlayer, SPIRE_RAZED, pCity.getX(), pCity.getY())
	return True

WILD_TURTLE_CAP = 100     # top-up never adds a turtle once there is one per this many deep-ocean tiles
WILD_SERPENT_CAP = 200    # same for serpents
_oceanTiles = [-1]

PIRATE_FLEET = (("UNIT_PRIVATEER", UnitAITypes.UNITAI_PIRATE_SEA), ("UNIT_SHIP_OF_THE_LINE", UnitAITypes.UNITAI_ATTACK_SEA),
                ("UNIT_IRONCLAD", UnitAITypes.UNITAI_ATTACK_SEA), ("UNIT_DESTROYER", UnitAITypes.UNITAI_ATTACK_SEA))

def pirateFleet():
	"""Every 10 turns, on Smugglers' Maw: while the pirates still hold Blackwater Hold, send out ONE new pirate ship of the best
	kind any civilization has the technology for (Privateers, then Ships of the Line, Ironclads, Destroyers),
	from a pirate city they still own, as long as the fleet is under its cap. Once Blackwater Hold is taken no more are sent."""
	st = peekState()
	if not st or st.get('pfleet', 1) or not st.get('phold'):
		return
	pMap = CyMap()
	game = gc.getGame()
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	(hx, hy) = st['phold']
	hc = pMap.plot(hx, hy).getPlotCity()
	if hc.isNone() or hc.getOwner() != pBarb.getID():
		st['pfleet'] = 1
		putState(st)
		aoaLog("pirates: Blackwater Hold is taken, no more pirate ships")
		return
	best = -1
	for k in range(len(PIRATE_FLEET)):
		eU = iid(PIRATE_FLEET[k][0])
		if eU == -1:
			continue
		eT = gc.getUnitInfo(eU).getPrereqAndTech()
		if eT == -1:
			continue
		for i in range(gc.getMAX_CIV_PLAYERS()):
			pl = gc.getPlayer(i)
			if pl.isAlive() and not pl.isMinorCiv() and gc.getTeam(pl.getTeam()).isHasTech(eT):
				best = k
				break
	if best < 0:
		return
	cities = [(hx, hy)]
	for (x, y) in st.get('ptowns', []):
		c = pMap.plot(x, y).getPlotCity()
		if not c.isNone() and c.getOwner() == pBarb.getID():
			cities.append((x, y))
	ships = 0
	eT1 = iid("UNIT_WILD_TURTLE")
	eT2 = iid("UNIT_WILD_SERPENT")
	(u, it) = pBarb.firstUnit(False)
	while u:
		ut = u.getUnitType()
		if ut != eT1 and ut != eT2 and gc.getUnitInfo(ut).getDomainType() == DomainTypes.DOMAIN_SEA:
			ships = ships + 1
		(u, it) = pBarb.nextUnit(it, False)
	if ships >= 3 + 2 * len(cities):
		return
	for tries in range(len(cities)):
		(x, y) = cities[game.getSorenRandNum(len(cities), "AoA pirate fleet city")]
		(uName, ai) = PIRATE_FLEET[best]
		if pirateShip(pBarb, pMap.plot(x, y), uName, ai):
			aoaLog("pirates: sent a %s from %d,%d" % (uName, x, y))
			return

def topUpWild():
	"Every 10 turns: add at most ONE wild turtle or serpent, only while below the minimums or the map-size caps."
	pMap = CyMap()
	iOcean = gc.getInfoTypeForString("TERRAIN_OCEAN")
	if _oceanTiles[0] < 0:
		n = 0
		for x in range(pMap.getGridWidth()):
			for y in range(pMap.getGridHeight()):
				p = pMap.plot(x, y)
				if p.isWater() and p.getTerrainType() == iOcean:
					n = n + 1
		_oceanTiles[0] = n
	ocean = _oceanTiles[0]
	eT = iid("UNIT_WILD_TURTLE")
	eS = iid("UNIT_WILD_SERPENT")
	if ocean < 1 or eT == -1 or eS == -1:
		return
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	nT = 0
	nS = 0
	(u, it) = pBarb.firstUnit(False)
	while u:
		t = u.getUnitType()
		if t == eT:
			nT = nT + 1
		elif t == eS:
			nS = nS + 1
		(u, it) = pBarb.nextUnit(it, False)
	capT = max(2, ocean // WILD_TURTLE_CAP)
	capS = max(1, ocean // WILD_SERPENT_CAP)
	want = []
	if nT < 2:
		want.append(eT)
	if nS < 1:
		want.append(eS)
	if not want:
		if nT < capT:
			want.append(eT)
		if nS < capS:
			want.append(eS)
	if not want:
		return
	game = gc.getGame()
	eUnit = want[game.getSorenRandNum(len(want), "AoA wild pick")]
	tries = 0
	while tries < 300:
		tries = tries + 1
		x = game.getSorenRandNum(pMap.getGridWidth(), "AoA wild x")
		y = game.getSorenRandNum(pMap.getGridHeight(), "AoA wild y")
		p = pMap.plot(x, y)
		if not p.isWater() or p.getTerrainType() != iOcean or p.getNumUnits() > 0 or p.isOwned():
			continue
		pBarb.initUnit(eUnit, x, y, UnitAITypes.UNITAI_ANIMAL, DirectionTypes.DIRECTION_SOUTH)
		return

def eagleCarry(iTeam):
	"Farsight Lenses was learned: every Eagle of that team can now carry one land unit. One pass, once."
	eagle = iid(EAGLE_UNIT)
	if eagle == -1:
		return
	for iP in range(gc.getMAX_CIV_PLAYERS()):
		pPlayer = gc.getPlayer(iP)
		if not pPlayer.isAlive() or pPlayer.getTeam() != iTeam:
			continue
		(u, it) = pPlayer.firstUnit(False)
		while u:
			if u.getUnitType() == eagle:
				givePromotion(u, EAGLE_CARRY)
			(u, it) = pPlayer.nextUnit(it, False)

def wellsInRadius(pCity):
	"How many of the city owner's intact Ley Wells lie inside the city's work radius."
	n = 0
	iOwner = pCity.getOwner()
	try:
		for i in range(gc.getNUM_CITY_PLOTS()):
			p = pCity.getCityIndexPlot(i)
			if p.isNone():
				continue
			if p.getOwner() == iOwner and wellIntact(p):
				n = n + 1
	except:
		logError("wellsInRadius")
	return n

def circleCity(pCity, spec):
	"Give a city one hidden Ley Binder (2 hammers) per Ley Well its Binding Circle reaches, and none without a Circle."
	want = 0
	if hasBuilding(pCity, CIRCLE):
		want = wellsInRadius(pCity)
	if pCity.getFreeSpecialistCount(spec) != want:
		pCity.setFreeSpecialistCount(spec, want)

def circleTurn(iPlayer):
	spec = iid(BINDER)
	if spec == -1:
		return
	for c in cityList(iPlayer):
		circleCity(c, spec)

def ritualCooldown(iPlayer):
	"Turns before the same ritual can be cast again: shorter for the owner of The Standing Oath."
	try:
		oath = iid(OATH)
		if oath != -1 and gc.getPlayer(iPlayer).countNumBuildings(oath) > 0:
			return RITUAL_COOLDOWN_OATH
	except:
		pass
	return RITUAL_COOLDOWN

def oathBuilt(pCity, iOwner):
	"""The Standing Oath is finished: the owner's ritual cost creep goes back to nothing (once), and everyone is told.
	The cost of a ritual is its base + a flat extra + a step for every ritual the player has cast, so the count is reset."""
	st = getState()
	rit = st['rituals']
	saved = ritualAdded(st, iOwner)
	rit[iOwner] = 0
	st.setdefault('ritadd', {})[iOwner] = 0
	putState(st)
	x = pCity.getX()
	y = pCity.getY()
	if saved > 0:
		msg(iOwner, "The Standing Oath is raised. Your priests renew every vow, and the mana cost of every ritual falls back to where it began. (Every ritual now costs %d mana less, and can be cast every 3 turns.)" % saved, x, y)
	else:
		msg(iOwner, "The Standing Oath is raised. No ritual's mana cost had risen yet, so there is nothing to forgive, but your priests may now cast every 3 turns.", x, y)
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if i == iOwner or not p.isAlive() or not p.isHuman():
			continue
		who = "A distant realm"
		try:
			if gc.getTeam(p.getTeam()).isHasMet(gc.getPlayer(iOwner).getTeam()):
				who = gc.getPlayer(iOwner).getCivilizationShortDescription(0)
		except:
			pass
		msg(i, "%s has raised the Standing Oath. Its priests can now cast rituals every 3 turns, and the mana cost of its rituals has been reset to the start." % who)

def canBuildScrub(iX, iY, iPlayer):
	"""Used by the game's can-build check: Ash Readers and Ash Priests may scrub Ashfall on neutral land
	too (the game allows it only inside your borders). Elsewhere the game's own rules apply (-1)."""
	try:
		p = CyMap().plot(iX, iY)
		if p.isNone() or p.getOwner() != -1 or p.getFeatureType() != fallout() or fallout() == -1:
			return -1
		if not hasTech(iPlayer, "TECH_PRIESTHOOD"):
			return 0
		return 1
	except:
		return -1

RENEW_MANA = 70

def canBuildRenewal(iX, iY, iPlayer):
	"""11.7: Ashen Renewal (Ash Engineer): Desert or Tundra to Plains inside your own borders, not on an Oasis or
	Floodplains, with 70 mana in hand (spent when the work finishes). Human players only."""
	try:
		pPlayer = gc.getPlayer(iPlayer)
		if not pPlayer.isHuman():
			return 0
		p = CyMap().plot(iX, iY)
		if p.isNone() or p.getOwner() != iPlayer or p.isCity() or p.isWater() or p.isPeak():
			return 0
		if p.getImprovementType() != -1 and p.getImprovementType() != iid("IMPROVEMENT_ASHEN_RENEWAL"):
			return 0
		t = p.getTerrainType()
		if t != iid("TERRAIN_DESERT") and t != iid("TERRAIN_TUNDRA"):
			return 0
		f = p.getFeatureType()
		if f != -1 and f in (iid("FEATURE_OASIS"), iid("FEATURE_FLOOD_PLAINS")):
			return 0
		st = peekState()
		if st is None or st['mana'].get(iPlayer, 0) < RENEW_MANA:
			return 0
		return 1
	except:
		return 0

def renewalDone(iX, iY):
	"Ashen Renewal finished: the tile becomes Plains and 70 mana is spent."
	p = CyMap().plot(iX, iY)
	iOwn = p.getOwner()
	p.setImprovementType(-1)
	if p.getTerrainType() not in (iid("TERRAIN_DESERT"), iid("TERRAIN_TUNDRA")):
		return
	p.setTerrainType(iid("TERRAIN_PLAINS"), True, True)
	if iOwn >= 0:
		st = getState()
		st['mana'][iOwn] = max(0, st['mana'].get(iOwn, 0) - RENEW_MANA)
		putState(st)
		fadeMessage(iOwn, "Ashen Renewal: the land wakes as Plains (%d mana)." % RENEW_MANA, iX, iY)

def canBuildLeyWell(iX, iY, iPlayer):
	"Used by the game's can-build check: a Ley Well may go on any mana node you own (it replaces an improvement already there; routes stay)."
	try:
		st = peekState()
		if st is None:
			return 0
		if (iX, iY) not in st['nodes']:
			return 0
		p = CyMap().plot(iX, iY)
		if p.getOwner() != iPlayer:
			return 0
		if p.isCity():
			return 0
		imp = p.getImprovementType()
		if imp != -1:
			if imp == leyWell():
				return 0
			if gc.getImprovementInfo(imp).isPermanent():
				return 0
		return 1
	except:
		logError("canBuildLeyWell")
		return 0

def manaInfo(iPlayer):
	"Everything the Mana Advisor screen needs to draw itself."
	st = getState()
	pPlayer = gc.getPlayer(iPlayer)
	cities = []
	cityTotal = 0
	for c in cityList(iPlayer):
		parts = cityManaParts(c)
		parts['name'] = c.getName()
		parts['size'] = c.getPopulation()
		cities.append(parts)
		cityTotal = cityTotal + parts['total']
	cities.sort(key=lambda d: (-d['total'], d['name']))
	pMap = CyMap()
	iTeam = pPlayer.getTeam()
	seen = st['seen'].get(iTeam, [])
	nodes = []
	nodeTotal = 0
	other = 0
	idx = 0
	for (x, y) in st['nodes']:
		p = pMap.plot(x, y)
		if p.getOwner() == iPlayer:
			well = (p.getImprovementType() != -1 and p.getImprovementType() == leyWell())
			m = nodeMana(p)
			nodes.append({'x': x, 'y': y, 'well': well, 'mana': m, 'name': SOURCE_TYPES[sourceTypeOf(st, idx)][0]})
			nodeTotal = nodeTotal + m
		elif idx in seen:
			other = other + 1
		idx = idx + 1
	pact = ritualByKey("pact")
	n = st['rituals'].get(iPlayer, 0)
	return {'mana': st['mana'].get(iPlayer, 0), 'cityTotal': cityTotal, 'nodeTotal': nodeTotal,
	        'income': cityTotal + nodeTotal, 'cities': cities, 'nodes': nodes, 'other': other,
	        'pactPrice': ritualPrice(st, iPlayer, pact), 'pactGain': pactGain(st, iPlayer),
	        'pactState': ritualState(st, iPlayer, pact), 'pactTech': techName(pact[3])}

def openManaAdvisor():
	"Open the Mana Advisor screen (button and hotkey both call this)."
	if not hasArcane(gc.getGame().getActivePlayer()):
		return
	try:
		import CvScreensInterface
		CvScreensInterface.showManaAdvisor()
	except:
		logError("openManaAdvisor")

def getDateText():
	"The date shown in the top bar: Elder Age N, or Ember Age N after the Ashfire Rite."
	game = gc.getGame()
	st = peekState()
	ember = -1
	if st is not None:
		ember = st.get('ember', -1)
	if ember >= 0:
		return u"Ember Age %d" % (game.getGameTurn() - ember + 1)
	base = ELDER_START
	if isUnbowed():
		base = base + UNBOWED_YEARS
	elif crossing().isCrossing():
		base = base + crossing().YEARS
	return u"Elder Age %d" % (base + game.getElapsedGameTurns())

# ---------------------------------------------------------------- game speed
def speedInfo():
	"(counter start turn, turns per +1, raid chance factor, raid-free turns, Seal the Veil turns) for the current game speed."
	try:
		cur = gc.getGame().getGameSpeedType()
		for (name, start, every, factor, gap, pause) in SPEEDS:
			if iid(name) == cur:
				return (start, every, factor, gap, pause)
	except:
		pass
	return (20, 3, 1.0, 2, 8)

# ---------------------------------------------------------------- map helpers
def liveCivs():
	"Players that take part in raids and Ashfall: alive, not minor, with at least one city."
	out = []
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if i == gc.getBARBARIAN_PLAYER():
			continue
		if p.isAlive() and (not p.isMinorCiv()) and p.getNumCities() > 0:
			out.append(i)
	return out

def rationalLore(iPlayer):
	"Rational Lore (Scientific Method) gives +5% science in all of a player's cities, added as research each turn."
	pPlayer = gc.getPlayer(iPlayer)
	iTech = iid("TECH_SCIENTIFIC_METHOD")
	if iTech < 0:
		return
	pTeam = gc.getTeam(pPlayer.getTeam())
	if not pTeam.isHasTech(iTech):
		return
	cur = pPlayer.getCurrentResearch()
	if cur < 0:
		return
	total = 0
	for c in cityList(iPlayer):
		total = total + c.getCommerceRate(CommerceTypes.COMMERCE_RESEARCH)
	amount = (total * 5) // 100
	if amount >= 1:
		pTeam.changeResearchProgress(cur, amount, iPlayer)

def cityList(iPlayer):
	p = gc.getPlayer(iPlayer)
	out = []
	(c, it) = p.firstCity(False)
	while c:
		out.append(c)
		(c, it) = p.nextCity(it, False)
	return out

def pick(lst, label):
	return lst[gc.getGame().getSorenRandNum(len(lst), label)]

def raidSize(arm):
	"Raiders in one raid (9.1: one more at every step, 2 to 6)."
	if arm >= 200:
		return 6
	if arm >= 150:
		return 5
	if arm >= 100:
		return 4
	if arm >= 70:
		return 3
	return 2

# 12.8: full civ names, given back at game start (the setup screen shows the short names)
FULL_CIV_NAMES = {
	"CIVILIZATION_ARABIA": u"Sandglass Caliphate",
	"CIVILIZATION_AZTEC": u"Warlocks of Thanalos",
	"CIVILIZATION_BABYLON": u"Dwarves of Irengoth",
	"CIVILIZATION_BYZANTIUM": u"Dominion of Galdanar",
	"CIVILIZATION_CARTHAGE": u"Saltmarch League",
	"CIVILIZATION_CELT": u"Guardians of Sylvalon",
	"CIVILIZATION_CHINA": u"Celestial Jade Dynasty",
	"CIVILIZATION_EGYPT": u"The Life-Lords of Valaria",
	"CIVILIZATION_ENGLAND": u"Kingdom of Ravenmoor",
	"CIVILIZATION_ETHIOPIA": u"Heralds of the End",
	"CIVILIZATION_FRANCE": u"Realm of the Silver Lily",
	"CIVILIZATION_GREECE": u"The Heirs of Ithilar",
	"CIVILIZATION_HOLY_ROMAN": u"The Radiant Concordat",
	"CIVILIZATION_INCA": u"Empire of the Sky Terraces",
	"CIVILIZATION_INDIA": u"The Eshmoril Coven",
	"CIVILIZATION_JAPAN": u"The Sianyun Monks",
	"CIVILIZATION_KHMER": u"The Voidhold",
	"CIVILIZATION_KOREA": u"Kingdom of the Crane Peaks",
	"CIVILIZATION_MALI": u"Empire of the Golden Caravans",
	"CIVILIZATION_MAYA": u"The Gardens of Akalan",
	"CIVILIZATION_MONGOL": u"Grukhar Horde",
	"CIVILIZATION_NATIVE_AMERICA": u"Grundor Shamans",
	"CIVILIZATION_NETHERLANDS": u"Tidewall Provinces",
	"CIVILIZATION_OTTOMAN": u"The Keepers of Ir'shia",
	"CIVILIZATION_PERSIA": u"Isallen Wizards",
	"CIVILIZATION_PORTUGAL": u"League of the Storm Coast",
	"CIVILIZATION_ROME": u"Dominion of the Iron Laurel",
	"CIVILIZATION_RUSSIA": u"Frostmarch Tsardom",
	"CIVILIZATION_SPAIN": u"Elves of Naldora",
	"CIVILIZATION_SUMERIA": u"City-States of the Clay Crown",
	"CIVILIZATION_VIKING": u"Pirates of the Ebeccan Sea",
	"CIVILIZATION_ZULU": u"Thunderspear Kingdom",
}

def fullCivNames():
	"12.8: game start: the setup screen lists the short names, so every player gets its full name back here."
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if not p.isAlive():
			continue
		try:
			full = FULL_CIV_NAMES.get(gc.getCivilizationInfo(p.getCivilizationType()).getType())
			if full is None:
				continue
			short = p.getCivilizationShortDescription(0)
			if p.getCivilizationDescription(0) != short:
				continue      # a scenario gave this player a name of its own
			p.setCivName(full, short, p.getCivilizationAdjective(0))
		except:
			logError("fullCivNames")

def civName(iPlayer):
	try:
		return gc.getPlayer(iPlayer).getCivilizationDescription(0)
	except:
		return "a distant realm"

def knownName(iHuman, iOther):
	"The other civ's name if the human has met them, otherwise a vague description."
	try:
		myTeam = gc.getTeam(gc.getPlayer(iHuman).getTeam())
		if myTeam.isHasMet(gc.getPlayer(iOther).getTeam()):
			return civName(iOther)
	except:
		pass
	return "a distant realm"

# ---------------------------------------------------------------- rituals
# (key, name, price, required tech or None, description)
# Order here is the order on the Ritual Advisor page (left column, then right column).
PACT_NET = 40              # Dark Pact always gives this much more mana than its current price (9.1; was 30)
# 9.1: every ritual's starting price is 10% higher, rounded to the nearest 5. The price in RITUALS is the Quick one;
# RITUAL_START_SLOW holds the starting price on Normal, Epic and Marathon (it used to be the Quick price + 20).
# What every cast adds to every price (RITUAL_COST_STEP and the others) is unchanged.
RITUAL_START_SLOW = {"pact": 45, "healing": 55, "fervor": 65, "tithe": 65, "veilward": 75, "insight": 90, "cleansing": 90,
                     "warding": 100, "gate": 110, "heroes": 155, "rekindle": 185, "seal": 240}
REKINDLE_SHRINE = "BUILDING_HINDU_SHRINE"   # the Hall of Heroes: its owner pays 25% less for the Rekindling
RITUALS = [
	("pact",      "Dark Pact",        20,  "TECH_POLYTHEISM",   "Gives you 40 mana more than it costs, but raises the Armageddon counter by 10."),
	("healing",   "Healing Rain",     35,  None,                "Repairs 40 damage on every one of your units."),
	("fervor",    "Battle Fervor",    45,  "TECH_BRONZE_WORKING", "Gives +2 experience to every unit that can fight."),
	("tithe",     "Golden Tithe",     45,  "TECH_CURRENCY",     "Crowns equal to 20 plus half the current turn number."),
	("veilward",  "Ward of the Veil", 55,  "TECH_PRIESTHOOD",   "Lowers the Armageddon counter by 5."),
	("insight",   "Arcane Insight",   65,  "TECH_MYSTICISM",    "Research progress worth 20 percent of your current tech (at least 10)."),
	("cleansing", "Cleansing Rain",   65,  "TECH_CHEMISTRY",    "Removes all Ashfall inside your borders and brings back the land beneath it."),
	("warding",   "Warding Circle",   75,  "TECH_ALPHABET",     "The next Hellspawn raid against you is turned back before it spawns."),
	("gate",      "Hellspawn Gate",   90,  "TECH_ASTRONOMY",    "Sends a raid at a random rival's city and raises the Armageddon counter by 15."),
	("heroes",    "Call of Heroes",   130, "TECH_LITERATURE",   "A random Great Person appears in your capital."),
	("rekindle",  "Rekindling",       165, "TECH_PHILOSOPHY",   "Brings back a fallen hero, whole, in the city that holds his wonder."),
	("seal",      "Seal the Veil",    220, "TECH_FISSION",      "Lowers the Armageddon counter by 25 and stops all Hellspawn raids for a while. Casting it again adds more turns."),
]
# The Final Rite is cast from the Prophecy Advisor, not the Ritual Advisor.
FINAL_RITE = ("final", "The Final Rite", 5000, None, "Completing either path lets your hero cast the Final Rite on The Wound, which ends the game in a Blessed or an Armageddon victory.")

def isQuick():
	try:
		return gc.getGame().getGameSpeedType() == iid("GAMESPEED_QUICK")
	except:
		return False

RITES_STEP = 5    # 11.13: the Pact of Rites

def ritualAdded(st, iPlayer):
	"What the player's casts so far have added to every ritual price. Each cast adds the step in force when it was cast."
	ra = st.setdefault('ritadd', {})
	if iPlayer not in ra:
		ra[iPlayer] = RITUAL_COST_STEP_SLOW * st['rituals'].get(iPlayer, 0)
	return ra[iPlayer]

def costStep(iPlayer=-1):
	"How much every ritual cast adds to the price of every ritual (5 for a player in the Pact of Rites)."
	if iPlayer != -1 and hasCivic(iPlayer, "CIVIC_PACT_RITES"):
		return RITES_STEP
	if isQuick():
		return RITUAL_COST_STEP
	try:
		cur = gc.getGame().getGameSpeedType()
		if cur == iid("GAMESPEED_MARATHON"):
			return RITUAL_COST_STEP_MARATHON
		if cur == iid("GAMESPEED_EPIC"):
			return RITUAL_COST_STEP_EPIC
	except:
		pass
	return RITUAL_COST_STEP_SLOW

def costExtra():
	if isQuick():
		return 0
	return RITUAL_EXTRA_SLOW

def pactGain(st, iPlayer):
	"Dark Pact pays its current price plus PACT_NET, so it always nets the same on every speed."
	return ritualPrice(st, iPlayer, ritualByKey("pact")) + PACT_NET

# The Final Rite costs this much on each game speed (Normal 5000, scaled like production). It is never raised by RITUAL_COST_STEP.
FINAL_COSTS = {"GAMESPEED_QUICK": 3350, "GAMESPEED_NORMAL": 5000, "GAMESPEED_EPIC": 7500, "GAMESPEED_MARATHON": 15000}

def finalCost():
	try:
		cur = gc.getGame().getGameSpeedType()
		for name in FINAL_COSTS.keys():
			if iid(name) == cur:
				return FINAL_COSTS[name]
	except:
		pass
	return 5000

def ritualByKey(key):
	if key == FINAL_RITE[0]:
		return FINAL_RITE
	for r in RITUALS:
		if r[0] == key:
			return r
	return None

def ritualPrice(st, iPlayer, r):
	if r[0] == "final":
		return finalCost()
	start = r[2]
	if not isQuick():
		start = RITUAL_START_SLOW.get(r[0], r[2] + costExtra())
	price = start + ritualAdded(st, iPlayer)
	if r[0] in ("veilward", "seal") and hasTraitName(iPlayer, "TRAIT_RADIANT"):
		price = (price * 3) // 4        # 10.6: Radiant
	if r[0] == "rekindle":
		try:
			if REKINDLE_SHRINE and gc.getPlayer(iPlayer).countNumBuildings(iid(REKINDLE_SHRINE)) > 0:
				price = (price * 3) // 4
		except:
			pass
	return price

def ritualWait(st, iPlayer, key):
	"Turns left before this ritual can be cast again (0 if it is ready)."
	last = st['last'].get(iPlayer, {}).get(key, None)
	if last is None:
		return 0
	return max(0, last + ritualCooldown(iPlayer) - gc.getGame().getGameTurn())

def techName(techType):
	try:
		return gc.getTechInfo(iid(techType)).getDescription()
	except:
		return techType

def hasRitualTech(iPlayer, techType):
	if techType is None:
		return True
	try:
		iTech = iid(techType)
		if iTech < 0:
			return True
		return gc.getTeam(gc.getPlayer(iPlayer).getTeam()).isHasTech(iTech)
	except:
		return True

def ritualState(st, iPlayer, r):
	"'locked' (tech missing), 'unmet' (nothing to do yet), 'wait' (cooling down), 'poor' (not enough mana) or 'ok'."
	if not hasRitualTech(iPlayer, r[3]):
		return 'locked'
	if r[0] == "rekindle" and not fallenHeroes(st, iPlayer):
		return 'unmet'
	if r[0] == "final" and finalOutcome(st, iPlayer) is None:
		return 'unmet'
	if ritualWait(st, iPlayer, r[0]) > 0:
		return 'wait'
	if not hasArcane(iPlayer) or st['mana'].get(iPlayer, 0) < ritualPrice(st, iPlayer, r):
		return 'poor'
	return 'ok'

def applyRitual(st, iPlayer, key):
	"Apply a ritual's effect. Returns (True, text) on success or (False, reason)."
	game = gc.getGame()
	pPlayer = gc.getPlayer(iPlayer)
	pTeam = gc.getTeam(pPlayer.getTeam())

	if key == "insight":
		iTech = pPlayer.getCurrentResearch()
		if iTech < 0:
			return (False, "You are not researching anything right now.")
		amount = max(10, pTeam.getResearchCost(iTech) // 5)
		pTeam.changeResearchProgress(iTech, amount, iPlayer)
		return (True, "Arcane Insight: your sages glimpse forgotten knowledge. (+%d research)" % amount)

	if key == "tithe":
		amount = 20 + game.getGameTurn() // 2
		pPlayer.changeGold(amount)
		return (True, "Golden Tithe: coin pours from the ley lines. (+%d Crowns)" % amount)

	if key == "healing":
		(u, it) = pPlayer.firstUnit(False)
		while u:
			u.setDamage(max(0, u.getDamage() - 40), iPlayer)
			(u, it) = pPlayer.nextUnit(it, False)
		return (True, "Healing Rain: a warm rain mends your armies.")

	if key == "fervor":
		(u, it) = pPlayer.firstUnit(False)
		while u:
			if u.baseCombatStr() > 0:
				u.changeExperience(2, -1, False, False, False)
			(u, it) = pPlayer.nextUnit(it, False)
		return (True, "Battle Fervor: your soldiers are filled with fire. (+2 XP to all fighters)")

	if key == "veilward":
		st['arm'] = max(0, st['arm'] - 5)
		return (True, "Ward of the Veil: the darkness is pushed back. (Armageddon counter -5)")

	if key == "pact":
		gain = pactGain(st, iPlayer)
		st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) + gain
		armRaise(st, iPlayer, 10)
		return (True, "Dark Pact: the old powers grant you mana, and the darkness stirs. (+%d mana, Armageddon counter +10)" % gain)

	if key == "rekindle":
		fallen = fallenHeroes(st, iPlayer)
		if not fallen:
			return (False, "None of your heroes has fallen, or you no longer hold his wonder.")
		if len(fallen) == 1:
			return (True, reviveHero(st, iPlayer, fallen[0]))
		st['evctx'][iPlayer] = {'key': 'rekindle', 'opts': ['evil', 'good'], 'city': -1, 'x': -1, 'y': -1, 'turn': gc.getGame().getGameTurn()}
		if showEventPopup(iPlayer, "The Rekindling", "Two of your champions have fallen, and the flame can call back only one. Whom does it call?", ["The Dread Marshal", "The Ember Prelate"]):
			return (True, "The Rekindling begins. Choose who returns.")
		del st['evctx'][iPlayer]
		return (True, reviveHero(st, iPlayer, fallen[0]))

	if key == "final":
		outcome = finalOutcome(st, iPlayer)
		if outcome is None:
			return (False, "The Final Rite has no power for you yet.")
		declareVictory(iPlayer, outcome)
		return (True, "The Final Rite is spoken.")

	if key == "seal":
		if game.isOption(GameOptionTypes.GAMEOPTION_NO_BARBARIANS):
			return (False, "The Veil is already quiet: Hellspawn are switched off in this game.")
		pause = speedInfo()[4]
		st['arm'] = max(0, st['arm'] - 25)
		st['seal'] = st.get('seal', 0) + pause
		st['missed'] = 0
		return (True, "Seal the Veil: the rift closes and the dark falls still. (Armageddon counter -25, no raids for %d more turns)" % pause)

	if key == "warding":
		if st['ward'].get(iPlayer, 0):
			return (False, "A Warding Circle already protects your lands.")
		st['ward'][iPlayer] = 1
		return (True, "Warding Circle: a ring of light surrounds your lands. The next Hellspawn raid against you will be turned back.")

	if key == "cleansing":
		n = cleanseAshfall(iPlayer, st)
		if n <= 0:
			return (False, "There is no Ashfall inside your borders.")
		return (True, "Cleansing Rain: the ash is washed from your lands and the land beneath returns. (%d Ashfall tiles cleansed)" % n)

	if key == "gate":
		if game.isOption(GameOptionTypes.GAMEOPTION_NO_BARBARIANS):
			return (False, "The Veil will not open: Hellspawn are switched off in this game.")
		rivals = []
		for i in liveCivs():
			if i != iPlayer:
				rivals.append(i)
		if not rivals:
			return (False, "There is no rival realm to send the Hellspawn against.")
		iTarget = pick(rivals, "ffhl gate target")
		res = spawnForPlayer(st, iTarget, raidSize(st['arm']))
		armRaise(st, iPlayer, 15)
		announceGate(res, iTarget, iPlayer)
		if res[0] == 'spawned':
			return (True, "Hellspawn Gate: you tear open the Veil above %s. (Armageddon counter +15)" % res[1])
		if res[0] == 'warded':
			return (True, "Hellspawn Gate: the Veil opens, but a Warding Circle turns the raid back. (Armageddon counter +15)")
		return (True, "Hellspawn Gate: the Veil opens, but the Hellspawn find nowhere to land. (Armageddon counter +15)")

	if key == "heroes":
		pCap = pPlayer.getCapitalCity()
		unitType = pick(HERO_UNITS + ["UNIT_SCIENTIST"], "ffhl hero")
		iUnit = iid(unitType)
		if pCap.isNone() or iUnit == -1:
			return (False, "You have no capital to summon anyone into.")
		u = pPlayer.initUnit(iUnit, pCap.getX(), pCap.getY(),
			UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
		heroName = gc.getUnitInfo(iUnit).getDescription()
		return (True, "Call of Heroes: %s answers your call in %s." % (aOrAn(heroName), pCap.getName()))

	return (False, "Unknown ritual.")

def castRitual(st, iPlayer, key):
	"Pay for and cast a ritual. Returns (ok, text). Used by players and the computer."
	r = ritualByKey(key)
	if r is None:
		return (False, "Unknown ritual.")
	if not hasRitualTech(iPlayer, r[3]):
		return (False, "%s needs the %s technology." % (r[1], techName(r[3])))
	wait = ritualWait(st, iPlayer, key)
	if wait > 0:
		return (False, "%s is not ready yet: %d more turns." % (r[1], wait))
	if key == "final" and finalOutcome(st, iPlayer) is None:
		return (False, "The Final Rite is not within reach yet. A hero must walk all five wells, and the Armageddon counter must be 0 (Blessed) or past 200 (Armageddon).")
	if key == "final" and not heroOnWound(iPlayer, finalOutcome(st, iPlayer)):
		side = 'good'
		if finalOutcome(st, iPlayer) == 'armageddon':
			side = 'evil'
		return (False, "%s must stand on The Wound to cast the Final Rite." % HERO_SIDES[side][2])
	price = ritualPrice(st, iPlayer, r)
	mana = st['mana'].get(iPlayer, 0)
	if mana < price:
		return (False, "Not enough mana: %s costs %d and you have %d." % (r[1], price, mana))
	st['mana'][iPlayer] = mana - price
	ok, text = applyRitual(st, iPlayer, key)
	if not ok:
		st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) + price
		return (False, text)
	ritualAdded(st, iPlayer)
	st['rituals'][iPlayer] = st['rituals'].get(iPlayer, 0) + 1
	# 11.13: each cast adds the step in force when it is cast (5 under the Pact of Rites, 10 otherwise)
	st['ritadd'][iPlayer] = st['ritadd'].get(iPlayer, 0) + costStep(iPlayer)
	if iPlayer not in st['last']:
		st['last'][iPlayer] = {}
	st['last'][iPlayer][key] = gc.getGame().getGameTurn()
	try:
		if gc.getPlayer(iPlayer).isHuman():
			chronRitual(st, iPlayer, key, r[1])
	except:
		logError("chronRitual")
	return (True, text)

def castRandom(st, iPlayer):
	"Computer players cast a random ritual that is unlocked, ready and affordable."
	options = []
	for r in RITUALS:
		if r[0] == "pact" or r[0] == "gate" or r[0] == "final" or r[0] == "veilward" or r[0] == "seal":
			continue    # the computer never moves the Armageddon counter with rituals, and never casts the Final Rite
		if ritualState(st, iPlayer, r) == 'ok':
			options.append(r[0])
	while options:
		key = pick(options, "ffhl ritual")
		ok, text = castRitual(st, iPlayer, key)
		if ok:
			return True
		options.remove(key)
	return False

def ritualInfo(iPlayer):
	"Everything the Ritual Advisor screen needs to draw itself."
	st = getState()
	mana = st['mana'].get(iPlayer, 0)
	rows = []
	for r in RITUALS:
		tech = ""
		if r[3]:
			tech = techName(r[3])
		desc = r[4]
		if r[0] == "pact":
			desc = "Gives you %d mana, but raises the Armageddon counter by 10." % pactGain(st, iPlayer)
		if r[0] == "seal":
			desc = "Lowers the Armageddon counter by 25 and stops all Hellspawn raids for %d turns. Casting it again adds more turns." % speedInfo()[4]
		unmet = "No fallen hero"
		if r[0] == "rekindle":
			for sd in ('evil', 'good'):
				if heroState(st, iPlayer, sd) == 2 and wonderCity(iPlayer, sd) is None:
					unmet = "The wonder is lost"
		rows.append({'key': r[0], 'name': r[1], 'cost': ritualPrice(st, iPlayer, r), 'desc': desc,
		             'state': ritualState(st, iPlayer, r), 'wait': ritualWait(st, iPlayer, r[0]),
		             'tech': tech, 'unmet': unmet})
	return {'mana': mana, 'income': st.get('income', {}).get(iPlayer, 0),
	        'cast': st['rituals'].get(iPlayer, 0), 'step': costStep(iPlayer),
	        'arm': st['arm'], 'rows': rows}

def buyRitual(iPlayer, key):
	"A human player buys a ritual. Returns (ok, text) for the advisor screen."
	try:
		st = getState()
		ok, text = castRitual(st, iPlayer, key)
		if ok:
			putState(st)
			updateHud()
		return (ok, text)
	except:
		logError("buyRitual")
		return (False, "Something went wrong with that ritual. Details are in PythonErr.log.")

def openRitualAdvisor():
	"Open the Ritual Advisor screen (button and hotkey both call this)."
	if not hasArcane(gc.getGame().getActivePlayer()):
		return       # 12.8: no Ritual Advisor before Arcane Lore
	try:
		import CvScreensInterface
		CvScreensInterface.showRitualAdvisor()
	except:
		logError("openRitualAdvisor")

# ---------------------------------------------------------------- Ashfall
def fallout():
	return iid("FEATURE_FALLOUT")

def setFeature(p, iFeature, iVariety=0):
	try:
		if iFeature < 0:
			p.setFeatureType(FeatureTypes.NO_FEATURE, -1)
		else:
			p.setFeatureType(FeatureTypes(iFeature), iVariety)
	except:
		p.setFeatureType(iFeature, iVariety)

def syncMarshal(u):
	"The Dread Marshal's Ashfall bonus is now in his unit settings (+50 percent). This only puts a base strength changed by an older version back to normal."
	try:
		if u.getUnitType() != iid("UNIT_DREAD_MARSHAL"):
			return
		base = gc.getUnitInfo(u.getUnitType()).getCombat()
		if u.baseCombatStr() != base:
			u.setBaseCombatStr(base)
	except:
		logError("syncMarshal")

def syncMarshalOn(p):
	"Kept for the callers; the Ashfall bonus no longer needs any updating."
	return

# 11.13: Ashfall always yields 0 food, 1 hammer and 1 crown whatever lies beneath (Ash Harvest: 0 / 3 / 4 in its owner's
# borders). The feature itself changes nothing; each ash tile carries the difference as an extra yield, kept in st['ashy'].
ASH_YIELD = (0, 1, 1)
ASH_HARVEST_YIELD = (0, 3, 4)
ASH_CIVIC = "CIVIC_ASH_HARVEST"

def _ashApply(x, y, d, iSign):
	g = CyGame()
	for i in range(3):
		if d[i]:
			g.setPlotExtraYield(x, y, YieldTypes(i), iSign * d[i])

def ashSync(st, p, cache=None):
	"Bring one tile's ash yields up to date (or take them away when the ash is gone)."
	key = (p.getX(), p.getY())
	ay = st.setdefault('ashy', {})
	rec = ay.get(key)
	if p.getFeatureType() != fallout():
		if rec:
			_ashApply(key[0], key[1], rec[0], -1)
			del ay[key]
		return
	want = ASH_YIELD
	o = p.getOwner()
	if o != -1:
		h = None
		if cache is not None:
			h = cache.get(o)
		if h is None:
			h = hasCivic(o, ASH_CIVIC)
			if cache is not None:
				cache[o] = h
		if h:
			want = ASH_HARVEST_YIELD
	bonus = cycle().ashBonus(st, key)      # 12.8: the Garden of the World's food and Garden Groves
	if bonus:
		want = (want[0] + bonus, want[1], want[2])
	if rec and rec[1] == want:
		return
	if rec:
		_ashApply(key[0], key[1], rec[0], -1)
	d = []
	for i in range(3):
		d.append(want[i] - p.getYield(YieldTypes(i)))
	_ashApply(key[0], key[1], d, 1)
	ay[key] = (tuple(d), want)

def ashSeed(st):
	"Game start: the ash a map or scenario starts with."
	pMap = CyMap()
	iFall = fallout()
	for i in range(pMap.numPlots()):
		p = pMap.plotByIndex(i)
		if p.getFeatureType() == iFall:
			ashSync(st, p)

def ashPass(st):
	"Once a turn, and only while someone holds Ash Harvest (or a tile still has its yield): follow borders and the civic."
	need = st.get('ashharv', 0)
	if st.get('groves'):
		cycle().groveRefresh(st)      # 12.8: Garden Groves follow their cities
		need = 1
	if not need:
		for i in range(gc.getMAX_CIV_PLAYERS()):
			pl = gc.getPlayer(i)
			if pl.isAlive() and hasCivic(i, ASH_CIVIC):
				need = 1
				break
	if not need:
		return
	pMap = CyMap()
	cache = {}
	ay = st.setdefault('ashy', {})
	for key in ay.keys():
		ashSync(st, pMap.plot(key[0], key[1]), cache)
	harv = 0
	for rec in ay.values():
		if rec[1] == ASH_HARVEST_YIELD:
			harv = 1
			break
	st['ashharv'] = harv

def placeAshfall(st, p):
	"""Put Ashfall on a tile. The improvement on it is destroyed at once (roads stay),
	and the feature that was there (forest, jungle...) is remembered so scrubbing brings it back."""
	iFall = fallout()
	f = p.getFeatureType()
	v = 0
	if f == iFall:
		return
	if f >= 0:
		try:
			v = p.getFeatureVariety()
		except:
			v = 0
	st['ashmem'][(p.getX(), p.getY())] = (f, v)
	st['ashturn'][(p.getX(), p.getY())] = gc.getGame().getGameTurn()
	if p.getImprovementType() != -1 and p.getImprovementType() != iid(cycle().GARDEN_IMP):      # 12.8: the Garden of the World survives the ash
		try:
			p.setImprovementType(ImprovementTypes.NO_IMPROVEMENT)
		except:
			pass
	setFeature(p, iFall)
	try:
		ashSync(st, p)
	except:
		logError("ashSync")
	syncMarshalOn(p)

def ashClear(st, p):
	"12.0: take a tile's ash yields away at once, whether or not the ash is still on it (a worker's scrub tells the mod just before the game removes the ash)."
	key = (p.getX(), p.getY())
	ay = st.setdefault('ashy', {})
	rec = ay.get(key)
	if rec:
		_ashApply(key[0], key[1], rec[0], -1)
		del ay[key]

def restoreAfterAshfall(st, p, bScrub=False):
	"Called when Ashfall has been removed from a tile: bring back the feature that was under it."
	try:
		if bScrub:
			ashClear(st, p)      # 12.0: a worker's scrub; the ash may still be on the tile right now
		else:
			ashSync(st, p)       # 11.13: take its ash yields away first
	except:
		logError("ashSync")
	_restoreAfterAshfall(st, p)
	syncMarshalOn(p)

def _restoreAfterAshfall(st, p):
	key = (p.getX(), p.getY())
	if key not in st['ashmem']:
		return
	(f, v) = st['ashmem'][key]
	del st['ashmem'][key]
	if key in st['ashturn']:
		del st['ashturn'][key]
	if f < 0 or f == fallout():
		return
	if p.getFeatureType() == -1 or p.getFeatureType() == fallout():
		setFeature(p, f, v)
	# the game may still clear the tile after our event runs, so check again next turn
	st['pend'].append((key[0], key[1], f, v))

def checkPending(st):
	"Re-apply a restored feature if the game wiped it right after a scrub finished."
	left = st['pend']
	st['pend'] = []
	pMap = CyMap()
	for (x, y, f, v) in left:
		p = pMap.plot(x, y)
		if (not p.isNone()) and p.getFeatureType() == -1 and p.getImprovementType() == -1:
			setFeature(p, f, v)

# ---- 12.0: computer players pick counter promotions -----------------------------------------------------
# When a computer unit takes an ordinary level-up promotion, it may get a counter promotion instead, aimed at
# what it can see of the human players' units (no counting through the fog): Spellward / Ward Line against mages, Antimage against Aegis,
# Faithbreaker against Paladins and Clerics, Crusader against unholy ones (and Hellspawn raiders in its land),
# Desecrator against holy ones. It wants about 2 counter units per enemy unit of that kind. Nothing runs per
# turn: the counts are made only when a computer unit promotes, at most once a turn per player.
CTR_SWAPPABLE = ("COMBAT1", "COMBAT2", "COMBAT3", "COMBAT4", "COMBAT5", "COMBAT6", "COVER", "SHOCK", "PINCH",
	"FORMATION", "CHARGE", "AMBUSH", "AMPHIBIOUS", "MARCH", "BLITZ", "COMMANDO", "MEDIC1", "MEDIC2", "MEDIC3",
	"GUERILLA1", "GUERILLA2", "GUERILLA3", "WOODSMAN1", "WOODSMAN2", "WOODSMAN3", "CITY_RAIDER1", "CITY_RAIDER2",
	"CITY_RAIDER3", "CITY_GARRISON1", "CITY_GARRISON2", "CITY_GARRISON3", "DRILL1", "DRILL2", "DRILL3", "DRILL4",
	"BARRAGE1", "BARRAGE2", "BARRAGE3", "ACCURACY", "FLANKING1", "FLANKING2", "SENTRY", "MOBILITY", "TACTICS", "MORALE")
CTR_PER_ENEMY = 2
CTR_MAGES = ("UNIT_AOA_APPRENTICE", "UNIT_AOA_ADEPT", "UNIT_AOA_ARCHMAGE", "UNIT_AOA_NECROMANCER", "UNIT_AOA_LICH",
             "UNIT_AOA_ORC_SHAMAN", "UNIT_AOA_CHIEF_SHAMAN", "UNIT_AOA_GRAND_SHAMAN",
             "UNIT_AOA_MASTER_WIZARD", "UNIT_AOA_FLESH_CRAFTER", "UNIT_AOA_LIFE_LORD")
MAGE_LOW = ("UNIT_AOA_APPRENTICE", "UNIT_AOA_ADEPT", "UNIT_AOA_NECROMANCER", "UNIT_AOA_ORC_SHAMAN", "UNIT_AOA_CHIEF_SHAMAN")
MAGE_HIGH = ("UNIT_AOA_ARCHMAGE", "UNIT_AOA_LICH", "UNIT_AOA_GRAND_SHAMAN")
_ctrSwap = {}
_ctrCache = {}

def _ctrIds():
	if not _ctrSwap:
		for n in CTR_SWAPPABLE:
			e = iid("PROMOTION_" + n)
			if e != -1:
				_ctrSwap[e] = 1
		for n in ("AOA_SPELLWARD", "WARD_LINE", "ANTIMAGE1", "ANTIMAGE2", "FAITHBREAKER1", "FAITHBREAKER2", "CRUSADER", "DESECRATOR"):
			_ctrSwap[n] = iid("PROMOTION_" + n)
		for n in ("AEGIS", "RELIGIOUS", "PALADIN", "PALADIN_HOLY", "PALADIN_UNHOLY", "RELIGIOUS_HOLY", "RELIGIOUS_UNHOLY", "HELLSPAWN"):
			_ctrSwap["C_" + n] = iid("UNITCOMBAT_" + n)
	return _ctrSwap

def _ctrKind(u, ids):
	"What a unit is, for counters: 'mage', 'aegis', 'holy', 'unholy', 'faith' (neither) or None."
	try:
		if gc.getUnitInfo(u.getUnitType()).getType() in CTR_MAGES:
			return 'mage'
		c = u.getUnitCombatType()
		if c == -1 or not u.canFight():
			return None
		if c == ids["C_AEGIS"]:
			return 'aegis'
		if c in (ids["C_PALADIN_HOLY"], ids["C_RELIGIOUS_HOLY"]):
			return 'holy'
		if c in (ids["C_PALADIN_UNHOLY"], ids["C_RELIGIOUS_UNHOLY"]):
			return 'unholy'
		if c in (ids["C_PALADIN"], ids["C_RELIGIOUS"]):
			return 'faith'
	except:
		pass
	return None

def _ctrCounts(iPlayer, ids):
	"Once a turn per computer player: the human units it must answer, and its own counter units."
	iTurn = gc.getGame().getGameTurn()
	c = _ctrCache.get(iPlayer)
	if c is not None and c['turn'] == iTurn:
		return c
	enemy = {'mage': 0, 'aegis': 0, 'holy': 0, 'unholy': 0, 'faith': 0, 'raid': 0}
	iTeam = gc.getPlayer(iPlayer).getTeam()
	pTeam = gc.getTeam(iTeam)
	for i in range(gc.getMAX_CIV_PLAYERS()):
		pl = gc.getPlayer(i)
		if not pl.isAlive() or not pl.isHuman() or pl.getTeam() == iTeam or not pTeam.isHasMet(pl.getTeam()):
			continue
		(u, it) = pl.firstUnit(False)
		while u:
			k = _ctrKind(u, ids)
			if k and u.plot().isVisible(iTeam, False):      # only units it can see right now, no counting through the fog
				enemy[k] = enemy[k] + 1
			(u, it) = pl.nextUnit(it, False)
	# Hellspawn raiders standing in this player's land
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	(u, it) = pBarb.firstUnit(False)
	while u:
		try:
			if u.getUnitCombatType() == ids["C_HELLSPAWN"] and u.plot().getOwner() == iPlayer and u.plot().isVisible(iTeam, False):
				enemy['raid'] = enemy['raid'] + 1
		except:
			pass
		(u, it) = pBarb.nextUnit(it, False)
	own = {'ward': 0, 'antimage': 0, 'faithbreaker': 0, 'crusader': 0, 'desecrator': 0, 'aegis': 0, 'wardline': 0}
	(u, it) = gc.getPlayer(iPlayer).firstUnit(False)
	while u:
		if ids["AOA_SPELLWARD"] != -1 and u.isHasPromotion(ids["AOA_SPELLWARD"]):
			own['ward'] = own['ward'] + 1
		if ids["WARD_LINE"] != -1 and u.isHasPromotion(ids["WARD_LINE"]):
			own['ward'] = own['ward'] + 1
			own['wardline'] = own['wardline'] + 1
		if ids["ANTIMAGE1"] != -1 and u.isHasPromotion(ids["ANTIMAGE1"]):
			own['antimage'] = own['antimage'] + 1
		if ids["FAITHBREAKER1"] != -1 and u.isHasPromotion(ids["FAITHBREAKER1"]):
			own['faithbreaker'] = own['faithbreaker'] + 1
		if ids["CRUSADER"] != -1 and u.isHasPromotion(ids["CRUSADER"]):
			own['crusader'] = own['crusader'] + 1
		if ids["DESECRATOR"] != -1 and u.isHasPromotion(ids["DESECRATOR"]):
			own['desecrator'] = own['desecrator'] + 1
		if u.getUnitCombatType() == ids["C_AEGIS"]:
			own['aegis'] = own['aegis'] + 1
		(u, it) = gc.getPlayer(iPlayer).nextUnit(it, False)
	c = {'turn': iTurn, 'enemy': enemy, 'own': own}
	_ctrCache[iPlayer] = c
	return c

def _ctrCan(u, e):
	if e == -1 or u.isHasPromotion(e):
		return False
	try:
		return u.canAcquirePromotion(e)
	except:
		return False

def aiCounterPromotion(u, ePicked):
	"12.0: a computer unit just took ePicked; swap it for a counter promotion if its side is short of one."
	pPlayer = gc.getPlayer(u.getOwner())
	if pPlayer.isHuman() or pPlayer.isBarbarian():
		return
	ids = _ctrIds()
	if ePicked not in _ctrSwap:
		return
	c = _ctrCounts(u.getOwner(), ids)
	en = c['enemy']
	own = c['own']
	opts = []      # (how far short, own key, promotion choices for this unit)
	need = CTR_PER_ENEMY * en['mage'] - own['ward']
	if need > 0:
		ch = []
		if gc.getUnitInfo(u.getUnitType()).getType() in CTR_MAGES:
			ch.append(ids["AOA_SPELLWARD"])
		elif u.getUnitCombatType() == ids["C_AEGIS"] and own['wardline'] * 3 < own['aegis']:
			ch.append(ids["WARD_LINE"])
		opts.append((need, 'ward', ch))
	need = CTR_PER_ENEMY * en['aegis'] - own['antimage']
	if need > 0:
		opts.append((need, 'antimage', [ids["ANTIMAGE1"], ids["ANTIMAGE2"]]))
	need = CTR_PER_ENEMY * (en['holy'] + en['unholy'] + en['faith']) - own['faithbreaker']
	if need > 0:
		opts.append((need, 'faithbreaker', [ids["FAITHBREAKER1"], ids["FAITHBREAKER2"]]))
	need = CTR_PER_ENEMY * (en['unholy'] + en['raid']) - own['crusader']
	if need > 0:
		opts.append((need, 'crusader', [ids["CRUSADER"]]))
	need = CTR_PER_ENEMY * en['holy'] - own['desecrator']
	if need > 0:
		opts.append((need, 'desecrator', [ids["DESECRATOR"]]))
	if not opts:
		return
	opts.sort(lambda a, b: cmp(b[0], a[0]))
	for (n, key, ch) in opts:
		for e in ch:
			if _ctrCan(u, e):
				u.setHasPromotion(ePicked, False)
				if _ctrCan(u, e):
					u.setHasPromotion(e, True)
					own[key] = own[key] + 1
					if e == ids["WARD_LINE"]:
						own['wardline'] = own['wardline'] + 1
					return
				u.setHasPromotion(ePicked, True)

# ---- 12.0: The Wound ------------------------------------------------------------------------------------
# A land tile with the Maelstrom art, ringed by Ashfall. The Final Rite is cast there by the path's hero.
# Units on it may go mad (50%, the 8 tiles around 10%) at the start of their owner's turn; Unbroken Mind protects.
# Computer units without Unbroken Mind are turned back when they step into it. No city within 2 tiles.
WOUND_IMP = "IMPROVEMENT_AOA_WOUND"
UNBROKEN = "PROMOTION_AOA_UNBROKEN_MIND"
WOUND_MAD_CENTER = 50
WOUND_MAD_RING = 10
_wound = [-2]           # cached (x, y) of The Wound, None if this game has none, -2 not read yet

def woundAt():
	if _wound[0] == -2:
		w = None
		try:
			st = peekState()
			if st:
				w = st.get('wound')
		except:
			pass
		_wound[0] = w
	return _wound[0]

def inWound(x, y):
	w = woundAt()
	return w is not None and abs(x - w[0]) <= 1 and abs(y - w[1]) <= 1

def nearWound(x, y, r):
	w = woundAt()
	return w is not None and abs(x - w[0]) <= r and abs(y - w[1]) <= r

def woundWanted():
	"The Wound goes on every map where the Final Rite can win: not in the Unbowed or Ashen Crossing scenarios."
	if isUnbowed() or crossing().isCrossing():
		return False
	game = gc.getGame()
	e = iid("VICTORY_FINAL_RITE")      # 12.8: one victory for all three paths
	return e != -1 and game.isVictoryValid(e)

def spawnWound():
	"Once, at the start of a new game: put The Wound on flat land of the biggest landmass, as far from every start as possible."
	_wound[0] = None
	if not woundWanted():
		return
	eImp = iid(WOUND_IMP)
	if eImp == -1:
		return
	pMap = CyMap()
	st = getState()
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
	try:
		iArea = pMap.findBiggestArea(False).getID()
	except:
		iArea = -1
	W = pMap.getGridWidth()
	H = pMap.getGridHeight()
	best = None
	bestScore = -1
	for i in range(pMap.numPlots()):
		p = pMap.plotByIndex(i)
		x = p.getX()
		y = p.getY()
		if p.isWater() or p.isPeak() or p.isHills() or p.isCity() or p.getBonusType(-1) != -1 or (x, y) in nodes:
			continue
		if p.getImprovementType() != -1 or (iArea != -1 and p.getArea() != iArea):
			continue
		if not pMap.isWrapX() and (x < 2 or x > W - 3):
			continue
		if not pMap.isWrapY() and (y < 2 or y > H - 3):
			continue
		d = 9999
		for (sx, sy) in starts:
			dd = plotDistance(x, y, sx, sy)
			if dd < d:
				d = dd
		if d < 5:
			continue
		land = 0
		for dx in (-1, 0, 1):
			for dy in (-1, 0, 1):
				q = pMap.plot(x + dx, y + dy)
				if not q.isNone() and not q.isWater():
					land = land + 1
		score = d * 10 + land
		if score > bestScore:
			bestScore = score
			best = p
	if best is None:
		aoaLog("wound: no place found")
		return
	(x, y) = (best.getX(), best.getY())
	if best.getFeatureType() != -1:
		best.setFeatureType(FeatureTypes.NO_FEATURE, -1)
	best.setImprovementType(eImp)
	for dx in (-1, 0, 1):
		for dy in (-1, 0, 1):
			if dx == 0 and dy == 0:
				continue
			q = pMap.plot(x + dx, y + dy)
			if q.isNone() or q.isWater() or q.isPeak() or q.isCity():
				continue
			if q.getFeatureType() != fallout():
				placeAshfall(st, q)
	st['wound'] = (x, y)
	putState(st)
	_wound[0] = (x, y)
	aoaLog("wound: placed at %d,%d" % (x, y))

def heroOnWound(iPlayer, outcome):
	"True if this game has no Wound, or the hero of the finished path stands on it."
	w = woundAt()
	if w is None:
		return True
	side = 'good'
	if outcome == 'armageddon':
		side = 'evil'
	eHero = iid(HERO_SIDES[side][0])
	p = CyMap().plot(w[0], w[1])
	for i in range(p.getNumUnits()):
		u = p.getUnit(i)
		if u.getOwner() == iPlayer and u.getUnitType() == eHero:
			return True
	return False

def woundMadness(iPlayer):
	"Start of a player's turn: each of its units on The Wound (50%) or the 8 tiles around it (10%) may go mad."
	w = woundAt()
	if w is None or iPlayer == gc.getBARBARIAN_PLAYER():
		return
	pMap = CyMap()
	game = gc.getGame()
	eUM = iid(UNBROKEN)
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	for dx in (-1, 0, 1):
		for dy in (-1, 0, 1):
			q = pMap.plot(w[0] + dx, w[1] + dy)
			if q.isNone():
				continue
			us = []
			for i in range(q.getNumUnits()):
				u = q.getUnit(i)
				if u.getOwner() == iPlayer and not (eUM != -1 and u.isHasPromotion(eUM)):
					us.append(u)
			pct = WOUND_MAD_RING
			if dx == 0 and dy == 0:
				pct = WOUND_MAD_CENTER
			for u in us:
				if game.getSorenRandNum(100, "AoA wound madness") >= pct:
					continue
				name = u.getName()
				nu = pBarb.initUnit(u.getUnitType(), q.getX(), q.getY(), UnitAITypes.UNITAI_ATTACK, DirectionTypes.DIRECTION_SOUTH)
				if nu is None or nu.isNone():
					continue
				nu.convert(u)
				try:
					if q.getNumUnits() > 1:
						nu.jumpToNearestValidPlot()
				except:
					pass
				if gc.getPlayer(iPlayer).isHuman():
					fadeMessage(iPlayer, u"Your %s went mad at The Wound and turned barbarian." % name, q.getX(), q.getY())

def woundTurnBack(pPlot, pUnit, pOldPlot):
	"A computer unit without Unbroken Mind that steps into The Wound or the tiles around it is sent back and stops."
	if pOldPlot is None or pOldPlot.isNone():
		return
	if not inWound(pPlot.getX(), pPlot.getY()) or inWound(pOldPlot.getX(), pOldPlot.getY()):
		return
	pl = gc.getPlayer(pUnit.getOwner())
	if pl.isHuman() or pl.isBarbarian():
		return
	eUM = iid(UNBROKEN)
	if eUM != -1 and pUnit.isHasPromotion(eUM):
		return
	pUnit.setXY(pOldPlot.getX(), pOldPlot.getY(), False, True, False)
	pUnit.finishMoves()

def cleanseAshfall(iPlayer, st=None):
	"Remove every Ashfall tile inside a player's borders and restore the land. Returns how many were removed."
	iFall = fallout()
	if iFall < 0:
		return 0
	own = (st is None)
	if own:
		st = getState()
	pMap = CyMap()
	n = 0
	for x in range(pMap.getGridWidth()):
		for y in range(pMap.getGridHeight()):
			p = pMap.plot(x, y)
			if p.getOwner() == iPlayer and p.getFeatureType() == iFall:
				setFeature(p, -1)
				restoreAfterAshfall(st, p)
				n = n + 1
	if own:
		putState(st)
	return n

def doAshfall(st):
	"Each time the counter passes a new step (20, 28, 36...), every civ gets one Ashfall tile."
	if st['arm'] < ASHFALL_FIRST:
		return
	top = ASHFALL_FIRST + ((st['arm'] - ASHFALL_FIRST) // ASHFALL_EVERY) * ASHFALL_EVERY
	done = st['ashmax']
	if top <= done:
		return
	iFall = fallout()
	if iFall < 0:
		st['ashmax'] = top
		return
	first = done < ASHFALL_FIRST
	civs = liveCivs()
	cand = {}
	for i in civs:
		cand[i] = []
	pMap = CyMap()
	for x in range(pMap.getGridWidth()):
		for y in range(pMap.getGridHeight()):
			p = pMap.plot(x, y)
			o = p.getOwner()
			if o in cand and (not p.isWater()) and (not p.isPeak()) and (not p.isCity()) and p.getFeatureType() != iFall:
				cand[o].append((x, y))
	level = done + ASHFALL_EVERY
	while level <= top:
		for i in civs:
			lst = cand[i]
			if not lst:
				continue
			idx = gc.getGame().getSorenRandNum(len(lst), "ffhl ashfall")
			(x, y) = lst.pop(idx)
			p = pMap.plot(x, y)
			placeAshfall(st, p)
		level = level + ASHFALL_EVERY
	st['ashmax'] = top
	if first:
		msgAllHumans("Ashfall begins to fall across the realms. The land is turning to ash.")

# ---------------------------------------------------------------- the creeping wastes
# Once Ashfall has begun (counter 20+), ash also gathers on land no one owns: one tile every
# few turns, growing out of the wild ash already there, so it spreads as blighted wastes.
WASTES_EVERY = {"GAMESPEED_QUICK": 7, "GAMESPEED_NORMAL": 10, "GAMESPEED_EPIC": 15, "GAMESPEED_MARATHON": 30}

def wastesEvery():
	try:
		cur = gc.getGame().getGameSpeedType()
		for name in WASTES_EVERY.keys():
			if iid(name) == cur:
				return WASTES_EVERY[name]
	except:
		pass
	return 10

def creepWastes(st, iTurn):
	if st['arm'] < ASHFALL_FIRST:
		return
	last = st.get('wastes', -1)
	if last >= 0 and iTurn - last < wastesEvery():
		return
	if last < 0:
		st['wastes'] = iTurn      # the clock starts when Ashfall begins; the first tile comes a full wait later
		return
	st['wastes'] = iTurn
	iFall = fallout()
	if iFall < 0:
		return
	pMap = CyMap()
	w = pMap.getGridWidth()
	h = pMap.getGridHeight()
	nodes = {}
	for (x, y) in st['nodes']:
		nodes[(x, y)] = 1
	wild = []
	open_ = []
	for x in range(w):
		for y in range(h):
			p = pMap.plot(x, y)
			if p.getOwner() != -1 or p.isWater():
				continue
			if p.getFeatureType() == iFall:
				wild.append((x, y))
			elif (not p.isPeak()) and (not p.isCity()) and p.getImprovementType() == -1 and (x, y) not in nodes:
				open_.append((x, y))
	if not open_:
		return
	# grow out of the wild ash already there, where it can
	edge = []
	if wild:
		ok = {}
		for c in open_:
			ok[c] = 1
		seen = {}
		for (x, y) in wild:
			for dx in (-1, 0, 1):
				for dy in (-1, 0, 1):
					c = (x + dx, y + dy)
					if c in ok and c not in seen:
						seen[c] = 1
						edge.append(c)
	pool = edge
	if not pool:
		pool = open_
	(x, y) = pool[gc.getGame().getSorenRandNum(len(pool), "ffhl wastes")]
	placeAshfall(st, pMap.plot(x, y))

# ---------------------------------------------------------------- Hellspawn raids
# ---------------------------------------------------------------- Hellspawn warbands
def unitPower(u):
	try:
		s = u.baseCombatStr()
		if s <= 0:
			return 0.0
		return s * (100 - u.getDamage()) / 100.0
	except:
		return 0.0

def cityDefense(city):
	"Rough defensive power of a city: its defenders' strength with the city and terrain bonuses."
	try:
		p = city.plot()
		iOwner = city.getOwner()
		total = 0.0
		for i in range(p.getNumUnits()):
			u = p.getUnit(i)
			if u.getOwner() == iOwner:
				total = total + unitPower(u)
		bonus = 0
		try:
			bonus = city.getDefenseModifier(False)
		except:
			pass
		try:
			bonus = bonus + p.defenseModifier(gc.getPlayer(iOwner).getTeam(), False)
		except:
			pass
		return total * (100 + bonus) / 100.0
	except:
		return 0.0

def bandUnits(band):
	"The living units of a warband (and forget the dead ones)."
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	out = []
	alive = []
	for uid in band['units']:
		try:
			u = pBarb.getUnit(uid)
			if u is not None and not u.isNone() and not u.isDead():
				out.append(u)
				alive.append(uid)
		except:
			pass
	band['units'] = alive
	return out

def dist(x1, y1, x2, y2):
	return max(abs(x1 - x2), abs(y1 - y2))

def weakestCityNear(iTarget, cx, cy):
	"(defense, city) of the weakest city of iTarget within reach of a point, or None."
	best = None
	for c in cityList(iTarget):
		if dist(c.getX(), c.getY(), cx, cy) <= BAND_REACH:
			dv = cityDefense(c)
			if best is None or dv < best[0]:
				best = (dv, c)
	return best

def releaseUnit(band, uid):
	"Stop giving orders to a unit: the game's own barbarian AI takes it over."
	if uid in band['units']:
		band['units'].remove(uid)
	if uid in band['track']:
		del band['track'][uid]

def pushMove(u, x, y, attack):
	g = u.getGroup()
	try:
		g.clearMissionQueue()
	except:
		pass
	flags = 0
	if attack:
		try:
			flags = MovementFlags.MOVE_DIRECT_ATTACK
		except:
			flags = 0
	g.pushMission(MissionTypes.MISSION_MOVE_TO, x, y, flags, False, False,
		MissionAITypes.NO_MISSIONAI, CyMap().plot(x, y), u)

def pillageable(u, p):
	"Can this unit pillage something on this tile? (The tile itself cannot say whether it is already pillaged.)"
	try:
		return bool(u.canPillage(p))
	except:
		return True

def ringCells(cx, cy, d):
	"The tiles exactly d steps from (cx, cy)."
	if d == 0:
		return [(cx, cy)]
	out = []
	for dx in range(-d, d + 1):
		out.append((cx + dx, cy - d))
		out.append((cx + dx, cy + d))
	for dy in range(-d + 1, d):
		out.append((cx - d, cy + dy))
		out.append((cx + d, cy + dy))
	return out

def nearestImproved(u, iTarget, radius, memo=None):
	"""Closest improved, not yet pillaged tile of iTarget's land near a unit. Searches ring by ring
	and stops at the first ring with a target; raiders on the same tile share one search (memo)."""
	ux = u.getX()
	uy = u.getY()
	key = (ux, uy, u.getUnitType())
	if memo is not None and key in memo:
		return memo[key]
	pMap = CyMap()
	best = None
	for d in range(0, radius + 1):
		for (x, y) in ringCells(ux, uy, d):
			if not pMap.isPlot(x, y):
				continue
			p = pMap.plot(x, y)
			if p.getOwner() != iTarget or p.getImprovementType() == -1 or p.isCity() or p.isWater():
				continue
			if not pillageable(u, p):
				continue
			best = (d, x, y)
			break
		if best is not None:
			break
	if memo is not None:
		memo[key] = best
	return best

def orderBand(band, memo=None):
	"Give every unit of a warband its orders for this turn."
	iTarget = band['target']
	for u in bandUnits(band):
		uid = u.getID()
		track = band['track'].get(uid, [999, 0])
		if band['mode'] == 'assault' and band['goal'] is not None:
			(gx, gy) = band['goal']
			d = dist(u.getX(), u.getY(), gx, gy)
			if d < track[0]:
				track = [d, 0]
			else:
				track = [track[0], track[1] + 1]
			band['track'][uid] = track
			if track[1] >= BAND_STUCK_TURNS:
				releaseUnit(band, uid)
				continue
			pushMove(u, gx, gy, True)
		else:
			p = u.plot()
			try:
				if p.getOwner() == iTarget and (not p.isCity()) and p.getImprovementType() != -1 and u.canPillage(p):
					g = u.getGroup()
					try:
						g.clearMissionQueue()
					except:
						pass
					g.pushMission(MissionTypes.MISSION_PILLAGE, -1, -1, 0, False, False,
						MissionAITypes.NO_MISSIONAI, p, u)
					band['track'][uid] = [999, 0]
					continue
			except:
				pass
			goal = nearestImproved(u, iTarget, 10, memo)
			if goal is None:
				track = [track[0], track[1] + 1]
				band['track'][uid] = track
				if track[1] >= BAND_STUCK_TURNS:
					releaseUnit(band, uid)
				continue
			d = goal[0]
			if d < track[0]:
				track = [d, 0]
			else:
				track = [track[0], track[1] + 1]
			band['track'][uid] = track
			if track[1] >= BAND_STUCK_TURNS:
				releaseUnit(band, uid)
				continue
			pushMove(u, goal[1], goal[2], False)

def bandsTurn(st):
	"""At the start of the Hellspawn turn: every warband pillages if the Hellspawn near a civ are
	weaker than its weakest nearby city, and assaults a city once they are strong enough.
	A warband that has started an assault stays committed."""
	keep = []
	for b in st['bands']:
		if bandUnits(b):
			keep.append(b)
	st['bands'] = keep
	groups = {}
	for b in keep:
		if b['target'] not in groups:
			groups[b['target']] = []
		groups[b['target']].append(b)
	for t in groups.keys():
		bs = groups[t]
		allUnits = []
		for b in bs:
			allUnits = allUnits + bandUnits(b)
		if not allUnits:
			continue
		power = 0.0
		sx = 0
		sy = 0
		for u in allUnits:
			power = power + unitPower(u)
			sx = sx + u.getX()
			sy = sy + u.getY()
		cx = sx // len(allUnits)
		cy = sy // len(allUnits)
		weak = weakestCityNear(t, cx, cy)
		strong = False
		goal = None
		if weak is not None:
			goal = (weak[1].getX(), weak[1].getY())
			if power >= STRONG_RATIO * weak[0]:
				strong = True
		for b in bs:
			if b['mode'] == 'assault':
				if goal is not None:
					b['goal'] = goal
				else:
					b['mode'] = 'pillage'
					b['goal'] = None
			elif strong:
				b['mode'] = 'assault'
				b['goal'] = goal
		memo = {}
		for b in bs:
			orderBand(b, memo)

def registerBand(st, iTarget, unitIds):
	st['bands'].append({'target': iTarget, 'units': unitIds, 'mode': 'pillage', 'goal': None, 'track': {}})

def findSpotNear(cx, cy, minD, maxD):
	game = gc.getGame()
	pMap = CyMap()
	span = maxD * 2 + 1
	for i in range(40):
		x = cx + game.getSorenRandNum(span, "ffhl raid x") - maxD
		y = cy + game.getSorenRandNum(span, "ffhl raid y") - maxD
		if not pMap.isPlot(x, y):
			continue
		if max(abs(x - cx), abs(y - cy)) < minD:
			continue
		p = pMap.plot(x, y)
		if p.isNone() or p.isWater() or p.isPeak() or p.isCity() or p.isUnit():
			continue
		return (x, y)
	return None

def findRaidSpot(city):
	return findSpotNear(city.getX(), city.getY(), 3, 4)

def spawnForPlayer(st, iTarget, count):
	"""Send a raid at one player. Returns ('spawned', cityName, x, y, count), ('warded',) or ('none',).
	A Warding Circle cancels the raid and is used up. The raiders form a warband that the mod directs."""
	if st['ward'].get(iTarget, 0):
		st['ward'][iTarget] = 0
		msg(iTarget, "Your Warding Circle flares and holds. The Hellspawn raid is turned back.")
		return ('warded',)
	cities = cityList(iTarget)
	if not cities:
		return ('none',)
	city = pick(cities, "ffhl raid city")
	spot = findRaidSpot(city)
	if spot is None:
		return ('none',)
	pT = gc.getPlayer(iTarget)
	iUnit = iid(RAID_UNITS[min(pT.getCurrentEra(), len(RAID_UNITS) - 1)])
	if iUnit == -1:
		return ('none',)
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	ids = []
	for i in range(count):
		u = pBarb.initUnit(iUnit, spot[0], spot[1],
			UnitAITypes.UNITAI_ATTACK, DirectionTypes.DIRECTION_SOUTH)
		try:
			u.setName("Hellspawn")
		except:
			pass
		weakenRaid(u, iTarget)
		ids.append(u.getID())
	try:
		registerBand(st, iTarget, ids)
	except:
		logError("registerBand")
	return ('spawned', city.getName(), spot[0], spot[1], count)

def announceGate(res, iTarget, iCaster):
	"Messages for a Hellspawn Gate raid: the target hears it directly, other players hear a rumor."
	for h in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(h)
		if not (p.isAlive() and p.isHuman()) or h == iCaster:
			continue
		if h == iTarget:
			if res[0] == 'spawned':
				chronLog(h, "raid", res[1], str(res[4]))
				msg(h, "Hellspawn raiders have crossed the Veil near %s! %d of them are marching on your lands. Defend your people!" % (res[1], res[4]), res[2], res[3])
		elif res[0] == 'spawned':
			msg(h, "A dark rumor reaches you: Hellspawn have crossed the Veil and fallen upon the lands of %s." % knownName(h, iTarget))

def raidEvent(st):
	"One natural raid event. The number of targets depends on the Armageddon stage."
	arm = st['arm']
	size = raidSize(arm)
	civs = liveCivs()
	if not civs:
		return
	if arm >= 200:
		targets = civs[:]
	else:
		need = 1
		if arm >= 150:
			need = 2
		need = min(need, len(civs))
		fresh = []
		for i in civs:
			if i not in st['lastTargets']:
				fresh.append(i)
		targets = []
		while len(targets) < need and fresh:
			c = pick(fresh, "ffhl raid pick")
			fresh.remove(c)
			targets.append(c)
		if len(targets) < need:
			rest = []
			for i in civs:
				if i not in targets:
					rest.append(i)
			while len(targets) < need and rest:
				c = pick(rest, "ffhl raid fill")
				rest.remove(c)
				targets.append(c)
	results = {}
	for t in targets:
		results[t] = spawnForPlayer(st, t, size)
	st['lastTargets'] = targets[:]
	spawned = []
	for t in targets:
		if results[t][0] == 'spawned':
			spawned.append(t)
	for h in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(h)
		if not (p.isAlive() and p.isHuman()):
			continue
		if h in results:
			res = results[h]
			if res[0] == 'spawned':
				chronLog(h, "raid", res[1], str(res[4]), st)
				if arm >= 200:
					msg(h, "THE LAST HOUR! Hellspawn fall upon every realm at once. %d raiders have appeared near %s. No one is spared!" % (res[4], res[1]), res[2], res[3])
				elif arm >= 150:
					msg(h, "The Veil is tearing! Hellspawn strike two realms at once, and yours is one of them. %d raiders have appeared near %s!" % (res[4], res[1]), res[2], res[3])
				else:
					msg(h, "Hellspawn raiders have crossed the Veil near %s! %d of them are marching on your lands. Defend your people!" % (res[1], res[4]), res[2], res[3])
			continue
		if arm >= 200:
			msg(h, "THE LAST HOUR! Hellspawn fall upon every realm at once.")
		elif arm >= 150 and len(spawned) >= 2:
			msg(h, "Dark rumors reach you: Hellspawn have fallen upon two realms at once, %s and %s." % (knownName(h, spawned[0]), knownName(h, spawned[1])))
		elif len(spawned) >= 1:
			msg(h, "A dark rumor reaches you: Hellspawn have crossed the Veil and fallen upon the lands of %s." % knownName(h, spawned[0]))

def raidChance(arm, factor, missed):
	"Chance in percent for this turn's raid roll."
	base = min(RAID_CAP_PERCENT, arm / 4.0) * factor
	bonus = RAID_BONUS_PERCENT * factor * missed
	return min(100.0, base + bonus)

def armageddonTurn(iTurn):
	"Everything the Armageddon counter does at the start of a game turn."
	st = getState()
	(start, every, factor, gap, pause) = speedInfo()
	checkPending(st)
	processTimers(st)
	# natural rise: +1 every 'every' turns, counted with a fraction so 2.7 or 6.7 turns work
	if iTurn == start:
		st['armfrac'] = st['armfrac'] + 1.0
	elif iTurn > start:
		st['armfrac'] = st['armfrac'] + devotionRate() / every
	while st['armfrac'] >= 0.999:
		st['armfrac'] = st['armfrac'] - 1.0
		st['arm'] = st['arm'] + 1
	arm = st['arm']
	try:
		band = faithBand(arm)
		if st['faithband'] != band:
			st['faithband'] = band
			faithSyncAll(st)
	except:
		logError("faithBand")
	try:
		veilBandTurn(st)       # 11.17: Elder Academy and Veil Keeper follow the counter
	except:
		logError("veilBand")
	# stage messages: each stage is announced once, even if the counter later drops and rises again
	reached = 0
	for t in ARM_THRESHOLDS:
		if arm >= t:
			reached = reached + 1
	while st['stage'] < reached:
		st['stage'] = st['stage'] + 1
		msgAllHumans(ARM_MESSAGES[st['stage'] - 1])
		chronAll("armstage", str(st['stage']), "", st)
	doAshfall(st)
	try:
		ashPass(st)
	except:
		logError("ashPass")
	creepWastes(st, iTurn)
	# raid roll
	# a turn of raid-free time is used up first by the gap after a raid, then by Seal the Veil
	blocked = False
	if st['gap'] > 0:
		st['gap'] = st['gap'] - 1
		blocked = True
	elif st.get('seal', 0) > 0:
		st['seal'] = st['seal'] - 1
		blocked = True
	if arm >= RAID_FIRST_COUNTER and (not blocked) and not gc.getGame().isOption(GameOptionTypes.GAMEOPTION_NO_BARBARIANS):
		chance = raidChance(arm, factor, st['missed'])
		if gc.getGame().getSorenRandNum(1000, "ffhl raid roll") < int(chance * 10):
			raidEvent(st)
			st['missed'] = 0
			st['gap'] = gap
		else:
			st['missed'] = st['missed'] + 1
	putState(st)

# ---------------------------------------------------------------- events
# Events are shown to human players only. Whispers at a Mana Source is the key event: it can fire
# on any turn while a source of a type that has not whispered yet is yours. Every other event
# happens at most once per game.
def addTimer(st, iPlayer, cityId, amount, turns):
	"A temporary happiness change in one city (negative = unhappy). Reverted by processTimers."
	try:
		c = gc.getPlayer(iPlayer).getCity(cityId)
		c.changeExtraHappiness(amount)
		st['timers'].append((iPlayer, cityId, amount, gc.getGame().getGameTurn() + turns))
	except:
		logError("addTimer")

def processTimers(st):
	now = gc.getGame().getGameTurn()
	left = []
	for t in st['timers']:
		(iPlayer, cityId, amount, endTurn) = t
		if endTurn <= now:
			try:
				c = gc.getPlayer(iPlayer).getCity(cityId)
				if c is not None and not c.isNone():
					c.changeExtraHappiness(-amount)
			except:
				pass
		else:
			left.append(t)
	st['timers'] = left

def spendGold(iPlayer, amount):
	p = gc.getPlayer(iPlayer)
	if p.getGold() < amount:
		return False
	p.changeGold(-amount)
	return True

def freeUnit(iPlayer, unitType, x, y):
	iUnit = iid(unitType)
	if iUnit == -1:
		return None
	return gc.getPlayer(iPlayer).initUnit(iUnit, x, y, UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)

def hasAnyBuilding(c, names):
	for n in names:
		if hasBuilding(c, n):
			return True
	return False

TEMPLES = ["BUILDING_%s_TEMPLE" % r for r in ("BUDDHIST", "CHRISTIAN", "CONFUCIAN", "HINDU", "ISLAMIC", "JEWISH", "TAOIST")]
MONASTERIES = ["BUILDING_%s_MONASTERY" % r for r in ("BUDDHIST", "CHRISTIAN", "CONFUCIAN", "HINDU", "ISLAMIC", "JEWISH", "TAOIST")]

WALL = "BUILDING_GREAT_WALL"
WALL_RAID_FACTOR = 0.8   # a Hellspawn raid against the owner of the Great Wall appears this much weaker

def weakenRaid(u, iTarget):
	"Hellspawn raiding the owner of the Great Wall (the Dragonspine Wall) come 20 percent weaker (+25 percent for the owner)."
	try:
		w = iid(WALL)
		if w == -1 or gc.getPlayer(iTarget).countNumBuildings(w) <= 0:
			return
		now = u.baseCombatStr()
		want = int(now * WALL_RAID_FACTOR + 0.5)
		if want < 1:
			want = 1
		if want < now:
			u.setBaseCombatStr(want)
	except:
		logError("weakenRaid")

def spawnRift(st, iPlayer, x, y, count):
	"A small Hellspawn party appears near a point (used by events). Returns True if it spawned."
	spot = findSpotNear(x, y, 3, 4)
	if spot is None:
		return False
	iUnit = iid(RAID_UNITS[min(gc.getPlayer(iPlayer).getCurrentEra(), len(RAID_UNITS) - 1)])
	if iUnit == -1:
		return False
	pBarb = gc.getPlayer(gc.getBARBARIAN_PLAYER())
	ids = []
	for i in range(count):
		u = pBarb.initUnit(iUnit, spot[0], spot[1], UnitAITypes.UNITAI_ATTACK, DirectionTypes.DIRECTION_SOUTH)
		try:
			u.setName("Hellspawn")
		except:
			pass
		weakenRaid(u, iPlayer)
		ids.append(u.getID())
	registerBand(st, iPlayer, ids)
	return True

def ashTilesNear(iPlayer, x, y, radius):
	iFall = fallout()
	out = []
	pMap = CyMap()
	for dx in range(-radius, radius + 1):
		for dy in range(-radius, radius + 1):
			if dx == 0 and dy == 0:
				continue
			if not pMap.isPlot(x + dx, y + dy):
				continue
			p = pMap.plot(x + dx, y + dy)
			if p.isWater() or p.isPeak() or p.isCity() or p.getFeatureType() == iFall:
				continue
			if p.getOwner() == iPlayer:
				out.append(p)
	return out

# ---- the events: eligibility returns a context dictionary (or None); each has its text and choices
def cityOf(iPlayer, cityId):
	try:
		c = gc.getPlayer(iPlayer).getCity(cityId)
		if c is not None and not c.isNone():
			return c
	except:
		pass
	return None

def isHolyCityOf(c, r):
	"True if city c is the holy city of religion r."
	try:
		return c.isHolyCityByType(r)
	except:
		pass
	try:
		hc = gc.getGame().getHolyCity(r)
		return (not hc.isNone()) and hc.getOwner() == c.getOwner() and hc.getID() == c.getID()
	except:
		return False

def eligSchism(st, iPlayer):
	p = gc.getPlayer(iPlayer)
	state = p.getStateReligion()
	if state < 0:
		return None
	present = []
	for c in cityList(iPlayer):
		for r in range(gc.getNumReligionInfos()):
			if c.isHasReligion(r) and r not in present:
				present.append(r)
	if len(present) < 2:
		return None
	homes = []
	for c in cityList(iPlayer):
		if c.isHasReligion(state) and not isHolyCityOf(c, state):
			homes.append(c)
	if not homes:
		return None
	c = pick(homes, "ffhl schism city")
	return {'city': c.getID(), 'x': c.getX(), 'y': c.getY()}

def eligHero(st, iPlayer):
	p = gc.getPlayer(iPlayer)
	if p.getCurrentEra() < 1 or p.getGold() < 100:
		return None
	cities = cityList(iPlayer)
	if not cities:
		return None
	c = pick(cities, "ffhl hero city")
	return {'city': c.getID(), 'x': c.getX(), 'y': c.getY()}

def eligStarfall(st, iPlayer):
	p = gc.getPlayer(iPlayer)
	if p.getCurrentEra() < 1:
		return None
	cities = cityList(iPlayer)
	if not cities:
		return None
	c = pick(cities, "ffhl starfall city")
	return {'city': c.getID(), 'x': c.getX(), 'y': c.getY()}

def eligDead(st, iPlayer):
	homes = []
	for c in cityList(iPlayer):
		if hasAnyBuilding(c, TEMPLES):
			homes.append(c)
	if not homes:
		return None
	c = pick(homes, "ffhl dead city")
	return {'city': c.getID(), 'x': c.getX(), 'y': c.getY()}

def eligChoir(st, iPlayer):
	homes = []
	for c in cityList(iPlayer):
		if hasAnyBuilding(c, MONASTERIES):
			homes.append(c)
	if not homes:
		return None
	c = pick(homes, "ffhl choir city")
	return {'city': c.getID(), 'x': c.getX(), 'y': c.getY()}

def eligBargain(st, iPlayer):
	iFall = fallout()
	if iFall < 0:
		return None
	now = gc.getGame().getGameTurn()
	pMap = CyMap()
	best = None
	for key in st['ashturn'].keys():
		(x, y) = key
		age = now - st['ashturn'][key]
		if age < ASH_BARGAIN_AGE:
			continue
		p = pMap.plot(x, y)
		if p.getOwner() != iPlayer or p.getFeatureType() != iFall:
			continue
		if best is None or age > best[0]:
			best = (age, x, y)
	if best is None:
		return None
	nearest = None
	for c in cityList(iPlayer):
		d = dist(c.getX(), c.getY(), best[1], best[2])
		if nearest is None or d < nearest[0]:
			nearest = (d, c)
	if nearest is None:
		return None
	c = nearest[1]
	return {'city': c.getID(), 'x': best[1], 'y': best[2]}


# ---- 11.6: more one-time events
FAITH_EV_MANA = 60
FAITH_EV_CROWNS = 120
VEIL_SEAL_MANA = 60
VEIL_DRAW_MANA = 60
VEIL_AT = 120            # The Veil Thins can only happen once the Armageddon counter reaches this
TOMB_TURN = 20
BEAST_TURN = 30
BATTLE_TURNS = 5         # Echoes of the Old War: a battle in or next to your lands within this many turns
EV_FAITHS = {"RELIGION_JUDAISM": ("FLAME", "JEWISH"), "RELIGION_CHRISTIANITY": ("DAWN", "CHRISTIAN"),
             "RELIGION_ISLAM": ("HOLLOW", "ISLAMIC"), "RELIGION_HINDUISM": ("WHEEL", "HINDU"),
             "RELIGION_BUDDHISM": ("WELL", "BUDDHIST"), "RELIGION_CONFUCIANISM": ("SCROLL", "CONFUCIAN"),
             "RELIGION_TAOISM": ("TIDE", "TAOIST")}

def ownsUnit(iPlayer, typeName):
	t = iid(typeName)
	if t == -1:
		return False
	(u, it) = gc.getPlayer(iPlayer).firstUnit(False)
	while u:
		if u.getUnitType() == t:
			return True
		(u, it) = gc.getPlayer(iPlayer).nextUnit(it, False)
	return False

def paladinMaxed(iPlayer, faithKey):
	if not faithKey:
		return True
	t = iid("UNIT_AOA_PALADIN_" + faithKey)
	if t == -1:
		return True
	try:
		return gc.getPlayer(iPlayer).isUnitClassMaxedOut(gc.getUnitInfo(t).getUnitClassType(), 0)
	except:
		return False

def eligFaith(rel):
	"An event for one faith: it is your State religion and you have a city with its temple (its holy city if you own it)."
	def f(st, iPlayer):
		r = iid(rel)
		if r == -1 or gc.getPlayer(iPlayer).getStateReligion() != r:
			return None
		(key, pre) = EV_FAITHS[rel]
		b = iid("BUILDING_%s_TEMPLE" % pre)
		homes = []
		for c in cityList(iPlayer):
			if b != -1 and c.getNumRealBuilding(b) > 0:
				if isHolyCityOf(c, r):
					return {'city': c.getID(), 'x': c.getX(), 'y': c.getY(), 'faith': key, 'pre': pre}
				homes.append(c)
		if not homes:
			return None
		c = pick(homes, "ffhl faith event city")
		return {'city': c.getID(), 'x': c.getX(), 'y': c.getY(), 'faith': key, 'pre': pre}
	return f

def eligTomb(st, iPlayer):
	if gc.getGame().getGameTurn() < TOMB_TURN:
		return None
	cities = cityList(iPlayer)
	if not cities:
		return None
	c = pick(cities, "ffhl tomb city")
	return {'city': c.getID(), 'x': c.getX(), 'y': c.getY()}

def eligVeil(st, iPlayer):
	if st['arm'] < VEIL_AT:
		return None
	cities = cityList(iPlayer)
	if not cities:
		return None
	iFall = fallout()
	best = None
	if iFall != -1:
		for c in cities:
			for (dx, dy) in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1), (2, 0), (0, 2), (-2, 0), (0, -2)):
				q = CyMap().plot(c.getX() + dx, c.getY() + dy)
				if not q.isNone() and q.getFeatureType() == iFall:
					best = c
					break
			if best is not None:
				break
	if best is None:
		best = pick(cities, "ffhl veil city")
	return {'city': best.getID(), 'x': best.getX(), 'y': best.getY()}

def eligBeast(st, iPlayer):
	if gc.getGame().getGameTurn() < BEAST_TURN:
		return None
	wild = [iid("FEATURE_FOREST"), iid("FEATURE_JUNGLE")]
	homes = []
	for c in cityList(iPlayer):
		n = 0
		for i in range(21):
			q = c.getCityIndexPlot(i)
			if q is not None and not q.isNone() and q.getFeatureType() in wild and q.getFeatureType() != -1:
				n = n + 1
		if n >= 3:
			homes.append(c)
	if not homes:
		return None
	c = pick(homes, "ffhl beast city")
	return {'city': c.getID(), 'x': c.getX(), 'y': c.getY()}

def eligEchoes(st, iPlayer):
	b = st.setdefault('battle', {}).get(iPlayer)
	if b is None or gc.getGame().getGameTurn() - b[0] > BATTLE_TURNS:
		return None
	nearest = None
	for c in cityList(iPlayer):
		d = dist(c.getX(), c.getY(), b[1], b[2])
		if nearest is None or d < nearest[0]:
			nearest = (d, c)
	if nearest is None:
		return None
	c = nearest[1]
	return {'city': c.getID(), 'x': c.getX(), 'y': c.getY()}

def noteBattle(pLoser):
	"A unit died in combat: remember it for every human player whose lands are on or next to that tile (Echoes of the Old War)."
	try:
		p = pLoser.plot()
		owners = []
		for dx in (-1, 0, 1):
			for dy in (-1, 0, 1):
				q = CyMap().plot(p.getX() + dx, p.getY() + dy)
				if q.isNone():
					continue
				o = q.getOwner()
				if o >= 0 and o not in owners and gc.getPlayer(o).isHuman():
					owners.append(o)
		if not owners:
			return
		st = getState()
		bt = st.setdefault('battle', {})
		for o in owners:
			bt[o] = (gc.getGame().getGameTurn(), p.getX(), p.getY())
		putState(st)
	except:
		logError("noteBattle")

def faithChoices(key, free, mana, crowns):
	return [("missionary", "%s (a free Missionary)" % free),
	        ("cleric", "%s (-%d mana, a free Cleric)" % (mana, FAITH_EV_MANA)),
	        ("paladin", "%s (-%d Crowns, a free Paladin)" % (crowns, FAITH_EV_CROWNS))]

# key: (eligibility function, title, body text with [city], [(choice id, button text), ...])
ONE_TIME_EVENTS = [
	("schism", eligSchism, "A Schism",
	 "A preacher in [city] has begun to teach that the old rites have grown corrupt. Half the congregation listens to him. The other half calls him a heretic. The temple steps are crowded, and the crowd is angry.",
	 [("reform", "Back the reformers (a city takes up the other faith, +30 Legacy there, it is unhappy for 5 turns)"),
	  ("crush", "Crush the schism (-75 Crowns, your capital is happier for 10 turns)"),
	  ("split", "Let it split (a city is unhappy for 8 turns)")]),
	("hero", eligHero, "A Wandering Hero",
	 "A battle-scarred stranger arrives at the gates of [city], a sword on his back and no banner above him. He has fought for a dozen lords and trusts none of them. He will sell his blade to whichever realm pays best.",
	 [("hire", "Hire him (-100 Crowns, a veteran unit joins you)"),
	  ("drill", "Have him drill your troops (-40 Crowns, +4 experience to the units in the city)"),
	  ("away", "Send him away (nothing happens)")]),
	("starfall", eligStarfall, "The Starfall",
	 "A streak of white fire crosses the sky and falls beyond the hills near [city]. In the morning, farmers bring word of a crater and a stone that is warm to the touch and hums when the wind rises.",
	 [("claim", "Claim the star-metal (+120 Crowns, 30% chance of a Hellspawn raid)"),
	  ("sanctify", "Sanctify the crater (+40 Legacy in the city)"),
	  ("leave", "Leave it be (nothing happens)")]),
	("dead", eligDead, "The Restless Dead",
	 "At night, the graveyard outside [city] has begun to stand empty. The dead do not walk far. They stand in rows along the old road, faces turned toward the city, as if waiting to be asked something.",
	 [("rest", "Lay them to rest (-60 Crowns, +15 Legacy, the city is happier for 10 turns)"),
	  ("labor", "Press them into labor (two free Builders, the city is unhappy for 8 turns)"),
	  ("ignore", "Leave them be (the city is unhappy for 5 turns)")]),
	("choir", eligChoir, "The Silent Choir",
	 "In the monastery at [city], the monks have stopped speaking, yet each night a low chant rises from the cloister. No one taught it to them, and no two monks remember the same words.",
	 [("join", "Join the chant (-50 Crowns, research worth 20% of your current tech)"),
	  ("silence", "Silence it (the city is happier for 10 turns)"),
	  ("listen", "Listen from afar (+20 Legacy in the city)")]),
	("bargain", eligBargain, "The Ash Bargain",
	 "Ash lies thick on the fields near [city], and nothing will grow in it. An old ash-reader comes before you with grey in her hair and a bargain to offer. The ash can be driven off, she says, but the dark will creep closer for it. Or the dark can be held back, but the ash will spread to make room.",
	 [("drive", "Drive the ash off (Armageddon counter +4)"),
	  ("hold", "Hold the dark back (Armageddon counter -4, more Ashfall)"),
	  ("nothing", "Do nothing (the city is unhappy for 5 turns)")]),
	("faith_flame", eligFaith("RELIGION_JUDAISM"), "The Forge-Fire Falters",
	 "The sacred flame in [city] has burned for a hundred years. Tonight it shrinks to a coal. The smiths swear someone fed it water. The priests swear the fire is hungry for something better than coal, and they are looking at the crowd.",
	 faithChoices("FLAME", "Send a preacher to rekindle the faith elsewhere", "Pour mana into the coals", "Buy the finest ore in the realm")),
	("faith_dawn", eligFaith("RELIGION_CHRISTIANITY"), "The Long Dawn",
	 "For three days the sun has hung on the horizon over [city] and refused to rise. The faithful call it a blessing. The farmers call it a curse. A girl in the square says the light is waiting for someone to prove they deserve it.",
	 faithChoices("DAWN", "Send pilgrims to spread the word", "Answer the light with your own", "Arm a champion to stand in it")),
	("faith_hollow", eligFaith("RELIGION_ISLAM"), "The Black Noon",
	 "At midday the sun over [city] goes black, and nobody screams. The sworn kneel in the streets with their eyes open, drinking in the dark. When the light returns, the shadows in the city no longer match the people who cast them.",
	 faithChoices("HOLLOW", "Let the sworn walk among the other realms", "Drink what the darkness left behind", "Forge a blade in the shadow")),
	("faith_wheel", eligFaith("RELIGION_HINDUISM"), "The Returning Soul",
	 "A child in [city] names every soldier buried outside the walls, and how each one died. She remembers standing beside them at the end, in another life. She says she was sent back to finish the war they lost.",
	 faithChoices("WHEEL", "Let her tell the story in foreign lands", "Wake the rest of her memory", "Give her old soul a new sword")),
	("faith_well", eligFaith("RELIGION_BUDDHISM"), "The Spring Overflows",
	 "The holy spring at [city] floods the temple floor, and the water glows. The Keepers say it has never done this. One of them drank from it and now speaks in two voices. The second voice is giving orders.",
	 faithChoices("WELL", "Carry jars of it to other cities", "Let the second voice teach you", "Temper armor in the water")),
	("faith_scroll", eligFaith("RELIGION_CONFUCIANISM"), "The Lost Codex",
	 "Scribes in [city] find a book of law older than the realm. It names every crime, and every punishment, and the names of those who will commit them. Some of those names are written in your court.",
	 faithChoices("SCROLL", "Send copies abroad", "Read the pages that were sealed", "Appoint someone to enforce it")),
	("faith_tide", eligFaith("RELIGION_TAOISM"), "The Drowned Bell",
	 "Fishermen off [city] hear a temple bell ringing beneath the waves. Every night it rings once more than the night before. The old priests say when it reaches a hundred, the sea will remember what it swallowed.",
	 faithChoices("TIDE", "Let the fishermen spread the tale", "Pour your mana into the waves to echo the rings across the sea", "Send your most faithful champion to dive for it")),
	("tomb", eligTomb, "The Elder's Tomb",
	 "Diggers near [city] break into a sealed vault older than any kingdom. The walls are carved with the Elders' script, and the air inside is warm. At the far end, behind a door with no handle, something is breathing slowly in its sleep.",
	 [("open", "Open the door (a free Elder Artifact in the nearest city that has none, 25% chance of a Hellspawn raid)"),
	  ("reseal", "Reseal the tomb (+30 Legacy in the city)"),
	  ("sell", "Sell the map to a collector (+60 Crowns)")]),
	("veil", eligVeil, "The Veil Thins",
	 "The sky over [city] has turned the color of a bruise. At night the stars are wrong, and people wake up speaking words they never learned. The Veil between the realms is wearing through, and something on the other side is pressing its face against it.",
	 [("seal", "Seal the Veil with rites (-60 mana, Armageddon counter -20)"),
	  ("draw", "Draw power through the tear (+60 mana, Armageddon counter +5)"),
	  ("evacuate", "Evacuate the land (the city is unhappy for 5 turns)")]),
	("beast", eligBeast, "A Beast of Legend",
	 "Hunters near [city] come back pale and empty-handed. They found tracks as wide as a cart and trees stripped bare to twice a man's height. Whatever made them is still out there, and it has started circling the city at night.",
	 [("hunt", "Hunt it down (units in the city get +4 experience, 20% chance one of them dies)"),
	  ("tame", "Tame it (a free tamed Bear, needs a Beastmaster)"),
	  ("driveoff", "Drive it off (nothing happens)")]),
	("echoes", eligEchoes, "Echoes of the Old War",
	 "The ground near [city] gives up its dead. Rain has washed away a hillside and uncovered a forgotten battlefield, the bones still in their ranks, rusted weapons still in their hands. At dusk, the soldiers of [city] swear they hear the old army marching.",
	 [("bury", "Bury the fallen with honor (+30 Legacy in the city)"),
	  ("loot", "Loot the field (+60 Crowns, the city is unhappy for 5 turns)"),
	  ("raise", "Raise the fallen (a free Risen Soldier, Armageddon counter +2)")]),
]

def eventDef(key):
	for e in ONE_TIME_EVENTS:
		if e[0] == key:
			return e
	return None

EVENT_CONTEXT = 7701   # the id this mod's choice windows use with the game's event system

def logNote(text):
	try:
		sys.stderr.write("FfhLite: %s\n" % text)
	except:
		pass

def uni(text):
	if isinstance(text, str) and hasattr(text, "decode"):
		return text.decode("utf-8", "replace")
	return text

def showEventPopup(iPlayer, title, body, labels):
	"""A window with one button per choice. It is built on the game's own popup and event system
	(the same one the stock rename-city window uses), so the click always comes back to eventClicked."""
	# 12.0 multiplayer: the mod runs on every player's computer, so the window opens only on the screen of
	# the player it is for. Every computer still answers True, so the game data stays the same on all of them.
	try:
		if iPlayer != gc.getGame().getActivePlayer():
			return True
	except:
		pass
	try:
		popup = CyPopup(EVENT_CONTEXT, EventContextTypes.EVENTCONTEXT_ALL, True)
		popup.setHeaderString(uni(title), CvUtil.FONT_CENTER_JUSTIFY)
		popup.setBodyString(uni(body), CvUtil.FONT_LEFT_JUSTIFY)
		for l in labels:
			popup.addButton(uni(l))
		popup.launch(False, PopupStates.POPUPSTATE_IMMEDIATE)
		logNote("event window shown (%d choices)" % len(labels))
		return True
	except:
		logError("showEventPopup")
	try:
		info = CyPopupInfo()
		info.setButtonPopupType(ButtonPopupTypes.BUTTONPOPUP_PYTHON)
		info.setText(uni(title + "\n\n" + body))
		info.setData1(iPlayer)
		info.setPythonModule("FfhLite")
		info.setOnClickedPythonCallback("eventClicked")
		for l in labels:
			info.addPythonButton(uni(l), "")
		info.addPopup(iPlayer)
		logNote("event window shown the old way (%d choices)" % len(labels))
		return True
	except:
		logError("showEventPopup2")
		return False

def startOneTimeEvent(st, iPlayer, key, ctx):
	e = eventDef(key)
	cityName = ""
	c = cityOf(iPlayer, ctx['city'])
	if c is not None:
		cityName = c.getName()
	body = e[3].replace("[city]", cityName)
	opts = []
	labels = []
	for (oid, label) in e[4]:
		opts.append(oid)
		labels.append(label)
	# a choice you cannot pay for is not offered
	gold = gc.getPlayer(iPlayer).getGold()
	costs = {"crush": 75, "hire": 100, "drill": 40, "rest": 60, "join": 50, "paladin": FAITH_EV_CROWNS}
	manaCosts = {"cleric": FAITH_EV_MANA, "seal": VEIL_SEAL_MANA}
	myMana = st['mana'].get(iPlayer, 0)
	keepOpts = []
	keepLabels = []
	for i in range(len(opts)):
		if opts[i] in costs and gold < costs[opts[i]]:
			continue
		if opts[i] in manaCosts and myMana < manaCosts[opts[i]]:
			continue
		if opts[i] == "paladin" and paladinMaxed(iPlayer, ctx.get('faith')):
			continue
		if opts[i] == "tame" and not ownsUnit(iPlayer, BEASTMASTER):
			continue
		keepOpts.append(opts[i])
		keepLabels.append(labels[i])
	if key == "choir" and gc.getPlayer(iPlayer).getCurrentResearch() < 0 and "join" in keepOpts:
		i = keepOpts.index("join")
		del keepOpts[i]
		del keepLabels[i]
	ctx['key'] = key
	ctx['opts'] = keepOpts
	ctx['turn'] = gc.getGame().getGameTurn()
	st['evctx'][iPlayer] = ctx
	if showEventPopup(iPlayer, e[2], body, keepLabels):
		return True
	del st['evctx'][iPlayer]
	return False

def startWhispers(st, iPlayer, idx, typeIdx, x, y):
	t = SOURCE_TYPES[typeIdx]
	body = t[2]
	gold = gc.getPlayer(iPlayer).getGold()
	opts = ["listen", "ward"]
	labels = ["Listen (+40 mana, 25% chance of a Hellspawn raid)", "Ward it with rites (+15 mana)"]
	if gold >= 50 and gc.getPlayer(iPlayer).getCurrentResearch() >= 0:
		opts.append("study")
		labels.append("Study it (-50 Crowns, research worth 25% of your current tech, 25% chance of nearby Ashfall)")
	st['evctx'][iPlayer] = {'key': 'whispers', 'opts': opts, 'type': typeIdx, 'x': x, 'y': y, 'city': -1, 'turn': gc.getGame().getGameTurn()}
	if not showEventPopup(iPlayer, "Whispers at the " + t[0], body, labels):
		del st['evctx'][iPlayer]
		return False
	return True

def checkEvents(st, iPlayer):
	"Called at the start of a human player's turn. At most one event per turn."
	if iPlayer in st['evctx']:
		old = st['evctx'][iPlayer]
		if gc.getGame().getGameTurn() - old.get('turn', -99) < EVENT_EXPIRE:
			return
		del st['evctx'][iPlayer]
		logNote("an unanswered event window was forgotten")
	pMap = CyMap()
	now = gc.getGame().getGameTurn()
	if now - st['evlast'].get(iPlayer, -999) < EVENT_GAP:
		return
	# the key event: Whispers at a Mana Source (a kind counts as done once you have answered it)
	done = st['whisper'].get(iPlayer, [])
	for idx in range(len(st['nodes'])):
		(x, y) = st['nodes'][idx]
		t = sourceTypeOf(st, idx)
		if t in done:
			continue
		if pMap.plot(x, y).getOwner() != iPlayer:
			continue
		if gc.getGame().getSorenRandNum(100, "ffhl whispers") < WHISPER_CHANCE:
			if startWhispers(st, iPlayer, idx, t, x, y):
				st['evlast'][iPlayer] = now
			return
	# the one-time events
	finished = st['evdone'].get(iPlayer, [])
	order = []
	for e in ONE_TIME_EVENTS:
		if e[0] not in finished:
			order.append(e)
	while order:
		e = pick(order, "ffhl event")
		order.remove(e)
		if gc.getGame().getSorenRandNum(100, "ffhl event roll") >= EVENT_CHANCE and e[0] != "bargain":
			continue
		try:
			ctx = e[1](st, iPlayer)
		except:
			logError("event check " + str(e[0]))
			ctx = None
		if ctx is None:
			continue
		finished.append(e[0])
		st['evdone'][iPlayer] = finished
		st['evlast'][iPlayer] = now
		startOneTimeEvent(st, iPlayer, e[0], ctx)
		return

def handleEventClick(iButton, iPlayer):
	"A choice was made in one of this mod's event windows."
	st = getState()
	ctx = st['evctx'].get(iPlayer)
	logNote("event click: button %s, player %s, pending %s" % (iButton, iPlayer, ctx is not None))
	if ctx is None:
		return 0
	del st['evctx'][iPlayer]
	opts = ctx['opts']
	if iButton < 0 or iButton >= len(opts):
		putState(st)
		return 0
	if ctx.get('key') == 'whispers':
		done = st['whisper'].get(iPlayer, [])
		if ctx.get('type') not in done:
			done.append(ctx.get('type'))
		st['whisper'][iPlayer] = done
	text = resolveEvent(st, iPlayer, ctx, opts[iButton])
	putState(st)
	if text:
		msg(iPlayer, text, ctx.get('x', -1), ctx.get('y', -1))
	updateHud()
	return 0

def eventClicked(argsList):
	"The old way the game called us back (kept as a fallback)."
	try:
		return handleEventClick(argsList[0], argsList[1])
	except:
		logError("eventClicked")
	return 0

def resolveEvent(st, iPlayer, ctx, opt):
	"Apply a choice. Returns the text shown afterwards."
	game = gc.getGame()
	pPlayer = gc.getPlayer(iPlayer)
	pTeam = gc.getTeam(pPlayer.getTeam())
	key = ctx['key']
	c = cityOf(iPlayer, ctx.get('city', -1))
	x = ctx.get('x', -1)
	y = ctx.get('y', -1)

	if key == "herds":
		return herdsSet(x, y, opt)      # 12.2

	if key == "seed":
		return cycle().resolveSeed(st, iPlayer, ctx, opt)      # 12.8

	if key == "chron1" or key == "chron2":
		return chronResolve(st, iPlayer, ctx, opt, c)

	if key == "throne":
		return throneResolve(st, iPlayer, ctx, opt)

	if key == "master":
		return masterResolve(st, iPlayer, opt)

	if key == "rekindle":
		if opt in fallenHeroes(st, iPlayer):
			reviveHero(st, iPlayer, opt)     # it shows its own window
			return ""
		return "The flame finds no one to call."

	if key == "whispers":
		if opt == "listen":
			st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) + 40
			text = "You let the whispers in. Power floods through you for a moment, then fades, leaving you humming. (+40 mana)"
			if game.getSorenRandNum(100, "ffhl whisper raid") < 25:
				if spawnRift(st, iPlayer, x, y, raidSize(st['arm'])):
					text = text + "\n\nBut something else heard you too. Hellspawn raiders tear through the Veil near the source!"
			return text
		if opt == "ward":
			st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) + 15
			return "You ring the place with sacred marks and take only what the wards allow. (+15 mana)"
		if opt == "study":
			if not spendGold(iPlayer, 50):
				return "You cannot afford the scribes and offerings."
			iTech = pPlayer.getCurrentResearch()
			amount = 20
			if iTech >= 0:
				amount = max(20, pTeam.getResearchCost(iTech) // 4)
				pTeam.changeResearchProgress(iTech, amount, iPlayer)
			text = "You pay for scribes and offerings and set down everything the whispers teach. The knowledge is real, and so is the cost to the land around you. (-50 Crowns, +%d research)" % amount
			if game.getSorenRandNum(100, "ffhl whisper ash") < 25:
				near = ashTilesNear(iPlayer, x, y, 2)
				if near:
					placeAshfall(st, pick(near, "ffhl whisper ash tile"))
					text = text + "\n\nBut the ground near the source has been bled grey by all that listening. Ashfall settles over the nearby land."
			return text
		return ""

	if key == "schism":
		if opt == "reform":
			state = pPlayer.getStateReligion()
			others = []
			for cc in cityList(iPlayer):
				for r in range(gc.getNumReligionInfos()):
					if r != state and cc.isHasReligion(r) and r not in others:
						others.append(r)
			if c is not None and others and state >= 0:
				r2 = pick(others, "ffhl schism faith")
				c.setHasReligion(r2, True, True, True)
				try:
					c.setHasReligion(state, False, False, False)
				except:
					pass
				c.changeCulture(iPlayer, 30, True)
				addTimer(st, iPlayer, c.getID(), -1, 5)
			return "The reformers carry the day. One of your cities takes up the other faith, and the new fervor lifts the people's spirits, though not everyone is pleased. (a city converts, +30 Legacy there, it is unhappy for 5 turns)"
		if opt == "crush":
			if not spendGold(iPlayer, 75):
				return "You cannot afford it."
			cap = pPlayer.getCapitalCity()
			if cap is not None and not cap.isNone():
				addTimer(st, iPlayer, cap.getID(), 1, 10)
			return "Your guards break up the crowds and the preacher is driven out. Order holds, but it costs coin. (-75 Crowns, your capital is happier for 10 turns)"
		if c is not None:
			addTimer(st, iPlayer, c.getID(), -1, 8)
		return "You do nothing and let the faithful settle it among themselves. The feud festers for a long time. (a city is unhappy for 8 turns)"

	if key == "hero":
		if opt == "hire":
			if not spendGold(iPlayer, 100):
				return "You cannot afford his price."
			if c is not None:
				u = freeUnit(iPlayer, "UNIT_SWORDSMAN", c.getX(), c.getY())
				if u is not None:
					for pr in ("PROMOTION_COMBAT1", "PROMOTION_COMBAT2"):
						iPromo = iid(pr)
						if iPromo != -1:
							try:
								u.setHasPromotion(iPromo, True)
							except:
								pass
			return "He swears a short, practical oath. A veteran Bladesworn takes his place among your troops. (-100 Crowns, a veteran unit joins you)"
		if opt == "drill":
			if not spendGold(iPlayer, 40):
				return "You cannot afford his fee."
			if c is not None:
				p = c.plot()
				for i in range(p.getNumUnits()):
					u = p.getUnit(i)
					if u.getOwner() == iPlayer and u.baseCombatStr() > 0:
						u.changeExperience(4, -1, False, False, False)
			return "For a modest fee he teaches your soldiers a few brutal lessons they will not forget. (-40 Crowns, +4 experience to the units in the city)"
		return "He shrugs, nods, and walks on down the road."

	if key == "starfall":
		if opt == "claim":
			pPlayer.changeGold(120)
			text = "Your smiths strip the crater of every shard that will come away. The stone's cold light dims as they work. (+120 Crowns)"
			if game.getSorenRandNum(100, "ffhl starfall rift") < 30:
				if spawnRift(st, iPlayer, x, y, raidSize(st['arm'])):
					text = text + "\n\nBut the thin place in the sky is still open. Hellspawn raiders cross the Veil near the city!"
			return text
		if opt == "sanctify":
			if c is not None:
				c.changeCulture(iPlayer, 40, True)
			return "Your priests raise a ring of stones and sing over the place until the hum steadies. Pilgrims begin to arrive from far away. (+40 Legacy in the city)"
		return "You post a guard and ask no questions."

	if key == "dead":
		if opt == "rest":
			if not spendGold(iPlayer, 60):
				return "You cannot afford the rites."
			if c is not None:
				addTimer(st, iPlayer, c.getID(), 1, 10)
				c.changeCulture(iPlayer, 15, True)
			return "Your priests spend three nights among the graves with salt and song. The dead lie down at last, and the people sleep easier. (-60 Crowns, +15 Legacy, the city is happier for 10 turns)"
		if opt == "labor":
			if c is not None:
				freeUnit(iPlayer, "UNIT_WORKER", c.getX(), c.getY())
				freeUnit(iPlayer, "UNIT_WORKER", c.getX(), c.getY())
				addTimer(st, iPlayer, c.getID(), -1, 8)
			return "The dead do not tire. They raise walls and dig drains through the night, and the living pretend not to notice. (two free Builders, the city is unhappy for 8 turns)"
		if c is not None:
			addTimer(st, iPlayer, c.getID(), -1, 5)
		return "You bolt the shutters and hope. The nights grow long and quiet. (the city is unhappy for 5 turns)"

	if key == "choir":
		if opt == "join":
			if not spendGold(iPlayer, 50):
				return "You cannot afford the scribes."
			iTech = pPlayer.getCurrentResearch()
			amount = 0
			if iTech >= 0:
				amount = max(10, pTeam.getResearchCost(iTech) // 5)
				pTeam.changeResearchProgress(iTech, amount, iPlayer)
			return "Scribes sit beside the monks and write down what they can. The words are strange, but their meaning is very old. (-50 Crowns, +%d research)" % amount
		if opt == "silence":
			if c is not None:
				addTimer(st, iPlayer, c.getID(), 2, 10)
			return "The abbot orders silence, and the chant fades. The city sleeps better, though the cloister feels emptier. (the city is happier for 10 turns)"
		if c is not None:
			c.changeCulture(iPlayer, 20, True)
		return "You send a few trusted listeners and ask for reports. What they bring back is strange and beautiful. (+20 Legacy in the city)"

	if key == "bargain":
		if opt == "drive":
			p = CyMap().plot(x, y)
			if p.getFeatureType() == fallout():
				setFeature(p, -1)
				restoreAfterAshfall(st, p)
			armRaise(st, iPlayer, 4)
			return "Her rites lift the grey from the land, and green returns at the edges. But the Veil thins a little behind her work. (the Ashfall tile is cleansed, Armageddon counter +4)"
		if opt == "hold":
			st['arm'] = max(0, st['arm'] - 4)
			near = ashTilesNear(iPlayer, x, y, 6)
			for i in range(2):
				if not near:
					break
				p = pick(near, "ffhl bargain tile")
				near.remove(p)
				placeAshfall(st, p)
			return "Her rites press the dark back a little way, and the ash piles up elsewhere to make room for it. (Armageddon counter -4, two more Ashfall tiles appear)"
		if c is not None:
			addTimer(st, iPlayer, c.getID(), -1, 5)
		return "You tell her the realm will manage. The people grumble as the grey drifts through their streets. (the city is unhappy for 5 turns)"

	if key[:6] == "faith_":
		return faithResolve(st, iPlayer, ctx, opt, c)

	if key == "tomb":
		if opt == "open":
			text = tombOpen(st, iPlayer, c)
			if game.getSorenRandNum(100, "ffhl tomb raid") < 25:
				if spawnRift(st, iPlayer, x, y, raidSize(st['arm'])):
					text = text + "\n\nThe thing behind the door was not asleep after all. Hellspawn raiders pour out of the tomb!"
			return text
		if opt == "reseal":
			if c is not None:
				c.changeCulture(iPlayer, 30, True)
			return "You seal the door with lead and prayers and set a guard over it. Pilgrims come to stand outside and listen. (+30 Legacy in the city)"
		pPlayer.changeGold(60)
		return "A collector from a distant court pays well and asks no questions. You hope he never opens it. (+60 Crowns)"

	if key == "veil":
		if opt == "seal":
			if st['mana'].get(iPlayer, 0) < VEIL_SEAL_MANA:
				return "You do not have the mana for the rites."
			st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) - VEIL_SEAL_MANA
			st['arm'] = max(0, st['arm'] - 20)
			return "Your mages pour their power into the sky until it bleeds back to blue. The thing on the other side withdraws. For now. (-60 mana, Armageddon counter -20)"
		if opt == "draw":
			st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) + VEIL_DRAW_MANA
			armRaise(st, iPlayer, 5)
			return "You put your hand to the tear and drink. Power floods in, and something on the other side smiles. (+60 mana, Armageddon counter +5)"
		if c is not None:
			addTimer(st, iPlayer, c.getID(), -1, 5)
		return "You order the land emptied. The people go, but they do not go quietly. (the city is unhappy for 5 turns)"

	if key == "beast":
		if opt == "hunt":
			lost = ""
			if c is not None:
				p = c.plot()
				fighters = []
				for i in range(p.getNumUnits()):
					u = p.getUnit(i)
					if u.getOwner() == iPlayer and u.baseCombatStr() > 0:
						fighters.append(u)
				for u in fighters:
					u.changeExperience(4, -1, False, False, False)
				if fighters and game.getSorenRandNum(100, "ffhl beast loss") < 20:
					u = pick(fighters, "ffhl beast victim")
					lost = "\n\nThe beast took one of the hunters with it. Your %s did not come back." % gc.getUnitInfo(u.getUnitType()).getDescription()
					u.kill(False, -1)
			return "Your hunters bring it down after three days in the forest, and they come back changed. (units in the city get +4 experience)" + lost
		if opt == "tame":
			if c is not None:
				u = freeUnit(iPlayer, "UNIT_TAMED_BEAR", c.getX(), c.getY())
				if u is not None:
					givePromotion(u, SELF_SUFFICIENT)
			return "Your Beastmaster walks into the forest alone and comes back with it on a rope of braided bark. (a free tamed Bear)"
		return "Drums and torches drive it deep into the wild. The nights grow quiet again."

	if key == "echoes":
		if opt == "bury":
			if c is not None:
				c.changeCulture(iPlayer, 30, True)
			return "Your priests give the old army the rites it never had. The marching stops. (+30 Legacy in the city)"
		if opt == "loot":
			pPlayer.changeGold(60)
			if c is not None:
				addTimer(st, iPlayer, c.getID(), -1, 5)
			return "Your soldiers strip the field of everything that will sell. The city does not sleep well after. (+60 Crowns, the city is unhappy for 5 turns)"
		if c is not None:
			freeUnit(iPlayer, RISEN_SOLDIER, c.getX(), c.getY())
		armRaise(st, iPlayer, 2)
		return "One of the fallen climbs out of the mud, picks up its sword, and turns to face you, waiting for orders. (a free Risen Soldier, Armageddon counter +2)"
	return ""

RISEN_SOLDIER = "UNIT_AOA_RISEN_SOLDIER"

def tombOpen(st, iPlayer, c):
	"The Elder's Tomb: a free Elder Artifact in the nearest city without one, or just the Emberfall upgrade if every city has one."
	b = iid("BUILDING_ELDER_ARTIFACT")
	best = None
	if c is not None and b != -1:
		for cc in cityList(iPlayer):
			if cc.getNumRealBuilding(b) > 0:
				continue
			d = dist(cc.getX(), cc.getY(), c.getX(), c.getY())
			if best is None or d < best[0]:
				best = (d, cc)
	# emberGrant keeps its own copy of the saved state: save ours first, then take back the updated one
	putState(st)
	emberGrant(iPlayer, 'artifact', "The Elder's Tomb")
	fresh = getState()
	if fresh is not st:          # 11.15: the cached state can be this very dict; clearing it then wiped the whole save
		st.clear()
		st.update(fresh)
	if best is not None:
		best[1].setNumRealBuilding(b, 1)
		return "Behind the door you find no monster, only a relic of the Elders, humming in the dark. It is carried to %s. (a free Elder Artifact)" % best[1].getName()
	return "Behind the door you find a relic of the Elders, but every city of yours already keeps one. Its secrets still teach you something. (an Emberfall card upgrade)"

def faithResolve(st, iPlayer, ctx, opt, c):
	"The faith events: a free Missionary, a Cleric for mana, or a Paladin for crowns."
	faith = ctx.get('faith')
	pre = ctx.get('pre')
	if c is None or not faith:
		return ""
	if opt == "missionary":
		u = freeUnit(iPlayer, "UNIT_%s_MISSIONARY" % pre, c.getX(), c.getY())
		return "A preacher sets out from %s with the faith on his lips. (a free Missionary)" % c.getName()
	if opt == "cleric":
		if st['mana'].get(iPlayer, 0) < FAITH_EV_MANA:
			return "You do not have the mana."
		st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) - FAITH_EV_MANA
		freeUnit(iPlayer, "UNIT_AOA_CLERIC_" + faith, c.getX(), c.getY())
		return "The power you pour out does not go to waste. A Cleric rises from the crowd in %s to carry it. (-%d mana, a free Cleric)" % (c.getName(), FAITH_EV_MANA)
	if opt == "paladin":
		if paladinMaxed(iPlayer, faith):
			return "Your order already has every Paladin it may keep."
		if not spendGold(iPlayer, FAITH_EV_CROWNS):
			return "You cannot afford it."
		freeUnit(iPlayer, "UNIT_AOA_PALADIN_" + faith, c.getX(), c.getY())
		return "A champion kneels in %s and rises a Paladin of the faith. (-%d Crowns, a free Paladin)" % (c.getName(), FAITH_EV_CROWNS)
	return ""

# ---------------------------------------------------------------- Twin Paths: buildings, heroes, wonders
ALTAR = "BUILDING_BLASPHEMOUS_ALTAR"
ABYSS = "BUILDING_AOA_ABYSSAL_OBELISK"     # 11.17: the Voidhold's Blasphemous Altar
SHRINE = "BUILDING_HOLY_SHRINE"
DOOMFORGE = "BUILDING_DOOMFORGE"
BASTION = "BUILDING_HALLOWED_BASTION"
HERO_SIDES = {'evil': ("UNIT_DREAD_MARSHAL", DOOMFORGE, "The Dread Marshal"),
			  'good': ("UNIT_EMBER_PRELATE", BASTION, "The Ember Prelate")}
WIN_MANA = {"UNIT_SOULPIKE": 2, "UNIT_SOULMAUL": 2, "UNIT_SOULMAUL_2": 10, "UNIT_SOULMAUL_3": 20,
            "UNIT_AOA_VOIDBRINGER": 2, "UNIT_AOA_VOIDBRINGER_2": 10, "UNIT_AOA_VOIDBRINGER_3": 20, "UNIT_DREAD_MARSHAL": 4,
            "UNIT_AZTEC_JAGUAR": 2, "UNIT_CHINA_CHOKONU": 1, "UNIT_KOREAN_HWACHA": 1}      # 10.6: Ashblade Zealot, Jade Repeater, Crane Fire Cart
WIN_CROWNS = {"UNIT_MALI_SKIRMISHER": 1}       # 10.6: Dune Skirmisher
MALEFIC_WIN_MANA = 3                           # 10.16: Malefic leaders get +3 mana for every enemy unit they kill
for _k in _AEGIS_KINDS:
	WIN_MANA["UNIT_AEGIS_%s_4" % _k] = 15
WIN_RELIEF = {"UNIT_HALLOWPIKE": 2, "UNIT_HALLOWMAUL": 2, "UNIT_HALLOWMAUL_2": 3, "UNIT_HALLOWMAUL_3": 4, "UNIT_EMBER_PRELATE": 3}
ALTAR_COUNTER = 3
DOOMFORGE_COUNTER = 5
SHRINE_MANA = 10
PRELATE_MANA = 20
DREAD_COUNTER = 3

TEXT_DOOMFORGE = ("The Doomforge Burns\n\n"
	"The last stone of the Doomforge is set, and the furnace-fires burn black. In [city], the smiths speak in low voices of a champion who may walk out of the flames, one whom no oath binds and no light has ever turned. The rumors say he will not hold back the darkness. He will march at its head, and the land will be his to take.\n\n"
	"The wonder feeds the dark. (Armageddon counter +5)")
TEXT_BASTION = ("The Hallowed Bastion Stands\n\n"
	"The silver gates of the Hallowed Bastion swing open in [city], and pilgrims come singing down the roads. Old women speak of a champion who may yet answer the call, one the ash has never touched. An Elder legend says that when the Veil tears and the dark presses close, he will be the one to turn the tide.\n\n"
	"The wonder pushes back the darkness. (Armageddon counter -3)")
TEXT_DREAD = ("The Dread Marshal Rises\n\n"
	"From the heart of the Doomforge in [city] steps a figure in black iron, and the ash stirs at his feet. He has no oath but war and no banner but the smoke of burning fields. Where the Ashfall lies thick, none can stand against him. The dark has found its champion.\n\n"
	"The darkness grows. (Armageddon counter +3)")
TEXT_PRELATE = ("The Ember Prelate Answers\n\n"
	"Within the Hallowed Bastion of [city], a lamp that has not burned in an age begins to glow, and a figure in silver and gold steps into the light. He carries the last of the Elders' flame, and the ash falls back from his path. The people kneel. The legend is true: the dark has an enemy.\n\n"
	"A tide of warm power fills the Bastion. (+20 mana)")
RUMOR_DOOMFORGE = "A dark rumor reaches you: black fires burn in [lands], and their smiths speak of a champion of iron and ash. The darkness stirs."
RUMOR_BASTION = "A rumor of hope reaches you: silver gates have opened in [lands], and pilgrims speak of a champion who may turn the tide."
RUMOR_DREAD = "A shadow falls across the world: a figure of black iron has risen in [lands]. The dark has a champion."
RUMOR_PRELATE = "A light kindles in [lands]: a champion in silver and gold has been seen. The dark has an enemy."

def unitTypeName(u):
	try:
		return gc.getUnitInfo(u.getUnitType()).getType()
	except:
		return ""

def heroSide(typeName):
	for side in HERO_SIDES.keys():
		if HERO_SIDES[side][0] == typeName:
			return side
	return None

def heroState(st, iPlayer, side):
	d = st['heroes'].get(iPlayer)
	if d is None:
		return 0
	return d.get(side, 0)

def setHeroState(st, iPlayer, side, v):
	d = st['heroes'].get(iPlayer)
	if d is None:
		d = {}
	d[side] = v
	st['heroes'][iPlayer] = d

def wonderCity(iPlayer, side):
	b = iid(HERO_SIDES[side][1])
	if b == -1:
		return None
	for c in cityList(iPlayer):
		if c.getNumRealBuilding(b) > 0:
			return c
	return None

def fallenHeroes(st, iPlayer):
	out = []
	for side in ('evil', 'good'):
		if heroState(st, iPlayer, side) == 2 and wonderCity(iPlayer, side) is not None:
			out.append(side)
	return out

def checkHeroes(st, iPlayer):
	"Start of a human turn: a hero the mod thinks is alive but who is no longer among the player's units has fallen."
	pPlayer = gc.getPlayer(iPlayer)
	alive = {}
	(u, it) = pPlayer.firstUnit(False)
	while u:
		sd = heroSide(unitTypeName(u))
		if sd is not None:
			alive[sd] = True
			if sd == 'evil':
				syncMarshal(u)
		(u, it) = pPlayer.nextUnit(it, False)
	for side in ('evil', 'good'):
		if heroState(st, iPlayer, side) == 1 and side not in alive:
			setHeroState(st, iPlayer, side, 2)
			chronLog(iPlayer, "fall_" + side, "", "", st)
			msg(iPlayer, "%s has fallen. If you hold his wonder, the Rekindling can bring him back." % HERO_SIDES[side][2])

HERO_CALL_TURNS = 3      # 10.16: a hero with Second Calling comes back by himself this many turns after he falls (once)

def heroCallFall(st, iOwner, side, pUnit):
	"A hero fell: if he had Second Calling, mark his free return. True if marked."
	e = iid("PROMOTION_SECOND_CALLING")
	if e == -1 or not pUnit.isHasPromotion(e):
		return False
	calls = st.setdefault('herocall', {})
	calls[(iOwner, side)] = gc.getGame().getGameTurn() + HERO_CALL_TURNS
	return True

def heroCallTurn(st, iPlayer):
	"Start of a human turn: a hero whose Second Calling return is due rises in his wonder's city (it waits while the wonder is lost)."
	calls = st.get('herocall')
	if not calls:
		return
	for side in ('evil', 'good'):
		due = calls.get((iPlayer, side))
		if due is None or gc.getGame().getGameTurn() < due:
			continue
		if heroState(st, iPlayer, side) != 2:
			del calls[(iPlayer, side)]      # already back (the Rekindling)
			continue
		c = wonderCity(iPlayer, side)
		if c is None:
			continue
		del calls[(iPlayer, side)]
		freeUnit(iPlayer, HERO_SIDES[side][0], c.getX(), c.getY())     # a new unit: the Second Calling is spent
		setHeroState(st, iPlayer, side, 1)
		chronLog(iPlayer, "revive_" + side, c.getName(), "", st)
		msg(iPlayer, "Second Calling\n\nHis calling was not finished. %s rises again in %s." % (HERO_SIDES[side][2], c.getName()), c.getX(), c.getY())

def reviveHero(st, iPlayer, side):
	"Bring a fallen hero back in his wonder's city, with a window to say so (and the camera on the city)."
	c = wonderCity(iPlayer, side)
	if c is None:
		return "The flame finds no wonder to return to."
	try:
		st.get('herocall', {}).pop((iPlayer, side), None)     # 10.16: the Rekindling came first
	except:
		pass
	freeUnit(iPlayer, HERO_SIDES[side][0], c.getX(), c.getY())
	setHeroState(st, iPlayer, side, 1)
	chronLog(iPlayer, "revive_" + side, c.getName(), "", st)
	text = "The flame answers. %s rises again in %s, whole and unbroken." % (HERO_SIDES[side][2], c.getName())
	msg(iPlayer, "The Rekindling\n\n" + text, c.getX(), c.getY())
	return text

def rumorLands(iBuilder, iHuman):
	try:
		if gc.getTeam(gc.getPlayer(iHuman).getTeam()).isHasMet(gc.getPlayer(iBuilder).getTeam()):
			return "the lands of " + gc.getPlayer(iBuilder).getCivilizationShortDescription(0)
	except:
		pass
	return "a distant realm"

def rumor(iBuilder, template):
	"Tell every other human player a short rumor."
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if i == iBuilder or not p.isAlive() or not p.isHuman():
			continue
		msg(i, template.replace("[lands]", rumorLands(iBuilder, i)))

# ---------------------------------------------------------------- the five wells, the Final Rite
# Texts shown the first time each hero stands at each kind of mana source that has a Ley Well.
WELL_TEXTS = {
 'good': [
  ("The Ember Prelate at the Celestial Nexus",
   "The Prelate lays a hand on the Ley Well, and the stars above answer in a single clear note. Something old is listening, and it is glad."),
  ("The Ember Prelate at the Life Fountain",
   "Green shoots break through the ash at the Prelate's feet. The Fountain remembers what it was for, and the whole valley breathes."),
  ("The Ember Prelate at the Mind Mirror",
   "In the Mirror the Prelate sees a hall of Elders, their faces turned toward the Veil. They are not gone. They are holding the door."),
  ("The Ember Prelate at the Spirit Gate",
   "The dead gather at the Gate and bow their heads to the Prelate's flame. They ask for nothing, and he promises them everything."),
  ("The Ember Prelate at the Primal Convergence",
   "Ember and rain fall together, and the Prelate walks through them unburnt. The old powers know their own light.")],
 'evil': [
  ("The Dread Marshal at the Celestial Nexus",
   "The Marshal's shadow falls across the Nexus, and the stars flinch. The sky is a very small thing, he decides, and easily emptied."),
  ("The Dread Marshal at the Life Fountain",
   "The Fountain dims where the Marshal stands. The green withers from the edges inward, and the water runs black and willing."),
  ("The Dread Marshal at the Mind Mirror",
   "The Mirror shows the Marshal a throne of iron beneath a sky of ash. He does not look away. He nods."),
  ("The Dread Marshal at the Spirit Gate",
   "The Gate swings wide for the Marshal, and the dead pour out as if they have waited all their long years for a master."),
  ("The Dread Marshal at the Primal Convergence",
   "The four fires, the four winds, the four deeps: all of it bends toward the Marshal's black iron, and the world holds its breath.")]}

TEXT_FIVE_GOOD = ("The Ember Prelate Has Walked the Five Wells\n\n"
	"The Celestial Nexus, the Life Fountain, the Mind Mirror, the Spirit Gate and the Primal Convergence have each heard his step, and the Elders' flame now burns in all of them. Something has changed in the air. The ash falls more slowly, and the Veil holds its breath. The old legend speaks of a final rite, to be sung when the dark is gone from the world. Drive it back to nothing, and the rite is yours.\n\n"
	"The Final Rite is within reach once the Armageddon counter is 0.")
TEXT_FIVE_EVIL = ("The Dread Marshal Has Walked the Five Wells\n\n"
	"The Nexus, the Fountain, the Mirror, the Gate and the Convergence have each bowed to his black iron, and the wells now drink the dark as readily as the light. The ash falls thick, and the Veil is thin as old cloth. The oldest voices speak of a final rite, to be sung when the sky is full of ash. Let the dark swell past all measure, and the rite is yours.\n\n"
	"The Final Rite is within reach once the Armageddon counter is over 200.")
TEXT_WIN_GOOD = ("The Blessed Age\n\n"
	"The Final Rite is sung, and the last of the dark leaves the world like a held breath let go at last. The Ashfall lifts from every field. The Veil closes, mended, and the Elders' flame burns steady in the five wells. The people raise their eyes to a clean sky. Whatever came before, the world is blessed again, and your name is sung in every hall.")
TEXT_WIN_EVIL = ("The Last Hour\n\n"
	"The Final Rite is sung, and the sky is answered. The Veil tears from edge to edge, and the dark pours through the wells like a tide through a broken dam. The Ashfall rises to meet the clouds, and the last light goes out over the last field. There is no one left to oppose you and no one left to rule. The world burns, and it burns in your name.")

def finalOutcome(st, iPlayer):
	"'blessed', 'armageddon' or None: which ending the Final Rite would bring for this player right now."
	v = st['visits'].get(iPlayer, {})
	need = len(SOURCE_TYPES)
	lock = st.get('lock', {}).get(iPlayer)      # 12.8: a path committed to closes the other two
	if lock == 'cycle':
		return None
	if len(v.get('good', [])) >= need and st['arm'] == 0 and lock != 'evil':
		return 'blessed'
	if len(v.get('evil', [])) >= need and st['arm'] > 200 and lock != 'good':
		return 'armageddon'
	return None

# ---------------------------------------------------------------- the Prophecy Advisor
PATH_TEXT = {
	'good': {'title': u"THE BLESSED PATH", 'hero': u"The Ember Prelate", 'build': u"Holy Shrines",
	         'wonder': u"the Hallowed Bastion", 'train': u"Train the Ember Prelate",
	         'counter': u"Bring the Armageddon counter to 0", 'short': u"the Prelate",
	         'notes': (u"More of the path will be revealed once Twin Paths is discovered.",
	                   u"More of the path will be revealed once your shrines are raised.",
	                   u"More of the path will be revealed once Sworn Steel is discovered.",
	                   u"More of the path will be revealed once the Hallowed Bastion stands.",
	                   u"More of the path will be revealed once the Ember Prelate answers the call.",
	                   u"One more step will be revealed when the Prelate has walked all five wells.",
	                   u"Then bring the Prelate to The Wound and cast the Final Rite below.")},
	'evil': {'title': u"THE PATH OF ARMAGEDDON", 'hero': u"The Dread Marshal", 'build': u"Blasphemous Altars",
	         'wonder': u"the Doomforge", 'train': u"Train the Dread Marshal",
	         'counter': u"Push the Armageddon counter past 200", 'short': u"the Marshal",
	         'notes': (u"More of the path will be revealed once Twin Paths is discovered.",
	                   u"More of the path will be revealed once your altars are raised.",
	                   u"More of the path will be revealed once Sworn Steel is discovered.",
	                   u"More of the path will be revealed once the Doomforge burns.",
	                   u"More of the path will be revealed once the Dread Marshal walks out of the flames.",
	                   u"One more step will be revealed when the Marshal has walked all five wells.",
	                   u"Then bring the Marshal to The Wound and cast the Final Rite below.")},
}

def hasTech(iPlayer, techType):
	try:
		iTech = iid(techType)
		return iTech != -1 and gc.getTeam(gc.getPlayer(iPlayer).getTeam()).isHasTech(iTech)
	except:
		return False

def wellTable(st, iPlayer, side):
	"For each kind of source: (name, 'yours' / 'another' / 'none' for its best Ley Well, visited?)."
	w = leyWell()
	best = {}
	pMap = CyMap()
	idx = 0
	for (x, y) in st['nodes']:
		t = sourceTypeOf(st, idx)
		idx = idx + 1
		p = pMap.plot(x, y)
		if w == -1 or p.isNone() or p.getImprovementType() != w:
			continue
		if p.getOwner() == iPlayer:
			best[t] = 'yours'
		elif best.get(t) != 'yours':
			best[t] = 'another'
	visited = st['visits'].get(iPlayer, {}).get(side, [])
	rows = []
	for t in range(len(SOURCE_TYPES)):
		rows.append((SOURCE_TYPES[t][0], best.get(t, 'none'), t in visited))
	return rows

def pathInfo(st, iPlayer, side):
	"The steps of one path: a list of (text, 'done' / 'now', extra), the well table if shown, and a note."
	T = PATH_TEXT[side]
	need = wonderNeed()
	built = ownedCount(iPlayer, (side == 'good' and SHRINE) or ALTAR, True)
	wc = wonderCity(iPlayer, side)
	hs = heroState(st, iPlayer, side)
	nVisits = len(st['visits'].get(iPlayer, {}).get(side, []))
	arm = st['arm']
	if side == 'good':
		cOk = (arm == 0)
	else:
		cOk = (arm > 200)
	conds = [hasTech(iPlayer, "TECH_TWIN_PATHS"),
	         built >= need,
	         hasTech(iPlayer, "TECH_SWORN_STEEL"),
	         wc is not None,
	         hs == 1,
	         nVisits >= len(SOURCE_TYPES),
	         cOk]
	texts = [u"Research Twin Paths",
	         u"Build %d %s" % (need, T['build']),
	         u"Research Sworn Steel",
	         u"Build %s" % T['wonder'],
	         T['train'],
	         u"Raise Ley Wells, walk all five wells",
	         T['counter']]
	extras = [u"Done", u"%d / %d" % (min(built, need), need), u"Done", u"", u"", u"%d / 5 visited" % nVisits, u"Now %d" % arm]
	if wc is not None:
		extras[3] = wc.getName()
	if hs == 1:
		extras[4] = u"Alive"
	elif hs == 2:
		extras[4] = u"Fallen"
	# A step counts as done if it is met now, or if a later step that could only come after it is
	# (losing a shrine after the wonder stands does not undo the path). Researching Sworn Steel says
	# nothing about shrines, so it does not finish that step. The last step must be met now.
	done = [False] * 7
	done[5] = conds[5]
	done[4] = conds[4] or done[5]
	done[3] = conds[3] or done[4]
	done[2] = conds[2] or done[3]
	done[1] = conds[1] or done[3]
	done[0] = conds[0] or done[1] or done[2]
	done[6] = conds[6] and done[5]
	if not done[0]:
		extras[0] = u""
	if not done[2]:
		extras[2] = u""
	if done[1] and built < need:
		extras[1] = u"Done"        # the wonder already stands
	if done[3] and wc is None:
		extras[3] = u"Lost"
	steps = []
	note = u""
	showWells = False
	for k in range(7):
		if done[k]:
			steps.append((texts[k], 'done', extras[k]))
			continue
		steps.append((texts[k], 'now', extras[k]))
		note = T['notes'][k]
		if k == 4 and hs == 2:
			if wc is None:
				note = u"%s has fallen, and you no longer hold %s." % (T['hero'], T['wonder'])
			else:
				note = u"%s has fallen. Cast the Rekindling (Ritual Advisor) to bring him back." % T['hero']
		if k == 5:
			showWells = True
		break
	if len(steps) == 7 and steps[6][1] == 'done':
		note = u"The path is complete. Bring %s to The Wound and cast the Final Rite below." % T['short']
	wells = None
	if showWells:
		wells = wellTable(st, iPlayer, side)
	return {'title': T['title'], 'hero': T['hero'], 'steps': steps, 'wells': wells, 'note': note}

def prophecyInfo(iPlayer):
	"Everything the Prophecy Advisor screen needs to draw itself."
	st = getState()
	outcome = finalOutcome(st, iPlayer)
	price = finalCost()
	mana = st['mana'].get(iPlayer, 0)
	if outcome is None:
		state = 'unmet'
	elif not heroOnWound(iPlayer, outcome):
		state = 'away'          # 12.0
	elif mana < price:
		state = 'poor'
	else:
		state = 'ok'
	try:
		speed = gc.getGameSpeedInfo(gc.getGame().getGameSpeedType()).getDescription()
	except:
		speed = u""
	mode = 'final'
	if cycle().sproutReady(st, iPlayer):
		mode = 'sprout'      # 12.8: the Cast button begins the Sprouting
		if mana < price or not hasArcane(iPlayer):
			state = 'poor'
		else:
			state = 'ok'
	cyc = None
	if st.get('gtile') is not None:
		cyc = cycle().pathInfo(st, iPlayer)
	return {'arm': st['arm'], 'mana': mana, 'income': st.get('income', {}).get(iPlayer, 0), 'speed': speed,
	        'good': pathInfo(st, iPlayer, 'good'), 'evil': pathInfo(st, iPlayer, 'evil'), 'cycle': cyc,
	        'final': {'price': price, 'state': state, 'outcome': outcome, 'mode': mode}}

def castFinalRite(iPlayer):
	"The Cast button on the Prophecy Advisor."
	return buyRitual(iPlayer, FINAL_RITE[0])

def openProphecyAdvisor():
	try:
		import CvScreensInterface
		CvScreensInterface.showProphecyAdvisor()
	except:
		logError("openProphecyAdvisor")

TEXT_TWIN_PATHS = ("The Twin Paths\n\n"
	"Your priests and mystics have uncovered an Elder prophecy: two paths lead to the end of this age, one to a Blessed dawn, one to Armageddon. Twin Paths can now be researched.\n\n"
	"The Prophecy Advisor, the Ember Prelate button beside the Ritual and Mana Advisors, has appeared on your screen. It will show the start of paths to two new victory conditions in Ashes of Armageddon. More steps will be revealed should you choose to walk down either path.")

def checkTwinPathsNote(iPlayer):
	"Once Twin Paths can be researched (Priesthood and Mysticism known), point out the Prophecy Advisor - once."
	try:
		game = gc.getGame()
		if game.getGameTurn() <= game.getStartTurn():
			return       # not on the first turn: too much else is shown then
		st = getState()
		if st['tpnote'].get(iPlayer):
			return
		if not (hasTech(iPlayer, "TECH_PRIESTHOOD") and hasTech(iPlayer, "TECH_MYSTICISM")):
			return
		st['tpnote'][iPlayer] = 1
		putState(st)
		try:
			CyInterface().setDirty(InterfaceDirtyBits.MiscButtons_DIRTY_BIT, True)
		except:
			pass
		text = TEXT_TWIN_PATHS
		if hasTech(iPlayer, "TECH_TWIN_PATHS"):
			text = text.replace(" Twin Paths can now be researched.", "")
		msg(iPlayer, text)
	except:
		logError("checkTwinPathsNote")

def noteHeroVisit(pPlot, pUnit):
	"A hero stands on a mana source that has a Ley Well: tell the owner the first time for each kind of source."
	side = heroSide(unitTypeName(pUnit))
	if side is None:
		return
	w = leyWell()
	if w == -1 or pPlot.getImprovementType() != w:
		return
	st = getState()
	key = (pPlot.getX(), pPlot.getY())
	if key not in st['nodes']:
		return
	t = sourceTypeOf(st, st['nodes'].index(key))
	iOwner = pUnit.getOwner()
	d = st['visits'].get(iOwner, {})
	lst = d.get(side, [])
	if t in lst:
		return
	lst.append(t)
	d[side] = lst
	st['visits'][iOwner] = d
	putState(st)
	chronLog(iOwner, "wellvisit_" + side, SOURCE_TYPES[t][0])
	text = WELL_TEXTS[side][t]
	msg(iOwner, text[0] + "\n\n" + text[1], key[0], key[1])
	if len(lst) >= len(SOURCE_TYPES):
		chronLog(iOwner, "fivewells_" + side)
		if side == 'good':
			msg(iOwner, TEXT_FIVE_GOOD)
		else:
			msg(iOwner, TEXT_FIVE_EVIL)

def declareVictory(iPlayer, outcome):
	"The Final Rite ends the game. The story window comes first, then the game itself is told who won."
	names = ("VICTORY_FINAL_RITE", "VICTORY_CULTURAL")     # 12.8: the window names the path
	if outcome == 'cycle':
		text = cycle().TEXT_WIN
	elif outcome == 'blessed':
		text = TEXT_WIN_GOOD
		chronLog(iPlayer, "final_good")
	else:
		text = TEXT_WIN_EVIL
		chronLog(iPlayer, "final_evil")
	popup(iPlayer, text)
	iVictory = -1
	for n in names:
		iVictory = iid(n)
		if iVictory != -1:
			break
	game = gc.getGame()
	game.setWinner(gc.getPlayer(iPlayer).getTeam(), iVictory)
	try:
		game.setGameState(GameStateTypes.GAMESTATE_OVER)
	except:
		pass

CYCLE_BUILDINGS = ("BUILDING_AOA_CYCLE_ARCHIVES", "BUILDING_AOA_GARDEN_SANCTUARY", "BUILDING_AOA_GARDEN_WALL", "BUILDING_AOA_GARDEN_GROVE",
                   "BUILDING_AOA_GARDEN_SPRING", "BUILDING_AOA_SPROUTING")

# Holy Shrines (or Blasphemous Altars) a player must own before starting the Hallowed Bastion (or Doomforge)
WONDER_NEEDS = {"GAMESPEED_QUICK": 2, "GAMESPEED_NORMAL": 3, "GAMESPEED_EPIC": 5, "GAMESPEED_MARATHON": 8}

def wonderNeed():
	try:
		cur = gc.getGame().getGameSpeedType()
		for name in WONDER_NEEDS.keys():
			if iid(name) == cur:
				return WONDER_NEEDS[name]
	except:
		pass
	return 3

_ownCount = {}    # (player, building name) -> (turn, how many) - worked out once a turn

def ownedCount(iPlayer, name, fresh=False):
	"How many cities of this player have the building (cached for the turn)."
	turn = gc.getGame().getGameTurn()
	key = (iPlayer, name)
	got = _ownCount.get(key)
	if got is not None and got[0] == turn and not fresh:
		return got[1]
	n = 0
	for c in cityList(iPlayer):
		if hasBuilding(c, name):
			n = n + 1
	_ownCount[key] = (turn, n)
	return n

def cannotConstruct(pCity, eBuilding, bTestVisible=False):
	"""True if this mod forbids the building: Twin Paths buildings and wonders are for human players only,
	one side per city, and a wonder needs enough shrines or altars first (it still shows in the build
	list while you are short, so you can see it, but cannot be started)."""
	try:
		if eBuilding == iid(MORTUARY):
			# 12.6: shown in the list, but started only while the counter is above 100 (once built it stays)
			return (not bTestVisible) and armNow() <= MORTUARY_ARM
		if eBuilding == iid("BUILDING_AOA_ARCANE_BALLISTA"):
			# 11.7: a computer civ keeps at most one Arcane Ballista (built or being built)
			pPlayer = gc.getPlayer(pCity.getOwner())
			if pPlayer.isHuman() or pPlayer.isBarbarian():
				return False
			if pCity.getNumBuilding(eBuilding) > 0 or pCity.getFirstBuildingOrder(eBuilding) != -1:
				return False
			return pPlayer.getBuildingClassCountPlusMaking(gc.getBuildingInfo(eBuilding).getBuildingClassType()) >= 1
		name = gc.getBuildingInfo(eBuilding).getType()
		if name in CYCLE_BUILDINGS:
			return cycle().cannotConstruct(pCity, name, bTestVisible)      # 12.8: Cycle's End
		if eBuilding != iid(ALTAR) and eBuilding != iid(ABYSS) and eBuilding != iid(SHRINE) and eBuilding != iid(DOOMFORGE) and eBuilding != iid(BASTION):
			return False
		if name == ABYSS:
			name = ALTAR
		if name != ALTAR and name != SHRINE and name != DOOMFORGE and name != BASTION:
			return False
		if not gc.getPlayer(pCity.getOwner()).isHuman():
			return True
		if name == ALTAR:
			if pCity.getPopulation() < 2 or hasBuilding(pCity, SHRINE):
				return True
		if name == SHRINE:
			if hasBuilding(pCity, ALTAR):
				return True
		if name == DOOMFORGE or name == BASTION:
			st = peekState()
			if st is not None and st.get('lock', {}).get(pCity.getOwner()) not in (None, (name == BASTION and 'good') or 'evil'):
				return True      # 12.8: another path is walked too far
		if name == DOOMFORGE:
			if not hasBuilding(pCity, ALTAR):
				return True
			if (not bTestVisible) and ownedCount(pCity.getOwner(), ALTAR) < wonderNeed():
				return True
		if name == BASTION:
			if not hasBuilding(pCity, SHRINE):
				return True
			if (not bTestVisible) and ownedCount(pCity.getOwner(), SHRINE) < wonderNeed():
				return True
	except:
		logError("cannotConstruct")
	return False

# The mauls need their shrine or altar in the city to be BUILT there, but a pike can always be upgraded
# into one (in your territory, with the gold and Sworn Steel), whatever the nearest city has.
MAUL_NEEDS = {"UNIT_HALLOWMAUL": "BUILDING_HOLY_SHRINE", "UNIT_HALLOWMAUL_2": "BUILDING_HOLY_SHRINE", "UNIT_HALLOWMAUL_3": "BUILDING_HOLY_SHRINE", "UNIT_SOULMAUL": "BUILDING_BLASPHEMOUS_ALTAR", "UNIT_SOULMAUL_2": "BUILDING_BLASPHEMOUS_ALTAR", "UNIT_SOULMAUL_3": "BUILDING_BLASPHEMOUS_ALTAR",
              "UNIT_AOA_VOIDBRINGER": "BUILDING_BLASPHEMOUS_ALTAR", "UNIT_AOA_VOIDBRINGER_2": "BUILDING_BLASPHEMOUS_ALTAR", "UNIT_AOA_VOIDBRINGER_3": "BUILDING_BLASPHEMOUS_ALTAR"}

_slowAI = [None]    # None until looked up; then 1 if the Slow AI Expansion game option is on

def slowAIBlocks(pCity):
	"""Slow AI Expansion: a computer civ may own at most 2 cities plus 1 for every 20 turns (Normal speed; the pace follows the
	game speed). While it has that many cities and Settlers (built or being built), it may not train another Settler.
	Conquest is not limited. Only called for Settlers."""
	try:
		if _slowAI[0] is None:
			e = iid("GAMEOPTION_NEW_RANDOM_SEED")      # the stock checkbox the mod renames "Slow AI Expansion"
			if e != -1 and gc.getGame().isOption(e):
				_slowAI[0] = 1
			else:
				_slowAI[0] = 0
		if not _slowAI[0]:
			return False
		pP = gc.getPlayer(pCity.getOwner())
		if pP.isHuman() or pP.isBarbarian() or pP.isMinorCiv():
			return False
		game = gc.getGame()
		pct = 100
		try:
			pct = gc.getGameSpeedInfo(game.getGameSpeedType()).getGrowthPercent()
		except:
			pct = 100
		if pct < 1:
			pct = 100
		allowed = 2 + (game.getElapsedGameTurns() * 5) // pct
		eSettler = iid("UNIT_SETTLER")
		eClass = gc.getUnitInfo(eSettler).getUnitClassType()
		try:
			n = pP.getNumCities() + pP.getUnitClassCountPlusMaking(eClass)
		except:
			n = pP.getNumCities() + pP.getUnitClassCount(eClass)
		if pCity.getProductionUnit() == eSettler:
			n = n - 1
		return n >= allowed
	except:
		logError("slowAIBlocks")
		return False

def cannotTrain(pCity, eUnit, bIgnoreCost=False):
	"""True if this mod forbids the unit: heroes are for human players, and a hero can only ever be built once;
	mauls are for human players, built only in a city with their shrine or altar. The game asks with
	bIgnoreCost set when it checks an upgrade - then a maul is allowed anywhere."""
	try:
		if eUnit == iid("UNIT_SETTLER"):
			return slowAIBlocks(pCity)
		if eUnit == iid("UNIT_AEGIS_LINK"):
			return True    # a placeholder that keeps the source Aegis from going out of date early; it can never be built
		tn = gc.getUnitInfo(eUnit).getType()
		if tn == "UNIT_AOA_SEEDBEARER" or tn == "UNIT_AOA_GARDEN_MAUL":
			return cycle().cannotTrain(pCity, tn)      # 12.8: Cycle's End
		if tn == "UNIT_AOA_LIFE_LORD":
			return not hasBuildingClass(pCity, "BUILDINGCLASS_UNIVERSITY")    # 12.5: a Mage College
		if tn == "UNIT_AOA_FLESH_CRAFTER":
			return pCity.getNumActiveBuilding(iid("BUILDING_MAYA_BALL_COURT")) == 0    # 12.4: only where a Life-Cradle stands
		if tn in CTR_MAGES and bIgnoreCost:
			return False    # 10.15: an upgrade check: a mage upgrades anywhere in your land, like a maul (the buildings are only for training)
		if tn in MAGE_LOW:
			return not hasBuildingClass(pCity, "BUILDINGCLASS_AOA_MAGE_GUILD")    # 10.5: a Mage Guild
		if tn in MAGE_HIGH:
			# 10.5: a Mage Guild and a Mage College (or a civ's own version of it)
			return not (hasBuildingClass(pCity, "BUILDINGCLASS_AOA_MAGE_GUILD") and hasBuildingClass(pCity, "BUILDINGCLASS_UNIVERSITY"))
		if eUnit == iid("UNIT_SIEGE_WAIN"):
			return hasTech(pCity.getOwner(), "TECH_LASER")    # Beam Magic brings the Rolling Doom: no more Siege Wains (the ones you have upgrade)
		k = aegisKindOf(eUnit)
		if k is not None:
			# 9.6: the white Aegis I (5) needs a connected Ley Well of any kind; every Aegis II-V of a kind needs a connected Ley Well
			# of its own kind, to be built or upgraded to (the game asks the same question for an upgrade)
			if k == 5:
				for kk in range(len(SOURCE_TYPES)):
					if wellConnected(pCity, kk):
						return False
				return True
			return not wellConnected(pCity, k)
		if gc.getUnitInfo(eUnit).getType() in MAUL_NEEDS:
			if not gc.getPlayer(pCity.getOwner()).isHuman():
				return True
			if bIgnoreCost:
				return False
			need = MAUL_NEEDS[gc.getUnitInfo(eUnit).getType()]
			return not hasBuilding(pCity, need)
		if eUnit != iid("UNIT_EMBER_PRELATE") and eUnit != iid("UNIT_DREAD_MARSHAL"):
			return False
		side = heroSide(gc.getUnitInfo(eUnit).getType())
		if side is None:
			return False
		iOwner = pCity.getOwner()
		if not gc.getPlayer(iOwner).isHuman():
			return True
		st = peekState()
		if st is None:
			return True
		if heroState(st, iOwner, side) != 0:
			return True
	except:
		logError("cannotTrain")
	return False

def handleBuildingBuilt(pCity, iBuilding):
	"What a finished building does beyond its own settings."
	_ownCount.clear()
	info = gc.getBuildingInfo(iBuilding)
	name = info.getType()
	iOwner = pCity.getOwner()
	x = pCity.getX()
	y = pCity.getY()
	cityName = pCity.getName()
	try:
		chronBuilding(pCity, iBuilding, info, name, iOwner)
	except:
		logError("chronBuilding")
	emberBuilt(pCity, iBuilding, info, name, iOwner)
	if name in CYCLE_BUILDINGS:
		cycle().buildingBuilt(pCity, name)      # 12.8
		return
	if name == CIRCLE:
		spec = iid(BINDER)
		if spec != -1:
			circleCity(pCity, spec)
		return
	if name == OATH:
		oathBuilt(pCity, iOwner)
		return
	st = getState()
	fb = st['firstbuilt'].get(iOwner, [])
	altarName = "Blasphemous Altar"
	if name == ABYSS:
		name = ALTAR
		altarName = "Abyssal Obelisk"
	if name == ALTAR:
		armRaise(st, iOwner, ALTAR_COUNTER)
		if pCity.getPopulation() > 1:
			pCity.changePopulation(-1)
		freeUnit(iOwner, "UNIT_SOULPIKE", x, y)
		first = 'altar' not in fb
		if first:
			fb.append('altar')
			st['firstbuilt'][iOwner] = fb
		putState(st)
		if first:
			msg(iOwner, "The %s is raised in %s. The dark grows stronger, a citizen is given to the altar, and a Soulpike steps out of the smoke. (Armageddon counter +%d, the city loses 1 population)" % (altarName, cityName, ALTAR_COUNTER), x, y)
		return
	if name == SHRINE:
		st['mana'][iOwner] = st['mana'].get(iOwner, 0) + SHRINE_MANA
		first = 'shrine' not in fb
		if first:
			fb.append('shrine')
			st['firstbuilt'][iOwner] = fb
		putState(st)
		if first:
			msg(iOwner, "The Holy Shrine is raised in %s. Pilgrims leave offerings at its steps, and their power is yours. (+%d mana)" % (cityName, SHRINE_MANA), x, y)
		else:
			updateHud()
		return
	if name == DOOMFORGE:
		armRaise(st, iOwner, DOOMFORGE_COUNTER)
		cycle().setLock(st, iOwner, 'evil')      # 12.8: the other two paths close
		putState(st)
		msg(iOwner, TEXT_DOOMFORGE.replace("[city]", cityName), x, y)
		rumor(iOwner, RUMOR_DOOMFORGE)
		return
	if name == BASTION:
		st['arm'] = max(0, st['arm'] - BASTION_RELIEF)
		cycle().setLock(st, iOwner, 'good')      # 12.8
		putState(st)
		msg(iOwner, TEXT_BASTION.replace("[city]", cityName), x, y)
		rumor(iOwner, RUMOR_BASTION)

# ---------------------------------------------------------------- the Chronicle (6.0)
# After Calligraphy a novelist offers his pen. Hire him (honest Chronicle of the Realm), bribe him
# (boastful Chronicle of Glory) or let him go; he comes back once, at Tale-Weaving, at a higher price.
# From then on every big event in the realm is written down (see ChronicleText_1.py for the words).
CHRON_NAMES = ("Teodric", "Corvane", "Halvren", "Aldric", "Berenhal", "Orwin", "Davrin", "Isembard")
CHRON_MAX = 300                          # entries kept per player (the oldest are dropped)
CHRON_FIRST_TECH = "TECH_WRITING"        # Calligraphy
CHRON_SECOND_TECH = "TECH_LITERATURE"    # Tale-Weaving
CHRON_COST1 = (5, 10)                    # first offer: honest, boastful
CHRON_COST2 = (50, 100)                  # second offer
CHRON_CULTURE = 10                       # culture the honest Chronographer's city gets
CHRON_HAPPY_TURNS = 10                   # turns of +1 happy the bribed Propagandist's city gets
CHRON_TECHS = {"TECH_TWIN_PATHS": "twinpaths", "TECH_SWORN_STEEL": "swornsteel", "TECH_LEY_BINDING": "leybinding"}
CHRON_BUILDINGS = {"BUILDING_HOLY_SHRINE": "shrine", "BUILDING_BLASPHEMOUS_ALTAR": "altar", "BUILDING_AOA_ABYSSAL_OBELISK": "altar",
                   "BUILDING_DOOMFORGE": "doomforge", "BUILDING_HALLOWED_BASTION": "bastion",
                   "BUILDING_STANDING_OATH": "oath"}

try:
	import ChronicleText_1 as ChText
except:
	ChText = None

def chronData(st, iPlayer):
	"The Chronicle record of one human player (made on first use)."
	d = st['chron'].get(iPlayer)
	if d is None:
		d = {'mode': 0, 'stage': 0, 'city': -1, 'cityname': "", 'name': "", 'log': [], 'era': -1, 'rit': []}
		st['chron'][iPlayer] = d
	return d

def hasChronicle(iPlayer):
	"True once the player has a Chronographer or a Propagandist (shows the Chronicle button)."
	try:
		st = peekState()
		if st is None:
			return False
		d = st.get('chron', {}).get(iPlayer)
		if d is None:
			return False
		return d.get('mode', 0) > 0
	except:
		return False

def chronLog(iPlayer, key, a="", b="", st=None):
	"""Write one entry in a player's Chronicle (nothing happens if the player has none).
	With st given, the caller saves the state afterwards. Returns True if an entry was added."""
	try:
		if ChText is None:
			return False
		own = (st is None)
		if own:
			st = getState()
		d = st['chron'].get(iPlayer)
		if d is None or d.get('mode', 0) == 0:
			return False
		n = ChText.count(key)
		if n == 0:
			return False
		turn = gc.getGame().getGameTurn()
		log = d['log']
		for e in log[-8:]:
			if e[0] == turn and e[1] == key and e[3] == a and e[4] == b:
				return False       # the game reported the same thing twice
		if key == "armstage":
			var = int(a) - 1
		else:
			var = (turn + len(log)) % n
		log.append((turn, key, var, a, b))
		if len(log) > CHRON_MAX:
			del log[0:len(log) - CHRON_MAX]
		if own:
			putState(st)
		return True
	except:
		logError("chronLog " + str(key))
	return False

def chronAll(key, a="", b="", st=None):
	"Write the same entry in every Chronicle (world events)."
	try:
		own = (st is None)
		if own:
			st = getState()
		done = False
		for iPlayer in st['chron'].keys():
			if chronLog(iPlayer, key, a, b, st):
				done = True
		if own and done:
			putState(st)
	except:
		logError("chronAll")

def chronicleInfo(iPlayer):
	"Everything the Chronicle screen needs: titles and the entries, newest first."
	info = {'mode': 0, 'sub': "", 'entries': []}
	try:
		st = peekState()
		if st is None or ChText is None:
			return info
		d = st.get('chron', {}).get(iPlayer)
		if d is None:
			return info
		mode = d.get('mode', 0)
		info['mode'] = mode
		if mode == 2:
			info['sub'] = "%s, Court Chronicler" % d.get('name', "")
		else:
			info['sub'] = "%s, Chronographer and Historian" % d.get('name', "")
		log = d['log']
		i = len(log) - 1
		while i >= 0:
			(turn, key, var, a, b) = log[i]
			r = ChText.render(key, var, mode, uni(a), uni(b))
			if r is not None:
				info['entries'].append((turn, r[0], r[1]))
			i = i - 1
	except:
		logError("chronicleInfo")
	return info

CHRON_BODY1 = ("Now that your scholars have mastered the written word, a novelist named [name] of [city] has begun to make a name for himself. "
	"His tales are copied in every tavern, and strangers cross the river just to hear him read. The people trust his voice, and whoever holds his pen "
	"will hold the memory of your realm. A man like this will write your history whether you pay him or not. The only question is who he writes it for.")
CHRON_BODY2 = ("Your tale-weavers have raised the telling of stories to an art, and with it comes a familiar name. [name] of [city], the novelist you turned away once, "
	"has not stopped writing. His books now sell in three kingdoms and children recite his verses in the street. He remembers that you spurned him. "
	"He will say so, politely, to anyone who asks. A man this famous no longer works for a modest purse, but he is willing to hear you out. "
	"This is the last time he will ask.")

def chronOfferText(second, opts, costs, name, cityName):
	"The window's title, text and button labels for one offer."
	if second:
		title = "The Pen Returns to [city]"
		body = CHRON_BODY2
	else:
		title = "A Pen Rises in [city]"
		body = CHRON_BODY1
	body = body + "\n"
	labels = []
	if "truth" in opts:
		labels.append("Name him State Chronographer and Historian (%d gold)" % costs[0])
		if second:
			body = body + "\nName him State Chronographer and Historian: He accepts the post, and forgives you in the preface of his first volume. He will write what happened as it happened, your triumphs and failures alike. [city] is proud of him and gains %d culture." % CHRON_CULTURE
		else:
			body = body + "\nName him State Chronographer and Historian: He is given a seat at court, a stipend and a promise: write what happened, as it happened. Your triumphs and your failures will both go into the record. [city] is proud of its famous son and gains %d culture." % CHRON_CULTURE
	if "lie" in opts:
		labels.append("Bribe him as Court Propagandist (%d gold)" % costs[1])
		if second:
			body = body + "\n\nBribe him as Court Propagandist: A very large purse, which he counts twice. He will make every victory a legend and every defeat a masterstroke of strategy, and the people will believe it. [city] is delighted and gains +1 happy for %d turns." % CHRON_HAPPY_TURNS
		else:
			body = body + "\n\nBribe him as Court Propagandist: A heavier purse and a lighter conscience. He will make every victory a legend and every defeat a footnote, or a masterstroke. [city] is delighted with its new hero and gains +1 happy for %d turns." % CHRON_HAPPY_TURNS
	if second:
		labels.append("Turn him away for good")
		body = body + "\n\nTurn him away for good: He bows, finishes his wine and leaves. He will not come again, and the realm will have no Chronicle at all."
	else:
		labels.append("Let him write on his own")
		body = body + "\n\nLet him write on his own: He is not yours, and the realm will not have a record. Your deeds will be remembered through the spoken tales of the old."
	body = body.replace("[name]", name).replace("[city]", cityName)
	title = title.replace("[city]", cityName)
	return (title, body, labels)

def chronOfferCheck(st, iPlayer):
	"Start of a human turn: after Calligraphy (and, if he was refused, again after Tale-Weaving) the novelist makes his offer."
	d = chronData(st, iPlayer)
	if d['mode'] > 0 or d['stage'] >= 9:
		return
	now = gc.getGame().getGameTurn()
	ctx = st['evctx'].get(iPlayer)
	if d['stage'] == 1 or d['stage'] == 3:
		# his window is open: wait for the answer. If it was lost (a reloaded game, say), offer again.
		if ctx is not None and ctx.get('key') in ('chron1', 'chron2') and now - ctx.get('turn', -99) < EVENT_EXPIRE:
			return
		if ctx is not None and ctx.get('key') in ('chron1', 'chron2'):
			del st['evctx'][iPlayer]
			ctx = None
		d['stage'] = d['stage'] - 1
	if ctx is not None:
		return           # another event window is waiting
	second = False
	costs = CHRON_COST1
	tech = CHRON_FIRST_TECH
	key = "chron1"
	if d['stage'] == 2:
		second = True
		costs = CHRON_COST2
		tech = CHRON_SECOND_TECH
		key = "chron2"
	elif d['stage'] != 0:
		return
	if not hasTech(iPlayer, tech):
		return
	pPlayer = gc.getPlayer(iPlayer)
	if pPlayer.getNumCities() == 0 or pPlayer.getGold() < costs[0]:
		return           # he waits until you can afford him
	c = None
	if d['city'] != -1:
		c = cityOf(iPlayer, d['city'])
	if c is None:
		lst = cityList(iPlayer)
		if not lst:
			return
		c = pick(lst, "ffhl chron city")
		d['city'] = c.getID()
	d['cityname'] = c.getName()
	if not d['name']:
		d['name'] = pick(list(CHRON_NAMES), "ffhl chron name")
	opts = ["truth"]
	if pPlayer.getGold() >= costs[1]:
		opts.append("lie")
	opts.append("no")
	(title, body, labels) = chronOfferText(second, opts, costs, d['name'], c.getName())
	st['evctx'][iPlayer] = {'key': key, 'opts': opts, 'city': c.getID(), 'x': c.getX(), 'y': c.getY(), 'turn': now}
	if showEventPopup(iPlayer, title, body, labels):
		d['stage'] = d['stage'] + 1
	else:
		del st['evctx'][iPlayer]

def chronResolve(st, iPlayer, ctx, opt, c):
	"The answer to the novelist's offer. Returns the text shown afterwards."
	d = chronData(st, iPlayer)
	second = (ctx.get('key') == 'chron2')
	costs = CHRON_COST1
	if second:
		costs = CHRON_COST2
	name = d['name']
	cityName = d['cityname']
	if c is not None:
		cityName = c.getName()
	if opt == "no":
		if second:
			d['stage'] = 9
			return "%s bows, finishes his wine and leaves. He will not come again, and the realm will have no Chronicle at all." % name
		d['stage'] = 2
		return "%s shrugs, gathers his papers and goes back to his tavern. The realm will have no Chronicle, at least for now." % name
	cost = costs[0]
	if opt == "lie":
		cost = costs[1]
	if not spendGold(iPlayer, cost):
		d['stage'] = d['stage'] - 1       # he will ask again when you can pay
		return "You cannot afford his price just now. %s says he will wait a little while." % name
	d['stage'] = 9
	if opt == "truth":
		d['mode'] = 1
		if c is not None:
			c.changeCulture(iPlayer, CHRON_CULTURE, True)
		text = "%s of %s takes his seat at court and opens a fresh book. 'I will write what happened,' he says, 'and I will not flatter you.' %s gains %d culture.\n\nThe Chronicle button (the quill beside the Prophecy Advisor) now opens your realm's record." % (name, cityName, cityName, CHRON_CULTURE)
	else:
		d['mode'] = 2
		if c is not None:
			addTimer(st, iPlayer, c.getID(), 1, CHRON_HAPPY_TURNS)
		text = "%s counts the gold twice, and begins to write. 'Whatever happens,' he says with a smile, 'history will be kind to you.' %s is delighted (+1 happy for %d turns).\n\nThe Chronicle button (the quill beside the Prophecy Advisor) now opens your realm's record, as he tells it." % (name, cityName, CHRON_HAPPY_TURNS)
	chronLog(iPlayer, "begin", name, cityName, st)
	try:
		CyInterface().setDirty(InterfaceDirtyBits.MiscButtons_DIRTY_BIT, True)
	except:
		pass
	return text

def teamCivName(iTeam):
	try:
		return gc.getPlayer(gc.getTeam(iTeam).getLeaderID()).getCivilizationShortDescription(0)
	except:
		return "a foreign realm"

def humanPlayers():
	out = []
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isAlive() and p.isHuman():
			out.append(i)
	return out

def chronWar(bIsWar, iTeam, iRtTeam):
	"War declared or peace made: written in the Chronicle of every human at war or at peace."
	st = getState()
	done = False
	for h in humanPlayers():
		d = st['chron'].get(h)
		if d is None or d.get('mode', 0) == 0:
			continue
		t = gc.getPlayer(h).getTeam()
		if t == iTeam:
			other = iRtTeam
			key = "war"
		elif t == iRtTeam:
			other = iTeam
			key = "waron"
		else:
			continue
		if gc.getTeam(other).isBarbarian():
			continue
		if not bIsWar:
			key = "peace"
		if chronLog(h, key, teamCivName(other), "", st):
			done = True
	if done:
		putState(st)

def chronCity(iOld, iNew, pCity, bConquest, bTrade):
	"A city changed hands."
	barb = gc.getBARBARIAN_PLAYER()
	name = pCity.getName()
	st = getState()
	done = False
	if iNew != barb and gc.getPlayer(iNew).isHuman() and bConquest:
		if iOld == barb:
			who = "the barbarians"
		else:
			who = gc.getPlayer(iOld).getCivilizationShortDescription(0)
		if chronLog(iNew, "citycaptured", name, who, st):
			done = True
	if iOld != barb and gc.getPlayer(iOld).isHuman() and iNew != iOld:
		if iNew == barb:
			who = "the Hellspawn"
		else:
			who = gc.getPlayer(iNew).getCivilizationShortDescription(0)
		if chronLog(iOld, "citylost", name, who, st):
			done = True
	if done:
		putState(st)

def chronTech(iPlayer, iTech):
	"A human learned a technology: the first one of each era, and the mod's own three, are written down."
	st = getState()
	d = chronData(st, iPlayer)
	info = gc.getTechInfo(iTech)
	era = info.getEra()
	changed = False
	if era > d['era']:
		d['era'] = era
		changed = True
		if era > 0:
			eraName = gc.getEraInfo(era).getDescription()
			if not eraName.endswith("Era"):
				eraName = eraName + " Era"
			if chronLog(iPlayer, "era", eraName, "", st):
				changed = True
	k = CHRON_TECHS.get(info.getType())
	if k is not None:
		if chronLog(iPlayer, k, "", "", st):
			changed = True
	if changed:
		putState(st)

def chronRitual(st, iPlayer, key, name):
	"A human's first casting of each ritual."
	d = chronData(st, iPlayer)
	if key == "final" or key in d['rit']:
		return
	d['rit'].append(key)
	chronLog(iPlayer, "ritual", name, "", st)

_wonderMemo = {}

def chronIsWonder(iBuilding, info, name):
	"True for a world wonder (not a corporation headquarters or a religion's shrine). Worked out once per building."
	v = _wonderMemo.get(iBuilding)
	if v is None:
		v = 0
		try:
			if name not in CORP_HQS:
				v = 1
				try:
					if info.getHolyCity() != -1 or info.getFoundsCorporation() != -1:
						v = 0
				except:
					pass
				if v == 1 and gc.getBuildingClassInfo(info.getBuildingClassType()).getMaxGlobalInstances() == -1:
					v = 0
		except:
			v = 0
		_wonderMemo[iBuilding] = v
	return v == 1

_shrineMemo = {}

def chronIsShrine(iBuilding, info, name):
	"True for a religion's shrine (one in the world for each religion). Worked out once per building."
	v = _shrineMemo.get(iBuilding)
	if v is None:
		v = 0
		try:
			if name not in CORP_HQS and info.getHolyCity() != -1 and info.getFoundsCorporation() == -1:
				if gc.getBuildingClassInfo(info.getBuildingClassType()).getMaxGlobalInstances() != -1:
					v = 1
		except:
			v = 0
		_shrineMemo[iBuilding] = v
	return v == 1

def chronBuilding(pCity, iBuilding, info, name, iOwner):
	"Wonders and the mod's own big buildings."
	special = CHRON_BUILDINGS.get(name)
	if special is None:
		if not chronIsWonder(iBuilding, info, name):
			if gc.getPlayer(iOwner).isHuman() and chronIsShrine(iBuilding, info, name):
				st = getState()
				throneWonder(st, iOwner)
				putState(st)
			return
	st = getState()
	done = False
	if (special is None or special == "doomforge" or special == "bastion" or special == "oath") and gc.getPlayer(iOwner).isHuman():
		throneWonder(st, iOwner)
		done = True
	if gc.getPlayer(iOwner).isHuman():
		d = st['chron'].get(iOwner)
		if d is not None and d.get('mode', 0) > 0:
			if special is None:
				done = chronLog(iOwner, "wonder", info.getDescription(), pCity.getName(), st)
			else:
				if special == "shrine" or special == "altar":
					seen = d.setdefault('seen', [])
					if special in seen:
						return
					seen.append(special)
					done = True
				if chronLog(iOwner, special, pCity.getName(), "", st):
					done = True
	elif special is None:
		who = gc.getPlayer(iOwner).getCivilizationShortDescription(0)
		for h in humanPlayers():
			try:
				if not gc.getTeam(gc.getPlayer(h).getTeam()).isHasMet(gc.getPlayer(iOwner).getTeam()):
					continue
			except:
				continue
			if chronLog(h, "rivalwonder", info.getDescription(), who, st):
				done = True
	if done:
		putState(st)

# ---------------------------------------------------------------- the Throne Room (6.1)
# A cosmetic hall that only ever grows. Five parts, each upgraded up to three times. The first upgrade comes
# when Stonecraft is learned, later ones from wonders, Golden Ages and celebrating cities, one per cooldown.
THRONE_TECH = "TECH_MASONRY"
THRONE_KEYS = ["throne", "rug", "walls", "columns", "decor"]
THRONE_TITLES = ["The Throne", "The Rug", "The Walls", "The Columns", "The Decorations"]
THRONE_STAGES = [
	["a rough rock", "a wooden chair", "a modest throne", "a lavish throne"],
	["a bare stone floor", "a reed mat", "a woven rug", "a royal carpet", "a royal carpet on a gold inlaid floor"],
	["rough stone", "whitewashed plaster", "hung tapestries", "carved and gilded panels", "a skylight open to the stars"],
	["nothing", "wooden posts", "plain stone pillars", "gilded marble columns wound with gold vines"],
	["nothing", "torches", "braziers", "chandeliers, statues and trophies", "a floating glass chandelier, more wall emblems and tall banners"]]
THRONE_MAX = [3, 4, 4, 3, 4]
THRONE_TOTAL = 18
# an upgrade is earned at each of these counts, and then at every STEP-th one after the last, for ever
THRONE_WONDERS = (1, 2, 3, 5, 8, 12, 16)
THRONE_WONDER_STEP = 4
THRONE_GOLDEN = (1, 2, 3, 5, 8, 12, 15)
THRONE_GOLDEN_STEP = 3
THRONE_JOY = (1, 2, 4, 7, 11, 15, 20)
THRONE_JOY_STEP = 5
THRONE_PILGRIMS = 4        # pilgrims that arrive for each upgrade earned once the room is complete
THRONE_PILGRIMS_MAX = 40   # no more are added to the room after this many
THRONE_GIFT = 500          # crowns they leave
THRONE_COOLDOWN = {'GAMESPEED_QUICK': 3, 'GAMESPEED_NORMAL': 5, 'GAMESPEED_EPIC': 7, 'GAMESPEED_MARATHON': 12}
THRONE_WHY = {
	'first': "Stonecraft has given your people the means to build, and they have turned their hands to the one room every ruler needs. For now it is a bare hall with a rock for a seat, but it is yours, and it will grow as your realm does. The Throne Room button now appears beside your advisors.\n\nYour people are celebrating your rule and have come together to improve it.",
	'wonder': "A new wonder stands in your realm, and your people are celebrating your rule. They have come together to improve your throne room.",
	'goldenage': "Your realm basks in a Golden Age, and your people are celebrating your rule. They have come together to improve your throne room.",
	'joy': "Your cities are celebrating, and your people have come together to improve your throne room in your honor.",
	'legacy': "The Ley itself has stirred your people, and they have come together to improve your throne room.",
	'ley': "A new Ley Well now sends its power to your capital, and your people are celebrating. They have come together to improve your throne room."}

def throneData(st, iPlayer):
	d = st['throne'].get(iPlayer)
	if d is None:
		d = {'on': 0, 'lv': [0, 0, 0, 0, 0], 'q': [], 'last': -999, 'earned': 0, 'wond': 0, 'ga': 0, 'joy': 0,
		     'hold': 0, 'hero': 0, 'wells': [], 'pil': 0}
		st['throne'][iPlayer] = d
	return d

def hasThroneRoom(iPlayer):
	"True once the player has the Throne Room (shows its button)."
	try:
		st = peekState()
		if st is None:
			return False
		d = st.get('throne', {}).get(iPlayer)
		if d is None:
			return False
		return d.get('on', 0) > 0
	except:
		return False

def hasProphecyAdvisor(iPlayer):
	"True once the Twin Paths note has been shown (shows the Prophecy Advisor button). Never in Unbowed (no prophecy victories there)."
	try:
		if isUnbowed():
			return False
		st = peekState()
		if st is None:
			return False
		return st.get('tpnote', {}).get(iPlayer, 0) > 0 or st.get('cenote', {}).get(iPlayer, 0) > 0     # 12.8: or the Mythologies of the End note
	except:
		return False

# ---------------------------------------------------------------- Emberfall (the card game)
# The rules live in EmberfallLogic_6.py and the screen in CvEmberfallAdvisor_6.py. Nothing here runs on turn start:
# the opponent list is worked out when the screen opens, the wager is settled when a game ends, and upgrades are counted when a tribal
# village is opened, an Elder Artifact, Mudder's Hut or Tithe Post is finished, or one of your first wonders is built.
_emberOn = {}

EMBER_CAP = 6   # most upgrades each source can give: villages, each of the three buildings (to the 7-10s) and wonders (to the 6s)
EMBER_SOURCES = ['village', 'tithe', 'hut', 'artifact', 'wonder']
EMBER_BUILDINGS = {'BUILDING_THE_TITHE_POST': 'tithe', 'BUILDING_MUDDERS_HUT': 'hut', 'BUILDING_ELDER_ARTIFACT': 'artifact'}
EMBER_SOURCE_NAMES = {'village': "tribal villages", 'tithe': "Tithe Posts", 'hut': "Mudder's Huts", 'artifact': "Elder Artifacts", 'wonder': "wonders"}

EMBER_INTRO_VILLAGE = "Among the village's gifts is a worn card from Emberfall, a game the tribes play by firelight."
EMBER_INTRO_OTHER = "Word has reached your court of Emberfall, a game the tribes play by firelight."
EMBER_INTRO_BODY = (" Each player draws cards from their own deck into a pot, and banks it before its Heat passes a limit set by the cards on top of "
	"the rival's deck. Cards of the same suit double and triple each other's worth, and the rulers you meet will wager crowns on a game.\n\n"
	"The Emberfall advisor button (the fan of cards, in the advisor row at the top of the screen) is now open. Your cards are plain for now, "
	"but you can upgrade one card from 7 to 10 right away, and every tribal village you find gives you another.")

def hasEmberfall(iPlayer):
	"True once the Emberfall button is open for the player (after the first tribal village, or any other source of an upgrade). Remembered once true."
	if _emberOn.get(iPlayer):
		return True
	try:
		d = emberData(getState())
		if d.get('unlock') or d.get('games', 0) > 0:
			_emberOn[iPlayer] = 1
			return True
	except:
		pass
	return False

def emberData(st):
	d = st.get('emberfall')
	if not d or 'won' not in d:
		d = {'seed': 0, 'won': {}, 'deck': None, 'games': 0}
		st['emberfall'] = d
	if not d['seed']:
		d['seed'] = (int(time.time()) % 900000) + 1000
	if 'src' not in d:
		d['src'] = {}
	if 'up7' not in d:
		d['up7'] = []
	if 'up6' not in d:
		d['up6'] = []
	if 'unlock' not in d:
		d['unlock'] = 0
	if 'rec' not in d:
		d['rec'] = {}
	if 'aiwon' not in d:
		d['aiwon'] = {}
	if 'master' not in d:
		# the Master of Embers: state 0 not due, 1 coming (on turn 'due'), 2 has arrived (in the lobby from then on)
		d['master'] = {'state': 0, 'due': 0, 'rec': [0, 0, 0], 'played': 0, 'card': 0, 'start': 0}
	if 'trophy' not in d:
		d['trophy'] = 0
	return d

def emberLeaderType(iAI):
	try:
		return gc.getLeaderHeadInfo(gc.getPlayer(iAI).getLeaderType()).getType()
	except:
		return ""

def emberProfile(d, iAI):
	"(style number, deck seed) of a computer civ. Fixed for each leader (the same in every game); a leader the table does not list gets one worked out from the game seed."
	import EmberfallLogic_6 as EF
	lt = emberLeaderType(iAI)
	style = EF.leader_style(lt)
	if style >= 0:
		return (style, EF.leader_seed(lt))
	seed = d['seed'] + iAI * 101
	style = int(EF.random.Random(seed).random() * 5)
	if style > 4:
		style = 4
	return (style, seed)

def emberReady(d):
	"(upgrades ready for the 7-10s, upgrades ready for the 6s)"
	src = d['src']
	t7 = 0
	for k in ('village', 'tithe', 'hut', 'artifact'):
		t7 = t7 + min(EMBER_CAP, src.get(k, 0))
	t6 = min(EMBER_CAP, src.get('wonder', 0))
	r7 = t7 - len(d['up7'])
	r6 = t6 - len(d['up6'])
	if r7 < 0:
		r7 = 0
	if r6 < 0:
		r6 = 0
	return (r7, r6)

def emberUpgradeInfo(iPlayer):
	"What the deck builder shows: the cards upgraded so far and the upgrades still to spend."
	d = emberData(getState())
	(r7, r6) = emberReady(d)
	up7 = [(int(c[0]), int(c[1])) for c in d['up7']]
	up6 = [(int(c[0]), int(c[1])) for c in d['up6']]
	src = {}
	for k in EMBER_SOURCES:
		src[k] = min(EMBER_CAP, d['src'].get(k, 0))
	return {'up7': up7, 'up6': up6, 'ready7': r7, 'ready6': r6, 'src': src}

def emberMods(iPlayer):
	"The human's card rules: plain cards, apart from the upgrades earned."
	import EmberfallLogic_6 as EF
	d = emberData(getState())
	up7 = {}
	for c in d['up7']:
		up7[(int(c[0]), int(c[1]))] = 1
	up6 = []
	for c in d['up6']:
		up6.append((int(c[0]), int(c[1])))
	return EF.make_mods(up7, up6)

def emberUpgrade(iPlayer, card):
	"Spend one upgrade on a card (a 7-10 uses an upgrade from villages and buildings, a 6 uses one from wonders). True if it was spent."
	try:
		st = getState()
		d = emberData(st)
		c = (int(card[0]), int(card[1]))
		(r7, r6) = emberReady(d)
		if c[0] < 0 or c[0] > 5:
			return False
		if c[1] >= 7 and c[1] <= 10:
			if r7 <= 0 or c in d['up7']:
				return False
			d['up7'].append(c)
		elif c[1] == 6:
			if r6 <= 0 or c in d['up6']:
				return False
			d['up6'].append(c)
		else:
			return False
		masterCheckDue(d)
		putState(st)
		return True
	except:
		logError("emberUpgrade")
	return False

def emberGrant(iPlayer, source, where=""):
	"One more upgrade from a source (up to EMBER_CAP for each). The first one of all opens the button and shows the explanation; later ones are a message on the screen."
	try:
		if not gc.getPlayer(iPlayer).isHuman():
			return
		st = getState()
		d = emberData(st)
		n = d['src'].get(source, 0)
		if n >= EMBER_CAP:
			fadeMessage(iPlayer, "Emberfall: you have had every upgrade %s can give." % EMBER_SOURCE_NAMES.get(source, source))
			return
		d['src'][source] = n + 1
		first = 0
		if not d['unlock']:
			d['unlock'] = 1
			first = 1
		putState(st)
		_emberOn[iPlayer] = 1
		try:
			CyInterface().setDirty(InterfaceDirtyBits.MiscButtons_DIRTY_BIT, True)
		except:
			pass
		if first:
			intro = EMBER_INTRO_OTHER
			if source == 'village':
				intro = EMBER_INTRO_VILLAGE
			throneNote(st, iPlayer, "A Card in the Ashes\n\n" + intro + EMBER_INTRO_BODY)
		elif source == 'village':
			fadeMessage(iPlayer, "The tribal village also holds an Emberfall card. You can upgrade another card.")
		elif source == 'wonder':
			fadeMessage(iPlayer, "Your people celebrate the wonder with a game of Emberfall. You can upgrade one of your 6 cards.")
		else:
			fadeMessage(iPlayer, "%s: you can upgrade another Emberfall card." % where)
	except:
		logError("emberGrant")

def emberBuilt(pCity, iBuilding, info, name, iOwner):
	"A finished building: one of the three Emberfall buildings, or one of the first six wonders, gives an upgrade."
	try:
		if not gc.getPlayer(iOwner).isHuman():
			# a computer civ's wonder upgrades one of its 6s (counted here, used when a game starts)
			if chronIsWonder(iBuilding, info, name):
				st = getState()
				d = emberData(st)
				n = d['aiwon'].get(iOwner, 0)
				if n < EMBER_CAP:
					d['aiwon'][iOwner] = n + 1
					putState(st)
			return
		src = EMBER_BUILDINGS.get(name)
		if src is not None:
			emberGrant(iOwner, src, info.getDescription())
			return
		if chronIsWonder(iBuilding, info, name):
			emberGrant(iOwner, 'wonder', "")
	except:
		logError("emberBuilt")

def emberDeck(iPlayer):
	"The player's saved deck (a list of (suit, value)), or the default one."
	import EmberfallLogic_6 as EF
	try:
		st = getState()
		d = emberData(st)
		deck = d.get('deck')
		if deck:
			deck = [(int(c[0]), int(c[1])) for c in deck]
			if EF.valid_deck(deck, d['master']['card'] > 0):
				return deck
	except:
		logError("emberDeck")
	return EF.default_deck()

def emberSaveDeck(iPlayer, deck):
	"Keep a deck (any number of cards, so a half-built deck is remembered too)."
	try:
		st = getState()
		d = emberData(st)
		d['deck'] = [(int(c[0]), int(c[1])) for c in deck]
		putState(st)
	except:
		logError("emberSaveDeck")

def emberOpponents(iPlayer):
	"Everything the lobby shows: one entry for each civ you have met."
	import EmberfallLogic_6 as EF
	st = getState()
	d = emberData(st)
	if not d.get('seeded'):
		d['seeded'] = 1
		putState(st)
	me = gc.getPlayer(iPlayer)
	team = gc.getTeam(me.getTeam())
	era = me.getCurrentEra()
	cap = EF.era_cap(era)
	eraName = gc.getEraInfo(era).getDescription()
	myGold = me.getGold()
	rows = []
	m = d['master']
	if m['state'] >= 2:
		rec = m['rec']
		rows.append({'id': MASTER_ID, 'name': MASTER_NAME, 'civ': "a wanderer", 'war': False, 'gold': 0, 'room': 0, 'won': 0,
		             'style': EF.STYLES[EF.MASTER_STYLE], 'maxWager': 0, 'upg': EF.count_upgrades(None, EF.master_deck()),
		             'rec': (rec[0], rec[1], rec[2], 0), 'master': True})
	for i in range(gc.getMAX_CIV_PLAYERS()):
		if i == iPlayer:
			continue
		o = gc.getPlayer(i)
		if not o.isAlive() or o.isBarbarian() or o.isMinorCiv():
			continue
		if not team.isHasMet(o.getTeam()):
			continue
		won = d['won'].get(i, {}).get(era, 0)
		room = cap - won
		if room < 0:
			room = 0
		(style, seed) = emberProfile(d, i)
		war = team.isAtWar(o.getTeam())
		(aiMods, upg) = EF.comp_mods(EF.ai_deck(seed, style), style, seed, o.getCurrentEra(), d['aiwon'].get(i, 0))
		rec = d['rec'].get(i)
		if rec:
			rec = (rec[0], rec[1], rec[2], rec[3])
		rows.append({'id': i, 'name': o.getName(), 'civ': o.getCivilizationShortDescription(0), 'war': war,
		             'gold': o.getGold(), 'room': room, 'won': won, 'style': EF.STYLES[style],
		             'maxWager': EF.wager_limits(myGold, o.getGold(), room), 'upg': upg, 'rec': rec})
	(r7, r6) = emberReady(d)
	myDeck = emberDeck(iPlayer)
	myUp = EF.count_upgrades(emberMods(iPlayer), myDeck)
	start = 0
	if m.get('start'):
		# "Take the challenge" was clicked: the screen opens straight onto the table against him
		m['start'] = 0
		putState(st)
		start = 1
	return {'rows': rows, 'cap': cap, 'era': eraName, 'gold': myGold, 'ready7': r7, 'ready6': r6, 'myUp': myUp,
	        'card': m['card'], 'masterStart': start}

def emberSetup(iPlayer, iAI):
	"The computer civ's deck and bank target for a new game (the same deck every game against that leader), and your card rules."
	import EmberfallLogic_6 as EF
	st = getState()
	d = emberData(st)
	if iAI == MASTER_ID:
		seed = (d['seed'] * 7 + d.get('games', 0) * 13 + 4441) % 1000003
		return {'deck': EF.master_deck(), 'target': 17.0, 'style': EF.STYLES[EF.MASTER_STYLE], 'styleNum': EF.MASTER_STYLE,
		        'seed': seed, 'mods': emberMods(iPlayer), 'aiMods': None}
	(style, seed) = emberProfile(d, iAI)
	deck = EF.ai_deck(seed, style)
	(aiMods, upg) = EF.comp_mods(deck, style, seed, gc.getPlayer(iAI).getCurrentEra(), d['aiwon'].get(iAI, 0))
	return {'deck': deck, 'target': EF.ai_bank_target(style, seed), 'style': EF.STYLES[style], 'styleNum': style,
	        'seed': (seed * 31 + d.get('games', 0)) % 1000003, 'mods': emberMods(iPlayer), 'aiMods': aiMods}

def emberSettle(iPlayer, iAI, wager, winner):
	"Move the crowns when a game ends. winner: 0 you, 1 them, -1 a draw. Returns the line to show."
	import EmberfallLogic_6 as EF
	st = getState()
	d = emberData(st)
	d['games'] = d.get('games', 0) + 1
	if iAI == MASTER_ID:
		return masterSettle(st, d, iPlayer, winner)
	me = gc.getPlayer(iPlayer)
	o = gc.getPlayer(iAI)
	text = ""
	net = 0
	if wager > 0 and winner >= 0:
		era = me.getCurrentEra()
		if winner == 0:
			amt = wager
			if amt > o.getGold():
				amt = o.getGold()
			if amt < 0:
				amt = 0
			me.changeGold(amt)
			o.changeGold(-amt)
			net = amt
			byEra = d['won'].setdefault(iAI, {})
			byEra[era] = byEra.get(era, 0) + amt
			if amt == 1:
				text = "You win 1 crown from %s." % o.getName()
			else:
				text = "You win %d crowns from %s." % (amt, o.getName())
		else:
			amt = wager
			if amt > me.getGold():
				amt = me.getGold()
			if amt < 0:
				amt = 0
			me.changeGold(-amt)
			o.changeGold(amt)
			net = -amt
			byEra = d['won'].setdefault(iAI, {})
			left = byEra.get(era, 0) - amt
			if left < 0:
				left = 0
			byEra[era] = left
			if amt == 1:
				text = "You lose 1 crown to %s." % o.getName()
			else:
				text = "You lose %d crowns to %s." % (amt, o.getName())
	elif winner == 0:
		text = "You win."
	elif winner == 1:
		text = "%s wins." % o.getName()
	else:
		text = "A draw."
	# the record against this ruler: wins, losses, draws (fun games too) and the crowns won minus the crowns lost
	rec = d['rec'].get(iAI)
	if not rec:
		rec = [0, 0, 0, 0]
	if winner == 0:
		rec[0] = rec[0] + 1
	elif winner == 1:
		rec[1] = rec[1] + 1
	else:
		rec[2] = rec[2] + 1
	rec[3] = rec[3] + net
	d['rec'][iAI] = rec
	masterCheckDue(d)
	trophyCheck(st, d, iPlayer)
	putState(st)
	return text

# ---------------------------------------------------------------- the Master of Embers (9.0)
# Once a game, when you have spent 10 Emberfall upgrades and won 3 games against rulers, a wandering master arrives 5 to 20 turns later
# and challenges you. Turning him down costs nothing: he waits in the Emberfall lobby. Your first game against him (from the window or
# the lobby) is the one that counts: win and every city is happier (+1) for 20 turns, lose (or draw) and every city is unhappier (-1).
# The first time you beat him he gives you the Master's Ember. His games keep their own record, shown in the lobby.
# Nothing runs at turn start but one comparison of the turn number, and only after he is due.
MASTER_ID = -5
MASTER_NAME = "The Master of Embers"
MASTER_UPGRADES = 10
MASTER_WINS = 3
MASTER_DELAY = (5, 20)
MASTER_HAPPY = 1
MASTER_HAPPY_TURNS = 20

MASTER_TITLE = "A Challenger in the Courtyard"
MASTER_BODY = ("A traveler in a scorched cloak has walked through the gate and set a worn deck on the courtyard stones. \"They call me the "
	"Master of Embers,\" he says. \"I have never left a table with my pot unburned. Sit, ruler, and play.\"\n\n"
	"The court watches in silence. Your first game against him will decide how the people feel: win, and every city gains +1 happy "
	"for 20 turns; lose, and every city suffers -1 happy for 20 turns.")
MASTER_DECLINE = ("He bows, tucks his deck inside his cloak, and says he will wait nearby until you are ready. There is no penalty.\n\n"
	"He waits in the Emberfall lobby.")
MASTER_WIN_FIRST = ("\"A well-played game,\" says the Master of Embers, gathering his cards. \"The ash favored you today.\" The courtyard "
	"cheers, and every city gains +1 happy for 20 turns. He slides one card across the stones to you: The Master's Ember. "
	"\"Keep it. I have another. I'll be nearby if you ever want to play again.\"")
MASTER_LOSE_FIRST = ("\"A well-played game,\" says the Master of Embers, gathering his cards. \"The ash was kinder to me this time.\" "
	"The court mutters, and every city suffers -1 happy for 20 turns. \"Come find me when your deck is stronger. I'll be nearby if "
	"you want to try again.\"")
MASTER_CARD_LATER = "He slides one card across the stones: The Master's Ember. \"Keep it. I have another.\""

def emberWins(d):
	"Games won against rulers (fun games too)."
	n = 0
	for k in d['rec'].keys():
		try:
			n = n + int(d['rec'][k][0])
		except:
			pass
	return n

def masterCheckDue(d):
	"After a game or a spent upgrade: once both conditions are met, the Master is set to arrive 5 to 20 turns later (once a game)."
	try:
		m = d['master']
		if m['state'] != 0:
			return
		if len(d['up7']) + len(d['up6']) < MASTER_UPGRADES or emberWins(d) < MASTER_WINS:
			return
		m['state'] = 1
		lo = MASTER_DELAY[0]
		hi = MASTER_DELAY[1]
		m['due'] = gc.getGame().getGameTurn() + lo + gc.getGame().getSorenRandNum(hi - lo + 1, "ffhl master")
	except:
		logError("masterCheckDue")

def masterTurn(iPlayer):
	"Start of a human turn: if the Master is due, he walks into the courtyard (one window)."
	st = getState()
	d = st.get('emberfall')
	if not d or 'master' not in d:
		return
	m = d['master']
	if m['state'] != 1 or gc.getGame().getGameTurn() < m['due']:
		return
	if iPlayer in st['evctx']:
		return      # another window is waiting; he comes next turn
	st['evctx'][iPlayer] = {'key': 'master', 'opts': ['accept', 'decline'], 'turn': gc.getGame().getGameTurn()}
	if not showEventPopup(iPlayer, MASTER_TITLE, MASTER_BODY, ["Take the challenge", "Not today"]):
		del st['evctx'][iPlayer]
		putState(st)
		return
	m['state'] = 2
	chronLog(iPlayer, "master_arrives", "", "", st)
	putState(st)

def masterResolve(st, iPlayer, opt):
	"The answer to the Master's challenge."
	d = emberData(st)
	m = d['master']
	m['state'] = 2
	if opt == 'accept':
		m['start'] = 1
		try:
			if iPlayer == gc.getGame().getActivePlayer():      # 12.0 multiplayer: only on that player's screen
				import CvScreensInterface
				CvScreensInterface.showEmberfallAdvisor()
		except:
			logError("masterResolve open")
		return ""
	return MASTER_DECLINE

def masterSettle(st, d, iPlayer, winner):
	"A game against the Master is over. Returns the text to show."
	m = d['master']
	rec = m['rec']
	if winner == 0:
		rec[0] = rec[0] + 1
	elif winner == 1:
		rec[1] = rec[1] + 1
	else:
		rec[2] = rec[2] + 1
	text = ""
	if not m['played']:
		m['played'] = 1
		amount = -MASTER_HAPPY
		if winner == 0:
			amount = MASTER_HAPPY
		for c in cityList(iPlayer):
			addTimer(st, iPlayer, c.getID(), amount, MASTER_HAPPY_TURNS)
		if winner == 0:
			m['card'] = 1
			text = MASTER_WIN_FIRST
			chronLog(iPlayer, "master_win", "", "", st)
		else:
			text = MASTER_LOSE_FIRST
			chronLog(iPlayer, "master_loss", "", "", st)
	elif winner == 0:
		text = "You win."
		if not m['card']:
			m['card'] = 1
			text = "You win. " + MASTER_CARD_LATER
	elif winner == 1:
		text = "The Master of Embers wins."
	else:
		text = "A draw."
	trophyCheck(st, d, iPlayer)
	putState(st)
	return text

# ---------------------------------------------------------------- the Emberfall trophy (9.0)
# A trophy stands in the Throne Room once you have at least 3 wins and a win rate of at least 50% (draws count as games not won)
# against every ruler still in the game and against the Master of Embers, all at the same time. Once there, it stays.
# Checked when an Emberfall game ends and when the Throne Room opens, never at turn start.
TROPHY_WINS = 3

def trophyRecOk(rec):
	try:
		w = int(rec[0])
		games = w + int(rec[1]) + int(rec[2])
		return w >= TROPHY_WINS and w * 2 >= games
	except:
		return False

def trophyCheck(st, d, iPlayer):
	"Give the trophy if every living ruler and the Master pass. True if it was given now."
	try:
		if d['trophy'] or d['master']['state'] < 2 or not trophyRecOk(d['master']['rec']):
			return False
		n = 0
		for i in range(gc.getMAX_CIV_PLAYERS()):
			if i == iPlayer:
				continue
			o = gc.getPlayer(i)
			if not o.isAlive() or o.isBarbarian() or o.isMinorCiv():
				continue
			if not trophyRecOk(d['rec'].get(i)):
				return False
			n = n + 1
		if n == 0:
			return False
		d['trophy'] = 1
		chronLog(iPlayer, "trophy", "", "", st)
		return True
	except:
		logError("trophyCheck")
	return False

def throneCooldown():
	"Turns between upgrades: 5 on Normal speed (3 Quick, 7 Epic, 12 Marathon)."
	try:
		return THRONE_COOLDOWN.get(gc.getGameSpeedInfo(gc.getGame().getGameSpeedType()).getType(), 5)
	except:
		return 5

def throneNext(last, tiers, step):
	"The next count (after 'last') at which an upgrade is earned."
	for t in tiers:
		if t > last:
			return t
	return tiers[-1] + ((last - tiers[-1]) // step + 1) * step

def throneHit(n, tiers, step):
	return n in tiers or (n > tiers[-1] and (n - tiers[-1]) % step == 0)

def throneNote(st, iPlayer, text):
	"A window for the player, kept in the state we already hold (queued if it is not their turn)."
	try:
		if USE_POPUPS and not isPlayersTurn(iPlayer):
			st['msgq'].setdefault(iPlayer, []).append((text, -1, -1))
		elif USE_POPUPS:
			popup(iPlayer, text)
		else:
			fadeMessage(iPlayer, text)
	except:
		logError("throneNote")

def throneEarn(st, iPlayer, d, why):
	"One more upgrade earned. It waits in the queue. With the room complete it brings pilgrims and a gift instead."
	if d['earned'] >= THRONE_TOTAL:
		pil = d.get('pil', 0)
		if pil < THRONE_PILGRIMS_MAX:
			d['pil'] = min(THRONE_PILGRIMS_MAX, pil + THRONE_PILGRIMS)
		gc.getPlayer(iPlayer).changeGold(THRONE_GIFT)
		throneNote(st, iPlayer, "Pilgrims from afar toured your lavish throne room, and left a gift of %d crowns." % THRONE_GIFT)
		return True
	d['earned'] = d['earned'] + 1
	d['q'].append(why)
	return True

def throneWait(d):
	"Turns left before the next upgrade can be made (0 = ready)."
	left = d['last'] + throneCooldown() - gc.getGame().getGameTurn()
	if left < 0:
		left = 0
	return left

def throneWonder(st, iPlayer):
	d = throneData(st, iPlayer)
	d['wond'] = d['wond'] + 1
	if throneHit(d['wond'], THRONE_WONDERS, THRONE_WONDER_STEP):
		throneEarn(st, iPlayer, d, 'wonder')

def throneGolden(iPlayer):
	st = getState()
	d = throneData(st, iPlayer)
	d['ga'] = d['ga'] + 1
	if throneHit(d['ga'], THRONE_GOLDEN, THRONE_GOLDEN_STEP):
		throneEarn(st, iPlayer, d, 'goldenage')
	putState(st)

def throneHero(st, iPlayer, side):
	"The first hero you recruit joins your court; the other never shows here."
	d = throneData(st, iPlayer)
	if d['hero'] == 0:
		if side == 'evil':
			d['hero'] = 2
		else:
			d['hero'] = 1

def throneInfo(iPlayer):
	"Everything the Throne Room screen draws."
	st = getState()
	d = throneData(st, iPlayer)
	trophy = 0
	try:
		e = st.get('emberfall')
		if e and 'master' in e:
			if not e.get('trophy') and trophyCheck(st, e, iPlayer):
				putState(st)
			trophy = e.get('trophy', 0)
	except:
		logError("throneInfo trophy")
	c = st['chron'].get(iPlayer)
	scribe = 0
	if c is not None:
		scribe = c.get('mode', 0)
	return {'lv': list(d['lv']), 'queue': len(d['q']), 'wait': throneWait(d), 'hold': d['hold'], 'scribe': scribe,
	        'hero': d['hero'], 'wells': list(d['wells']), 'earned': d['earned'], 'cool': throneCooldown(), 'pil': d.get('pil', 0),
	        'celebNow': d.get('celebNow', 0), 'joyTotal': d.get('joyTotal', d['joy']), 'joyNext': throneNext(d['joy'], THRONE_JOY, THRONE_JOY_STEP),
	        'trophy': trophy}

def throneApply(st, iPlayer, part):
	"Upgrade one part with the oldest waiting upgrade. Returns the text to show, or None if it cannot be done."
	d = throneData(st, iPlayer)
	if part < 0 or part >= len(THRONE_KEYS) or not d['q'] or d['lv'][part] >= THRONE_MAX[part]:
		return None
	d['q'].pop(0)
	d['lv'][part] = d['lv'][part] + 1
	d['last'] = gc.getGame().getGameTurn()
	d['hold'] = 0
	lv = d['lv'][part]
	text = "Your people go to work. %s is now %s." % (THRONE_TITLES[part], THRONE_STAGES[part][lv])
	text = text[0:1].upper() + text[1:]
	if lv == THRONE_MAX[part]:
		chronLog(iPlayer, "tmax_" + THRONE_KEYS[part], "", "", st)
		text = text + "\n\nThis part of the Throne Room is complete."
	return text

def throneChoose(iPlayer, part):
	"A click on the Throne Room screen (for an upgrade you chose to decide on later)."
	try:
		st = getState()
		d = throneData(st, iPlayer)
		if not d['q'] or throneWait(d) > 0:
			return None
		text = throneApply(st, iPlayer, part)
		ctx = st['evctx'].get(iPlayer)
		if text and ctx is not None and ctx.get('key') == 'throne':
			del st['evctx'][iPlayer]
		putState(st)
		return text
	except:
		logError("throneChoose")
	return None

def throneResolve(st, iPlayer, ctx, opt):
	d = throneData(st, iPlayer)
	if opt == 'later':
		d['hold'] = 1
		d['holdturn'] = gc.getGame().getGameTurn()
		return "Your people set down their tools for now. The improvement waits for you, and you can choose it from the Throne Room screen."
	try:
		part = THRONE_KEYS.index(opt)
	except:
		return ""
	text = throneApply(st, iPlayer, part)
	if text is None:
		return "There is nothing more to improve there."
	return text

def throneAsk(st, iPlayer, d, force):
	"Open the choice window for the next waiting upgrade. Returns True if it was shown. 'force' is a click on IMPROVE."
	now = gc.getGame().getGameTurn()
	ctx = st['evctx'].get(iPlayer)
	if ctx is not None and ctx.get('key') == 'throne' and (force or now - ctx.get('turn', -99) >= EVENT_EXPIRE):
		del st['evctx'][iPlayer]
		ctx = None
	if ctx is not None:
		return False
	opts = []
	labels = []
	i = 0
	while i < len(THRONE_KEYS):
		if d['lv'][i] < THRONE_MAX[i]:
			opts.append(THRONE_KEYS[i])
			labels.append(THRONE_TITLES[i])
		i = i + 1
	if not opts:
		return False
	opts.append('later')
	labels.append("Decide later")
	body = THRONE_WHY.get(d['q'][0], THRONE_WHY['joy'])
	if d['q'][0] == 'first':
		body = body + " Which part shall they work on first?"
	else:
		body = body + " Which part shall they work on?"
	if len(d['q']) > 1:
		body = body + "\n\nMore improvements are waiting after this one."
	st['evctx'][iPlayer] = {'key': 'throne', 'opts': opts, 'turn': now}
	if showEventPopup(iPlayer, "Your Throne Room", body, labels):
		return True
	del st['evctx'][iPlayer]
	return False

def throneOffer(iPlayer):
	"The IMPROVE button on the Throne Room screen: open the choice window now (if an upgrade is ready)."
	try:
		st = getState()
		d = throneData(st, iPlayer)
		if not d['q'] or throneWait(d) > 0:
			return False
		ok = throneAsk(st, iPlayer, d, True)
		putState(st)
		return ok
	except:
		logError("throneOffer")
	return False

def throneTurn(iPlayer):
	"Start of a human turn: open the Throne Room after Stonecraft, count what has been earned, offer the next upgrade."
	st = getState()
	pPlayer = gc.getPlayer(iPlayer)
	if pPlayer.getNumCities() == 0:
		return
	d = throneData(st, iPlayer)
	changed = False
	if not d['on']:
		if not hasTech(iPlayer, THRONE_TECH):
			return
		d['on'] = 1
		d['q'].insert(0, 'first')
		d['earned'] = d['earned'] + 1
		chronLog(iPlayer, "throne_open", "", "", st)
		changed = True
		try:
			CyInterface().setDirty(InterfaceDirtyBits.MiscButtons_DIRTY_BIT, True)
		except:
			pass
	# cities celebrating (looked at every third turn): every city that starts a celebration counts once, they do not need to celebrate together
	if gc.getGame().getGameTurn() % 3 == 0:
		ids = []
		(c, it) = pPlayer.firstCity(False)
		while c:
			try:
				if c.isWeLoveTheDay():
					ids.append(c.getID())
			except:
				pass
			(c, it) = pPlayer.nextCity(it, False)
		before = d.get('celeb', [])
		fresh = 0
		for i in ids:
			if i not in before:
				fresh = fresh + 1
		if fresh > 0 or len(ids) != len(before):
			d['celeb'] = ids
			changed = True
		d['celebNow'] = len(ids)
		tot = d.get('joyTotal', d['joy']) + fresh
		if fresh > 0:
			d['joyTotal'] = tot
			changed = True
		nxt = throneNext(d['joy'], THRONE_JOY, THRONE_JOY_STEP)
		while tot >= nxt:
			d['joy'] = nxt
			throneEarn(st, iPlayer, d, 'joy')
			changed = True
			nxt = throneNext(d['joy'], THRONE_JOY, THRONE_JOY_STEP)
	# Ley Wells (a brazier, once lit, never goes out)
	try:
		owned = ownedWells(iPlayer)
		for k in owned.keys():
			if k not in d['wells']:
				d['wells'].append(k)
				changed = True
		# 10.10: the first time a Ley Well of each kind of source is joined to the capital, one upgrade (five at most)
		linked = d.setdefault('linked', [])
		if len(linked) < 5:
			cap = pPlayer.getCapitalCity()
			if cap is not None and not cap.isNone():
				for k in owned.keys():
					if k not in linked and wellConnected(cap, k):
						linked.append(k)
						throneEarn(st, iPlayer, d, 'ley')
						changed = True
	except:
		logError("throne wells")
	# a hero recruited before this version
	if d['hero'] == 0:
		if heroState(st, iPlayer, 'good') != 0:
			d['hero'] = 1
			changed = True
		elif heroState(st, iPlayer, 'evil') != 0:
			d['hero'] = 2
			changed = True
	# a window left on 'Decide later' comes back after one more cooldown
	if d['hold'] and gc.getGame().getGameTurn() - d.get('holdturn', -999) >= throneCooldown():
		d['hold'] = 0
		changed = True
	# the next upgrade
	if d['q'] and not d['hold'] and throneWait(d) == 0:
		if throneAsk(st, iPlayer, d, False):
			changed = True
	if changed:
		putState(st)

# ---------------------------------------------------------------- event manager
# ---------------------------------------------------------------- the reworked faiths (9.1)
# The base-game effects of the religious buildings are gone; each faith's temple, monastery, great building and shrine does its own
# thing (set in CIV4BuildingInfos.xml). The effects below need the mod: they run when something happens (a building is finished,
# a city grows or changes hands, a border grows, a sea improvement is built or lost, a fight ends, the counter crosses 20 or a
# multiple of 100) or every 5th turn at the start of a player's turn for the few cities that need it (Hollow Sun Ossuaries,
# Eternal Wheel temples, Wellspring temples).
FAITH_PREFIX = {'dawn': "CHRISTIAN", 'hollow': "ISLAMIC", 'well': "BUDDHIST", 'wheel': "HINDU", 'flame': "JEWISH",
                'scroll': "CONFUCIAN", 'tide': "TAOIST"}
def _fb(k, kind):
	return "BUILDING_%s_%s" % (FAITH_PREFIX[k], kind)
FAITH_TEMPLES = {}
for _k in FAITH_PREFIX.keys():
	FAITH_TEMPLES[_k] = _fb(_k, "TEMPLE")
FAITH_BASILICA = _fb('dawn', "SHRINE")
FAITH_HOLLOW_MONASTERY = _fb('hollow', "MONASTERY")
FAITH_OSSUARY = _fb('hollow', "CATHEDRAL")
FAITH_THRONE = _fb('hollow', "SHRINE")
FAITH_WELL_MONASTERY = _fb('well', "MONASTERY")
FAITH_CONFLUX = _fb('well', "CATHEDRAL")
FAITH_FONT = _fb('well', "SHRINE")
SHRINE_HOLY = "BUILDING_HOLY_SHRINE"
FAITH_DAWN_ARM = 20          # Dawnlight Temple: +1 happy while the counter is under this
FAITH_HOLLOW_STEP = 100      # Hollow Sun Temple: +1 happy for every this many on the counter
FAITH_WHEEL_POP = 4           # Eternal Wheel Temple: +1 happy for every this many citizens
FAITH_BASILICA_COUNTER = -10
FAITH_THRONE_COUNTER = 10
FAITH_KILL_CROWNS = 10       # Throne of the Hollow Sun: crowns for each enemy unit killed
FAITH_SHRINE_CROWNS = 2      # Basilica of the Dawn: crowns on each Holy Shrine
FAITH_OSSUARY_HAMMERS = 2    # per unhappy citizen
FAITH_EVERY = 5              # Ossuaries, Eternal Wheel and Wellspring temples are looked at every this many turns
FAITH_AEGIS_XP = 2           # Wellspring Monastery
FAITH_FONT_WELLS = 5         # Font of the Five Sources: Aegis III-V built there count this many more wells
FAITH_ASHBORN = "PROMOTION_ASH_FIGHTER"       # 10.17: Ashborn retired; the monastery gives Ash Fighter
FAITH_SEA = ("IMPROVEMENT_FISHING_BOATS", "IMPROVEMENT_WHALING_BOATS", "IMPROVEMENT_OFFSHORE_PLATFORM")

def faithOwns(iPlayer, name):
	try:
		b = iid(name)
		return b != -1 and gc.getPlayer(iPlayer).countNumBuildings(b) > 0
	except:
		return False

def faithBand(arm):
	"What the counter-based temple happiness depends on."
	return (arm < FAITH_DAWN_ARM, arm // FAITH_HOLLOW_STEP)

def faithCityPlots(c):
	"The plots of a city's area (21)."
	out = []
	for i in range(gc.getNUM_CITY_PLOTS()):
		p = c.getCityIndexPlot(i)
		if p is not None and not p.isNone():
			out.append(p)
	return out

def faithSources(st, c):
	"Mana sources inside the city's area that its owner holds."
	nodes = {}
	for xy in st['nodes']:
		nodes[(xy[0], xy[1])] = 1
	n = 0
	iOwner = c.getOwner()
	for p in faithCityPlots(c):
		if (p.getX(), p.getY()) in nodes and p.getOwner() == iOwner:
			n = n + 1
	return n

def faithSeaImps(c):
	ids = {}
	for name in FAITH_SEA:
		i = iid(name)
		if i != -1:
			ids[i] = 1
	n = 0
	iOwner = c.getOwner()
	for p in faithCityPlots(c):
		if p.getImprovementType() in ids and p.getOwner() == iOwner:
			n = n + 1
	return n

def faithHappyOf(st, c):
	"The temple happiness the mod gives this city."
	n = 0
	arm = st['arm']
	if hasBuilding(c, FAITH_TEMPLES['dawn']) and arm < FAITH_DAWN_ARM:
		n = n + 1
	if arm < FAITH_DAWN_ARM and hasCivic(c.getOwner(), DEVO_VIGIL):
		n = n + 1
	if hasBuilding(c, FAITH_TEMPLES['hollow']):
		n = n + arm // FAITH_HOLLOW_STEP
	if hasBuilding(c, FAITH_TEMPLES['well']):
		n = n + faithSources(st, c)
	if hasBuilding(c, FAITH_TEMPLES['wheel']):
		n = n + c.getPopulation() // FAITH_WHEEL_POP
	if hasBuilding(c, FAITH_TEMPLES['flame']) and hasBuildingClass(c, "BUILDINGCLASS_FORGE"):
		n = n + 1
	if hasBuilding(c, FAITH_TEMPLES['scroll']) and hasBuildingClass(c, "BUILDINGCLASS_COURTHOUSE"):
		n = n + 1
	if hasBuilding(c, FAITH_TEMPLES['tide']):
		n = n + faithSeaImps(c)
	if hasTraitName(c.getOwner(), "TRAIT_MULTIRACIAL") and faithsIn(c) >= 2:
		n = n + 1                 # 10.16: Many Peoples, +1 in a city with 2 or more faiths
	if hasBuilding(c, "BUILDING_HOLY_ROMAN_RATHAUS"):
		n = n + faithsIn(c)       # 10.6: Concordat Hall
	return n

def faithSync(st, c):
	"Bring the city's temple happiness up to date. True if it changed."
	if c is None or c.isNone():
		return False
	key = "%d:%d" % (c.getOwner(), c.getID())
	want = faithHappyOf(st, c)
	have = st['faithhap'].get(key, 0)
	if want == have:
		return False
	c.changeExtraHappiness(want - have)
	if want:
		st['faithhap'][key] = want
	else:
		del st['faithhap'][key]
	return True

def faithSyncPlayer(st, iPlayer):
	changed = False
	for c in cityList(iPlayer):
		if faithSync(st, c):
			changed = True
	return changed

def faithHasTemple(iPlayer):
	for k in FAITH_TEMPLES.keys():
		if faithOwns(iPlayer, FAITH_TEMPLES[k]):
			return True
	return False

def faithSyncAll(st):
	"Every player's cities (only when the counter crosses 20 or a multiple of 100, or after a game is loaded)."
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isAlive() and (faithHasTemple(i) or hasCivic(i, DEVO_VIGIL)):
			faithSyncPlayer(st, i)

def faithPlayerTurn(iPlayer):
	"""Every 5th turn, at the start of a player's turn: Hollow Sun Ossuaries (+2 hammers per unhappy citizen), Eternal Wheel temples
	(a city that shrank) and Wellspring temples (borders that changed). Only players who own those buildings do any work."""
	if gc.getGame().getGameTurn() % FAITH_EVERY != 0:
		return
	p = gc.getPlayer(iPlayer)
	oss = faithOwns(iPlayer, FAITH_OSSUARY)
	wheel = faithOwns(iPlayer, FAITH_TEMPLES['wheel'])
	well = faithOwns(iPlayer, FAITH_TEMPLES['well'])
	if not (oss or wheel or well):
		return
	st = None
	changed = False
	iOssClass = -1
	if oss:
		iOssClass = gc.getBuildingInfo(iid(FAITH_OSSUARY)).getBuildingClassType()
	for c in cityList(iPlayer):
		if oss and hasBuilding(c, FAITH_OSSUARY):
			c.setBuildingYieldChange(iOssClass, YieldTypes.YIELD_PRODUCTION, FAITH_OSSUARY_HAMMERS * c.angryPopulation(0))
		if (wheel and hasBuilding(c, FAITH_TEMPLES['wheel'])) or (well and hasBuilding(c, FAITH_TEMPLES['well'])):
			if st is None:
				st = getState()
			if faithSync(st, c):
				changed = True
	if changed:
		putState(st)

# ---------------------------------------------------------------- the Devotion civics (9.2)
# One civic per faith in the religion civic slot, each open only while that faith is the player's State religion (cannotDoCivic, called
# by CvGameUtils). Most of their effects are plain XML in CIV4CivicInfos.xml. The script part: Vigil of Dawn (+1 happy while the counter
# is under 20, counter 25% slower), Rule of Cinders (counter 25% faster), Ley Concord (+4 mana and +5 crowns per Ley Well).
# Three of the seven reuse an old civic type name (the Devotion name is only in the text): THEOCRACY = Vigil of Dawn,
# ORGANIZED_RELIGION = Cycle of Ages, PACIFISM = Covenant of Tides.
DEVO_VIGIL = "CIVIC_THEOCRACY"
DEVO_CINDERS = "CIVIC_RULE_OF_CINDERS"
DEVO_CONCORD = "CIVIC_LEY_CONCORD"
DEVO_OLD_WAYS = "CIVIC_PAGANISM"
DEVO_FAITH = {"CIVIC_THEOCRACY": "RELIGION_CHRISTIANITY", "CIVIC_RULE_OF_CINDERS": "RELIGION_ISLAM",
              "CIVIC_LEY_CONCORD": "RELIGION_BUDDHISM", "CIVIC_ORGANIZED_RELIGION": "RELIGION_HINDUISM",
              "CIVIC_OATH_OF_THE_ANVIL": "RELIGION_JUDAISM", "CIVIC_EDICT_OF_HARMONY": "RELIGION_CONFUCIANISM",
              "CIVIC_PACIFISM": "RELIGION_TAOISM"}
DEVO_NAMES = {"CIVIC_THEOCRACY": "Vigil of Dawn", "CIVIC_RULE_OF_CINDERS": "Rule of Cinders", "CIVIC_LEY_CONCORD": "Ley Concord",
              "CIVIC_ORGANIZED_RELIGION": "Cycle of Ages", "CIVIC_OATH_OF_THE_ANVIL": "Oath of the Anvil",
              "CIVIC_EDICT_OF_HARMONY": "Edict of Harmony", "CIVIC_PACIFISM": "Covenant of Tides"}
DEVO_SLOWER = 0.75           # Vigil of Dawn: the counter rises at this share of its normal speed
DEVO_FASTER = 1.25           # Rule of Cinders: the counter rises at this share of its normal speed
CONCORD_MANA = 4             # Ley Concord: more mana on each Ley Well (6 + 4 = 10)
CONCORD_CROWNS = 5           # Ley Concord: crowns a turn for each Ley Well
DEVO_EDICT = "CIVIC_EDICT_OF_HARMONY"
EDICT_ATTITUDE = 2           # Edict of Harmony: every other civ's attitude toward its holder
_devoFaith = {}              # civic number -> religion number
_devoSeen = {}               # player -> the religion-slot civic last looked at (not saved: a loaded game looks once)

def hasCivic(iPlayer, name):
	"True when the player's civic in that civic's slot is this one."
	try:
		c = iid(name)
		if c == -1:
			return False
		return gc.getPlayer(iPlayer).getCivics(gc.getCivicInfo(c).getCivicOptionType()) == c
	except:
		return False

# ---------------------------------------------------------------- 11.13: the Warcraft and Industry civics
MEMORY_CIVIC = "CIVIC_DESPOTISM"     # Memory of the Elders
MEMORY_MANA = 1
WAYS = {"CIVIC_WAY_BOW": ("UNITCOMBAT_ARCHER",),
        "CIVIC_WAY_BLADE": ("UNITCOMBAT_MELEE",),
        "CIVIC_WAY_HORSE": ("UNITCOMBAT_MOUNTED",),
        "CIVIC_WAY_FAITHFUL": ("UNITCOMBAT_RELIGIOUS", "UNITCOMBAT_RELIGIOUS_HOLY", "UNITCOMBAT_RELIGIOUS_UNHOLY",
                               "UNITCOMBAT_PALADIN", "UNITCOMBAT_PALADIN_HOLY", "UNITCOMBAT_PALADIN_UNHOLY"),
        "CIVIC_WAY_STAFF": ("UNITCOMBAT_MAGIC", "UNITCOMBAT_AEGIS"),
        "CIVIC_WAY_FIRE": ("UNITCOMBAT_GUN",),
        "CIVIC_WAY_SEA": ("UNITCOMBAT_NAVAL",)}     # 12.2: Pirates of the Ebeccan Sea
HEARTH_CIVIC = "CIVIC_DECENTRALIZATION"   # Hearth Craft
HEARTH_CLASSES = ("BUILDINGCLASS_ELDER_ARTIFACT", "BUILDINGCLASS_THE_TITHE_POST", "BUILDINGCLASS_MUDDERS_HUT")
HEARTH_PCT = 30                      # 11.16: on completing a Hearth Craft building, 30% of its cost back as hammers
_wayCombat = {}

def wayCivic(iPlayer):
	"The player's Warcraft Way civic number, or -1."
	if not _wayCombat:
		for name in WAYS.keys():
			c = iid(name)
			if c != -1:
				_wayCombat[c] = [iid(x) for x in WAYS[name]]
				_wayCombat['opt'] = gc.getCivicInfo(c).getCivicOptionType()
	if 'opt' not in _wayCombat:
		return -1
	try:
		c = gc.getPlayer(iPlayer).getCivics(_wayCombat['opt'])
	except:
		return -1
	if c in _wayCombat:
		return c
	return -1

def wayUnitBuilt(pCity, pUnit):
	"11.16: a unit of the owner's Warcraft Way gets that Way's promotion (+10% strength), and keeps it."
	c = wayCivic(pUnit.getOwner())
	if c != -1 and pUnit.getUnitCombatType() in _wayCombat[c] and pUnit.canFight():
		givePromotion(pUnit, "PROMOTION_" + gc.getCivicInfo(c).getType()[6:])

def hearthBuilt(pCity, iBuilding):
	"11.16: under Hearth Craft, finishing an Elder Artifact, Tithe Post or Mudder's Hut gives 30% of its cost as hammers."
	iPlayer = pCity.getOwner()
	if not hasCivic(iPlayer, HEARTH_CIVIC):
		return
	if gc.getBuildingInfo(iBuilding).getBuildingClassType() not in [iid(x) for x in HEARTH_CLASSES]:
		return
	n = gc.getBuildingInfo(iBuilding).getProductionCost() * gc.getGameSpeedInfo(CyGame().getGameSpeedType()).getConstructPercent() * HEARTH_PCT // 10000
	if n > 0:
		pCity.changeProduction(n)
		if gc.getPlayer(iPlayer).isHuman():
			fadeMessage(iPlayer, u"Hearth Craft: +%d%c in %s." % (n, gc.getYieldInfo(YieldTypes.YIELD_PRODUCTION).getChar(), pCity.getName()), pCity.getX(), pCity.getY())

def concordCrowns(iPlayer):
	"10.4: crowns Ley Concord will pay this player at the start of the next turn (for the top-bar gold rate)."
	if not hasCivic(iPlayer, DEVO_CONCORD):
		return 0
	st = peekState()
	w = leyWell()
	if st is None or w == -1:
		return 0
	n = 0
	pMap = CyMap()
	for (x, y) in st.get('nodes', []):
		p = pMap.plot(x, y)
		if p.getOwner() == iPlayer and p.getImprovementType() == w:
			n = n + 1
	return n * CONCORD_CROWNS

def devotionFaith(eCivic):
	"The religion number a Devotion civic needs as State religion, or -1 for any other civic."
	if not _devoFaith:
		for name in DEVO_FAITH.keys():
			c = iid(name)
			r = iid(DEVO_FAITH[name])
			if c != -1 and r != -1:
				_devoFaith[c] = r
		_devoFaith[-99] = -1
	return _devoFaith.get(eCivic, -1)

def cannotDoCivic(iPlayer, eCivic):
	"True when this is a Devotion civic and the player's State religion is another faith (or none)."
	need = devotionFaith(eCivic)
	if need == -1:
		return False
	return gc.getPlayer(iPlayer).getStateReligion() != need

def devotionRate():
	"How fast the counter rises on its own: Vigil of Dawn 25% slower, Rule of Cinders 25% faster (human players' civics)."
	rate = 1.0
	for i in range(gc.getMAX_CIV_PLAYERS()):
		p = gc.getPlayer(i)
		if p.isHuman() and p.isAlive():
			if hasCivic(i, DEVO_VIGIL):
				rate = rate * DEVO_SLOWER
			if hasCivic(i, DEVO_CINDERS):
				rate = rate * DEVO_FASTER
	return rate

def devotionTurn(iPlayer):
	"""At the start of a player's turn: when the religion civic changed since last looked, drop a Devotion civic whose faith is no longer
	the State religion (back to First Rites) and bring the Vigil of Dawn happiness up to date. One lookup a turn otherwise."""
	p = gc.getPlayer(iPlayer)
	if not p.isAlive() or p.isMinorCiv():
		return
	iOld = iid(DEVO_OLD_WAYS)
	if iOld == -1:
		return
	iOpt = gc.getCivicInfo(iOld).getCivicOptionType()
	cur = p.getCivics(iOpt)
	if _devoSeen.get(iPlayer) == cur:
		return
	_devoSeen[iPlayer] = cur
	need = devotionFaith(cur)
	if need != -1 and p.getStateReligion() != need:
		p.setCivics(iOpt, iOld)
		_devoSeen[iPlayer] = iOld
		if p.isHuman():
			msg(iPlayer, "Your State religion is no longer the faith of %s. Your Faith civic returns to First Rites." % DEVO_NAMES.get(gc.getCivicInfo(cur).getType(), "your civic"))
	edictSync(iPlayer)
	if p.getNumCities() > 0:
		st = getState()
		faithSyncPlayer(st, iPlayer)
		putState(st)

def edictSync(iPlayer):
	"Edict of Harmony: while a player holds it, every other civ's attitude toward that player is EDICT_ATTITUDE better. Only changes when the civic does."
	try:
		st = getState()
		want = hasCivic(iPlayer, DEVO_EDICT)
		have = st['edict'].get(iPlayer, 0)
		if want and have:
			return
		if not want and not have:
			return
		d = -EDICT_ATTITUDE
		if want:
			d = EDICT_ATTITUDE
		for i in range(gc.getMAX_CIV_PLAYERS()):
			if i != iPlayer:
				q = gc.getPlayer(i)
				if q.isEverAlive():
					q.AI_changeAttitudeExtra(iPlayer, d)
		if want:
			st['edict'][iPlayer] = 1
		else:
			del st['edict'][iPlayer]
		putState(st)
	except:
		logError("edictSync")

def faithShrineCrowns(iPlayer):
	"The Basilica of the Dawn: +2 crowns on each of its owner's Holy Shrines (set on the shrine, so it needs no turn work)."
	try:
		iShrine = iid(SHRINE_HOLY)
		if iShrine == -1:
			return
		iClass = gc.getBuildingInfo(iShrine).getBuildingClassType()
		v = 0
		if faithOwns(iPlayer, FAITH_BASILICA):
			v = FAITH_SHRINE_CROWNS
		for c in cityList(iPlayer):
			if c.getNumRealBuilding(iShrine) > 0:
				c.setBuildingCommerceChange(iClass, CommerceTypes.COMMERCE_GOLD, v)
	except:
		logError("faithShrineCrowns")

def faithSpawnSource(st, c):
	"The Font of the Five Sources: a mana source of a random type rises on a free land tile near the holy city. Returns its name or None."
	pMap = CyMap()
	game = gc.getGame()
	taken = {}
	for xy in st['nodes']:
		taken[(xy[0], xy[1])] = 1
	spots = []
	for dx in range(-3, 4):
		for dy in range(-3, 4):
			if dx == 0 and dy == 0:
				continue
			p = pMap.plot(c.getX() + dx, c.getY() + dy)
			if p.isNone() or p.isWater() or p.isPeak() or p.isCity():
				continue
			if p.getBonusType(-1) != -1 or p.getImprovementType() != -1:
				continue
			if (p.getX(), p.getY()) in taken:
				continue
			near = False
			for (nx, ny) in taken.keys():
				if max(abs(nx - p.getX()), abs(ny - p.getY())) < 2:
					near = True
					break
			if near:
				continue
			spots.append(p)
	if not spots:
		return None
	p = spots[game.getSorenRandNum(len(spots), "ffhl font spot")]
	t = game.getSorenRandNum(len(SOURCE_TYPES), "ffhl font type")
	st['nodes'].append((p.getX(), p.getY()))
	st['ntypes'].append(t)
	_wellCache.clear()
	return (SOURCE_TYPES[t][0], p.getX(), p.getY())

# ---- 10.1: World Builder mana sources (CvWorldBuilderScreen: labels while open, right-click menu in Edit mode)
WB_LABEL = "Mana: "
_wbHeld = []          # a source picked up to move: [type]

def wbLabels(bShow):
	"Show a label on every mana source while the World Builder is open (removed when it closes)."
	try:
		eng = CyEngine()
		pMap = CyMap()
		i = eng.getNumSigns() - 1
		while i >= 0:
			sg = eng.getSignByIndex(i)
			if sg.getPlayerType() == -1 and sg.getCaption()[:len(WB_LABEL)] == WB_LABEL:
				eng.removeLandmark(sg.getPlot())
			i = i - 1
		if not bShow:
			return
		st = getState()
		for idx in range(len(st['nodes'])):
			(x, y) = st['nodes'][idx]
			eng.addLandmark(pMap.plot(x, y), WB_LABEL + SOURCE_TYPES[sourceTypeOf(st, idx)][0])
		wbTags(st)
	except:
		logError("wbLabels")

def wbLabelAt(p, st):
	"11.0: World Builder label for one tile: removed, then drawn again if a source is there."
	try:
		eng = CyEngine()
		eng.removeLandmark(p)
		idx = wbNodeAt(st, p)
		if idx != -1:
			eng.addLandmark(p, WB_LABEL + SOURCE_TYPES[sourceTypeOf(st, idx)][0])
	except:
		logError("wbLabelAt")

def wbTags(st):
	"Mark every source tile in the plot's script data, so a map saved from the World Builder keeps its sources."
	pMap = CyMap()
	for idx in range(len(st['nodes'])):
		(x, y) = st['nodes'][idx]
		p = pMap.plot(x, y)
		sd = p.getScriptData()
		if not sd or sd[:len(MAP_SOURCE_TAG)] == MAP_SOURCE_TAG:
			p.setScriptData(MAP_SOURCE_TAG + str(sourceTypeOf(st, idx)))

def wbNodeAt(st, p):
	key = (p.getX(), p.getY())
	if key in st['nodes']:
		return st['nodes'].index(key)
	return -1

def wbCanPlace(p):
	if p is None or p.isNone() or p.isWater() or p.isPeak() or p.isCity():
		return False
	sd = p.getScriptData()
	if sd and sd[:len(MAP_SOURCE_TAG)] != MAP_SOURCE_TAG:
		return False      # another map marker (e.g. the pirate capital)
	return True

def wbForget(st, idx):
	"Take node idx out of everything that is keyed by node number."
	p = CyMap().plot(st['nodes'][idx][0], st['nodes'][idx][1])
	for iPlayer in range(gc.getMAX_PLAYERS()):
		try:
			CyEngine().removeSign(p, iPlayer)
		except:
			pass
	iWell = leyWell()
	if iWell != -1 and p.getImprovementType() == iWell:
		p.setImprovementType(-1)
	favy = st.setdefault('favy', {})
	if idx in favy:
		favYield(p.getX(), p.getY(), -1)
		del favy[idx]
	sd = p.getScriptData()
	if sd and sd[:len(MAP_SOURCE_TAG)] == MAP_SOURCE_TAG:
		p.setScriptData("")

def wbRemoveIndex(st, idx):
	wbForget(st, idx)
	del st['nodes'][idx]
	del st['ntypes'][idx]
	for team in st['seen'].keys():
		out = []
		for k in st['seen'][team]:
			if k < idx:
				out.append(k)
			elif k > idx:
				out.append(k - 1)
		st['seen'][team] = out
	favy = st.setdefault('favy', {})
	new = {}
	for k in favy.keys():
		if k > idx:
			new[k - 1] = favy[k]
		else:
			new[k] = favy[k]
	st['favy'] = new

def wbAdd(st, p, t):
	st['nodes'].append((p.getX(), p.getY()))
	st['ntypes'].append(t)
	p.setScriptData(MAP_SOURCE_TAG + str(t))

def wbAction(p, act, t=-1):
	"place / remove / pickup / put / kind. Returns a short message."
	try:
		st = getState()
		idx = wbNodeAt(st, p)
		out = ""
		if act == 'place':
			if idx != -1 or not wbCanPlace(p):
				return "A mana source cannot go there."
			wbAdd(st, p, t)
			out = "%s placed." % SOURCE_TYPES[t][0]
		elif act == 'remove':
			if idx == -1:
				return "No mana source here."
			out = "%s removed." % SOURCE_TYPES[sourceTypeOf(st, idx)][0]
			wbRemoveIndex(st, idx)
		elif act == 'pickup':
			if idx == -1:
				return "No mana source here."
			del _wbHeld[:]
			_wbHeld.append(sourceTypeOf(st, idx))
			out = "%s picked up: right-click another tile and choose Put the mana source here." % SOURCE_TYPES[_wbHeld[0]][0]
			wbRemoveIndex(st, idx)
		elif act == 'put':
			if not _wbHeld:
				return "No mana source is picked up."
			if idx != -1 or not wbCanPlace(p):
				return "A mana source cannot go there."
			wbAdd(st, p, _wbHeld[0])
			out = "%s moved here." % SOURCE_TYPES[_wbHeld[0]][0]
			del _wbHeld[:]
		elif act == 'kind':
			if idx == -1:
				return "No mana source here."
			wbForget(st, idx)
			st['ntypes'][idx] = t
			p.setScriptData(MAP_SOURCE_TAG + str(t))
			for team in st['seen'].keys():
				if idx in st['seen'][team]:
					st['seen'][team].remove(idx)
			out = "Now %s." % aOrAn(SOURCE_TYPES[t][0])
		putState(st)
		_wellCache.clear()
		# 11.0: relabel only this tile. Clearing and redrawing every label made the game shuffle the
		# other labels onto the wrong tiles (the sources themselves never moved).
		wbLabelAt(p, st)
		return out
	except:
		logError("wbAction")
		return "Could not change the mana source."

def wbHeld():
	if _wbHeld:
		return _wbHeld[0]
	return -1

# 10.21: the World Builder's Mana button opens this window for a clicked tile: one button per thing
# you can do there (the same choices as the Shift-click menu), plus Cancel.
WB_MANA_CONTEXT = 7702
_wbMenu = []

def wbManaWindow(p):
	try:
		st = getState()
		idx = wbNodeAt(st, p)
		names = SOURCE_TYPES
		acts = []
		if idx == -1:
			if not wbCanPlace(p):
				CyInterface().addImmediateMessage("A mana source cannot go there (water, a peak, a city or another map marker).", "")
				return
			title = "Mana source: empty tile"
			if wbHeld() != -1:
				acts.append(("Put the %s here" % names[wbHeld()][0], 'put', -1))
			for t in range(len(names)):
				acts.append(("Place %s" % aOrAn(names[t][0]), 'place', t))
		else:
			t0 = sourceTypeOf(st, idx)
			title = "Mana source: %s" % names[t0][0]
			acts.append(("Remove it", 'remove', -1))
			acts.append(("Pick it up (then click another tile to put it down)", 'pickup', -1))
			for t in range(len(names)):
				if t != t0:
					acts.append(("Change to %s" % aOrAn(names[t][0]), 'kind', t))
		del _wbMenu[:]
		_wbMenu.append((p.getX(), p.getY(), acts))
		popup = CyPopup(WB_MANA_CONTEXT, EventContextTypes.EVENTCONTEXT_ALL, True)
		popup.setHeaderString(uni(title), CvUtil.FONT_CENTER_JUSTIFY)
		popup.setBodyString(uni("Tile %d, %d" % (p.getX(), p.getY())), CvUtil.FONT_CENTER_JUSTIFY)
		for (label, a, t) in acts:
			popup.addButton(uni(label))
		popup.addButton(uni("Cancel"))
		popup.launch(False, PopupStates.POPUPSTATE_IMMEDIATE)
	except:
		logError("wbManaWindow")

def wbManaClicked(iButton):
	try:
		if not _wbMenu:
			return
		(x, y, acts) = _wbMenu[0]
		del _wbMenu[:]
		if iButton < 0 or iButton >= len(acts):
			return      # Cancel
		(label, a, t) = acts[iButton]
		msg = wbAction(CyMap().plot(x, y), a, t)
		if msg:
			CyInterface().addImmediateMessage(msg, "")
	except:
		logError("wbManaClicked")

# 10.21: the Temple of the Huntress. Units built in its city get Spirit Shift (+10% defense in cities, on
# hills and in forest and jungle), and finishing it brings a free Beastmaster who already has Spirit Shift.
HUNTRESS = "BUILDING_ARTEMIS"

def huntressBuilt(pCity):
	u = gc.getPlayer(pCity.getOwner()).initUnit(iid("UNIT_BEASTMASTER"), pCity.getX(), pCity.getY(), UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
	if u is not None and not u.isNone():
		u.setHasPromotion(iid("PROMOTION_SPIRIT_SHIFT"), True)
		givePromotion(u, SELF_SUFFICIENT)

# 10.21: Self-Sufficient units cost no gold upkeep. The game has no such switch per unit, so each civ's
# free-unit allowance is raised by one for every Self-Sufficient unit it has, counted once at the start
# of its turn (one pass over its units).
SELF_SUFFICIENT = "PROMOTION_SELF_SUFFICIENT"
_tamedTypes = {}
_selfSuff = {}      # player -> free-unit allowance already added (kept in the saved state too)

def selfSufficientSync(iPlayer):
	pro = iid(SELF_SUFFICIENT)
	if pro == -1:
		return
	pPlayer = gc.getPlayer(iPlayer)
	if not _tamedTypes:
		for rec in TAME.values():
			_tamedTypes[iid(rec[1])] = 1
		_tamedTypes[iid("UNIT_AOA_PALADIN_SCROLL")] = 1     # starts Self-Sufficient (catches ones from before 10.21)
	n = 0
	nOut = 0
	(u, it) = pPlayer.firstUnit(False)
	while u:
		bFree = False
		if u.isHasPromotion(pro):
			bFree = True
		elif u.getUnitType() in _tamedTypes:
			u.setHasPromotion(pro, True)      # beasts and Scroll Paladins from before 10.21
			bFree = True
		if bFree:
			n = n + 1
			if u.plot().getOwner() != iPlayer:
				nOut = nOut + 1
		(u, it) = pPlayer.nextUnit(it, False)
	_selfSuff[iPlayer] = n
	upkeepRefund(iPlayer, n + _legionFree.get(iPlayer, 0), nOut)

def upkeepRefund(iPlayer, nFree, nOut=0):
	"""10.23: pay back the gold upkeep of nFree units (Self-Sufficient ones and Legion's), worked out the way
	the game works out unit upkeep: the units past the free allowance cost the bill evenly, and these units
	count as paid ones first. Never more than this turn's whole unit bill."""
	if nFree <= 0:
		return
	pPlayer = gc.getPlayer(iPlayer)
	cost = pPlayer.calculateUnitCost()
	refund = 0
	if cost > 0:
		units = pPlayer.getNumUnits()
		paid = units
		try:
			allow = gc.getHandicapInfo(pPlayer.getHandicapType()).getFreeUnits() + pPlayer.getBaseFreeUnits()
			allow = allow + pPlayer.getTotalPopulation() * pPlayer.getFreeUnitsPopulationPercent() // 100
			paid = units - allow
		except:
			pass
		if paid > 0:
			refund = cost * min(nFree, paid) // paid
			if refund > cost:
				refund = cost
	# 11.5: also pay back their share of the supply cost for units outside your borders,
	# and the inflation the game adds on top of both
	if nOut > 0:
		try:
			supply = pPlayer.calculateUnitSupply()
			outside = pPlayer.getNumOutsideUnits()
			if supply > 0 and outside > 0:
				refund = refund + supply * min(nOut, outside) // outside
		except:
			pass
	try:
		refund = refund * (100 + pPlayer.calculateInflationRate()) // 100
	except:
		pass
	if refund > 0:
		pPlayer.changeGold(refund)

def huntressUnitBuilt(pCity, pUnit):
	iTemple = iid(HUNTRESS)
	if iTemple != -1 and pCity.getNumBuilding(iTemple) > 0:
		pUnit.setHasPromotion(iid("PROMOTION_SPIRIT_SHIFT"), True)

def faithBuildingBuilt(pCity, name, iOwner):
	"A finished building: the faith effects that happen once, and the temples that depend on it."
	st = getState()
	changed = False
	text = None
	x = pCity.getX()
	y = pCity.getY()
	if name == FAITH_BASILICA:
		st['arm'] = max(0, st['arm'] + FAITH_BASILICA_COUNTER)
		changed = True
		text = "The Basilica of the Dawn is consecrated in %s. Its light pushes the dark back (Armageddon counter -10), and every Holy Shrine you own now gives +1 mana and +2 crowns." % pCity.getName()
	elif name == FAITH_THRONE:
		armRaise(st, iOwner, FAITH_THRONE_COUNTER)
		changed = True
		text = "The Throne of the Hollow Sun rises in %s. The dark grows bolder (Armageddon counter +10), and every enemy your armies kill now pays 10 crowns into your treasury." % pCity.getName()
	elif name == FAITH_FONT:
		res = faithSpawnSource(st, pCity)
		changed = True
		if res is not None:
			text = "The Font of the Five Sources is raised in %s, and the land answers: %s has risen nearby." % (pCity.getName(), aOrAn(res[0]))
			x = res[1]
			y = res[2]
		else:
			text = "The Font of the Five Sources is raised in %s, but the land around it is too crowded for a new source to rise." % pCity.getName()
	if name == FAITH_BASILICA or name == SHRINE_HOLY:
		faithShrineCrowns(iOwner)
	if faithSync(st, pCity):
		changed = True
	if changed:
		putState(st)
	if text and gc.getPlayer(iOwner).isHuman():
		msg(iOwner, text, x, y)

# ---------------------------------------------------------------------------------------------
# 10.2: traits that need script. Every check below is event-driven, except two cheap per-turn
# checks: Dwarven anarchy (one isAnarchy call) and, every 10 turns, Forest Kin and Open Gates.
# ---------------------------------------------------------------------------------------------
MAGICAL_MANA_PCT = 25      # Magical: +25% mana income
MAGICAL_XP = 2             # Magical: Mages and every Aegis start with +2 experience
TEEMING_PCT = 25           # Orcish: keep 25% of the food box on growth
SPAWN_PCT = 25             # Orcish: 25% chance on growth of a free melee unit
STUBBORN_PCT = 25          # Dwarven: anarchy lasts 25% longer (rounded)
ACCORD_PCT = 10            # Multiracial Strained Accord: city upkeep 10% higher (paid by script at turn start)
RACE_REFRESH = 10          # Elven Forest Kin and Multiracial Open Gates are checked every 10 turns
_traitIds = {}

def hasTraitName(iPlayer, name):
	t = _traitIds.get(name)
	if t is None:
		t = gc.getInfoTypeForString(name)
		_traitIds[name] = t
	if t == -1 or iPlayer < 0:
		return False
	return gc.getPlayer(iPlayer).hasTrait(t)

def faithsIn(c):
	n = 0
	for r in range(gc.getNumReligionInfos()):
		if c.isHasReligion(r):
			n = n + 1
	return n

def isMagicalUnit(pUnit):
	t = gc.getUnitInfo(pUnit.getUnitType()).getType()
	if t in CTR_MAGES:
		return True
	return t[:10] == "UNIT_AEGIS" and t != "UNIT_AEGIS_LINK"

TRAIT_XP_TYPES = {   # 10.16: personality traits that give +2 experience to newly built units of these types
	"TRAIT_RELIGIOUS": ("UNITCOMBAT_RELIGIOUS", "UNITCOMBAT_RELIGIOUS_HOLY", "UNITCOMBAT_RELIGIOUS_UNHOLY",
	                    "UNITCOMBAT_PALADIN", "UNITCOMBAT_PALADIN_HOLY", "UNITCOMBAT_PALADIN_UNHOLY"),
	"TRAIT_RADIANT": ("UNITCOMBAT_RELIGIOUS_HOLY", "UNITCOMBAT_PALADIN_HOLY"),
	"TRAIT_MALEFIC": ("UNITCOMBAT_RELIGIOUS_UNHOLY", "UNITCOMBAT_PALADIN_UNHOLY"),
	"TRAIT_MAGICAL": ("UNITCOMBAT_MAGIC", "UNITCOMBAT_AEGIS")}


# ---------------------------------------------------------------- 12.2: Thanalos graves, Grundor herds, Ebeccan raiders
SECOND_LIFE = "PROMOTION_AOA_SECOND_LIFE"
RAIDER = "PROMOTION_AOA_RAIDER"
RAIDER_MARKET = "BUILDING_VIKING_TRADING_POST"
PASTORAL = "TRAIT_PASTORAL"
HERD_IMPS = ("IMPROVEMENT_PASTURE", "IMPROVEMENT_CAMP")       # Grazing Folds, Hunters' Camps
HERD_BUILDS = ("BUILD_PASTURE", "BUILD_CAMP")
HERDS_MANA = 50
HERDS_IMP = "IMPROVEMENT_AOA_CALL_HERDS"
HERD_PLANTS = ("BONUS_WHEAT", "BONUS_CORN", "BONUS_RICE", "BONUS_BANANA", "BONUS_SUGAR", "BONUS_WINE",
               "BONUS_SPICES", "BONUS_DYE", "BONUS_INCENSE", "BONUS_SILK")
HERD_BEASTS = ("BONUS_COW", "BONUS_PIG", "BONUS_SHEEP", "BONUS_DEER", "BONUS_HORSE", "BONUS_FUR")

def graveSign(p, iPlayer, st):
	"Put back the sign a tile should show this player: its mana source, if any (used when a grave goes)."
	try:
		CyEngine().removeSign(p, iPlayer)
		k = (p.getX(), p.getY())
		if k in st['nodes']:
			idx = st['nodes'].index(k)
			if idx in st['seen'].get(gc.getPlayer(iPlayer).getTeam(), []):
				CyEngine().addSign(p, iPlayer, SOURCE_TYPES[sourceTypeOf(st, idx)][0])
	except:
		pass

def graveAdd(st, pUnit):
	"A unit with Second Life died: its owner gets a grave on the tile (one per tile, land only)."
	p = pUnit.plot()
	if p.isNone() or p.isWater():
		return
	k = (p.getX(), p.getY())
	g = st.setdefault('graves', {})
	if k in g:
		return
	iPlayer = pUnit.getOwner()
	g[k] = iPlayer
	if gc.getPlayer(iPlayer).isHuman():
		try:
			CyEngine().addSign(p, iPlayer, "Grave")
		except:
			pass
		fadeMessage(iPlayer, u"A grave remains where your %s fell." % gc.getUnitInfo(pUnit.getUnitType()).getDescription(), k[0], k[1])

def graveRemove(st, x, y):
	g = st.setdefault('graves', {})
	iPlayer = g.get((x, y))
	if iPlayer is None:
		return
	del g[(x, y)]
	if gc.getPlayer(iPlayer).isHuman():
		graveSign(CyMap().plot(x, y), iPlayer, st)

def graveKilled(pUnit):
	e = iid(SECOND_LIFE)
	if e == -1 or not pUnit.isHasPromotion(e):
		return
	st = getState()
	graveAdd(st, pUnit)
	putState(st)

def pastoralTurn(st, iPlayer):
	"""Herdlands (Pastoral): +1 food, +1 crown on Grazing Folds and Hunters' Camps around the player's cities, kept
	in step once a turn; and Beastcraft: those two builds get each working unit's work again (twice as fast).
	Only Pastoral players (or one that just lost the trait's tiles) do any work here."""
	herd = st.setdefault('herd', {})
	mine = herd.get(iPlayer)
	pastoral = hasTraitName(iPlayer, PASTORAL)
	if not pastoral and not mine:
		return
	pPlayer = gc.getPlayer(iPlayer)
	want = {}
	if pastoral:
		imps = [iid(n) for n in HERD_IMPS]
		(c, it) = pPlayer.firstCity(False)
		while c:
			for i in range(21):
				q = c.getCityIndexPlot(i)
				if q is not None and not q.isNone() and q.getOwner() == iPlayer and q.getImprovementType() in imps:
					want[(q.getX(), q.getY())] = 1
			(c, it) = pPlayer.nextCity(it, False)
	g = CyGame()
	old = mine or []
	for k in old:
		if k not in want:
			g.setPlotExtraYield(k[0], k[1], YieldTypes.YIELD_FOOD, -1)
			g.setPlotExtraYield(k[0], k[1], YieldTypes.YIELD_COMMERCE, -1)
	for k in want.keys():
		if k not in old:
			g.setPlotExtraYield(k[0], k[1], YieldTypes.YIELD_FOOD, 1)
			g.setPlotExtraYield(k[0], k[1], YieldTypes.YIELD_COMMERCE, 1)
	if want:
		herd[iPlayer] = want.keys()
	elif iPlayer in herd:
		del herd[iPlayer]
	if not pastoral:
		return
	builds = [iid(n) for n in HERD_BUILDS]
	iTeam = pPlayer.getTeam()
	(u, it) = pPlayer.firstUnit(False)
	while u:
		b = u.getBuildType()
		if b != -1 and b in builds:
			try:
				u.plot().changeBuildProgress(b, u.workRate(False), iTeam)
			except:
				logError("beastcraft")
		(u, it) = pPlayer.nextUnit(it, False)

def canBuildHerds(iX, iY, iPlayer):
	"Call the Herds (Grundor shamans): a plant resource inside your borders, 50 mana in hand. Human players only."
	try:
		if not gc.getPlayer(iPlayer).isHuman():
			return 0
		p = CyMap().plot(iX, iY)
		if p.isNone() or p.getOwner() != iPlayer or p.isCity() or p.isWater():
			return 0
		bt = p.getBonusType(gc.getPlayer(iPlayer).getTeam())
		if bt == -1 or gc.getBonusInfo(bt).getType() not in HERD_PLANTS:
			return 0
		st = peekState()
		if st is None or st['mana'].get(iPlayer, 0) < HERDS_MANA:
			return 0
		return 1
	except:
		return 0

def herdsDone(iX, iY):
	"Call the Herds finished: the owner chooses the beast (a window; a computer or a busy window picks the first)."
	p = CyMap().plot(iX, iY)
	iOwn = p.getOwner()
	p.setImprovementType(-1)
	if iOwn < 0:
		return
	bt = p.getBonusType(-1)
	if bt == -1 or gc.getBonusInfo(bt).getType() not in HERD_PLANTS:
		return
	st = getState()
	if st['mana'].get(iOwn, 0) < HERDS_MANA:
		putState(st)
		return
	st['mana'][iOwn] = st['mana'].get(iOwn, 0) - HERDS_MANA
	opts = [n for n in HERD_BEASTS if iid(n) != -1]
	if gc.getPlayer(iOwn).isHuman() and st['evctx'].get(iOwn) is None:
		st['evctx'][iOwn] = {'key': 'herds', 'opts': opts, 'city': -1, 'x': iX, 'y': iY, 'turn': gc.getGame().getGameTurn()}
		labels = [gc.getBonusInfo(iid(n)).getDescription() for n in opts]
		if showEventPopup(iOwn, "Call the Herds", "The shaman's call is answered. Which herd comes to the land?", labels):
			putState(st)
			return
		del st['evctx'][iOwn]
	text = herdsSet(iX, iY, opts[0])
	putState(st)
	fadeMessage(iOwn, text, iX, iY)

def herdsSet(iX, iY, name):
	p = CyMap().plot(iX, iY)
	p.setBonusType(iid(name))
	return u"Call the Herds: %s now roam here (%d mana)." % (gc.getBonusInfo(iid(name)).getDescription(), HERDS_MANA)

# ---------------------------------------------------------------- 12.4: the Court of the Scales (Keepers of Ir'shia)
COURT = "BUILDING_AOA_COURT_SCALES"
COURT_FAITH = "RELIGION_HINDUISM"          # the Eternal Wheel
COURT_CLERIC = "UNIT_AOA_CLERIC_WHEEL"

def courtBuilt(pCity):
	"Spreads the Eternal Wheel to the city, or gives a free Eternal Wheel Cleric if it is already there."
	r = iid(COURT_FAITH)
	if r == -1:
		return
	if pCity.isHasReligion(r):
		gc.getPlayer(pCity.getOwner()).initUnit(iid(COURT_CLERIC), pCity.getX(), pCity.getY(), UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
		fadeMessage(pCity.getOwner(), u"The Court of the Scales in %s sends out a Cleric of the Eternal Wheel." % pCity.getName(), pCity.getX(), pCity.getY())
	else:
		pCity.setHasReligion(r, True, True, True)

def courtKill(iPlayer):
	"A unit of this player killed another: if it has a Court of the Scales, its Court cities grow doubly next turn (does not stack)."
	if iPlayer < 0:
		return
	e = iid(COURT)
	if e == -1 or gc.getPlayer(iPlayer).countNumBuildings(e) == 0:
		return
	st = getState()
	sc = st.setdefault('scales', {})
	want = gc.getGame().getGameTurn() + 1
	if sc.get(iPlayer) != want:
		sc[iPlayer] = want
		putState(st)

def courtTurn(st, iPlayer):
	"The turn after a kill: every Court of the Scales city adds its food surplus again (doubled growth)."
	sc = st.get('scales')
	if not sc or iPlayer not in sc or sc[iPlayer] > gc.getGame().getGameTurn():
		return
	del sc[iPlayer]
	e = iid(COURT)
	pPlayer = gc.getPlayer(iPlayer)
	(c, it) = pPlayer.firstCity(False)
	while c:
		if c.getNumActiveBuilding(e) > 0:
			diff = c.foodDifference(True)
			if diff > 0:
				c.changeFood(diff)
		(c, it) = pPlayer.nextCity(it, False)

def raceUnitBuilt(pCity, pUnit):
	iOwner = pUnit.getOwner()
	if gc.getUnitInfo(pUnit.getUnitType()).getType() == BEASTMASTER and hasTraitName(iOwner, PASTORAL):
		givePromotion(pUnit, SELF_SUFFICIENT)       # 12.2: Pastoral
	e = iid(RAIDER_MARKET)
	if e != -1 and pCity.getNumActiveBuilding(e) > 0 and pUnit.canFight():
		givePromotion(pUnit, RAIDER)                # 12.2: Raider's Market
	c = pUnit.getUnitCombatType()
	if c == -1:
		return
	for tr, types in TRAIT_XP_TYPES.items():
		if hasTraitName(iOwner, tr):
			for n in types:
				if iid(n) == c:
					pUnit.changeExperience(2, -1, False, False, False)
					break

def spawnPitUnit(pCity):
	"The strongest melee unit this city can train, or -1."
	iMelee = iid("UNITCOMBAT_MELEE")
	civ = gc.getCivilizationInfo(gc.getPlayer(pCity.getOwner()).getCivilizationType())
	best = -1
	bestStr = -1
	for k in range(gc.getNumUnitClassInfos()):
		u = civ.getCivilizationUnits(k)
		if u == -1:
			continue
		info = gc.getUnitInfo(u)
		if info.getUnitCombatType() != iMelee or info.getCombat() <= bestStr:
			continue
		if pCity.canTrain(u, False, False):
			best = u
			bestStr = info.getCombat()
	return best

def raceGrowth(pCity):
	"Orcish Teeming Growth and Spawning Pits; Elven Few in Number. Runs only when a city grows."
	iOwner = pCity.getOwner()
	if hasTraitName(iOwner, "TRAIT_ORCISH"):
		th = pCity.growthThreshold()
		add = th * TEEMING_PCT // 100
		food = pCity.getFood()
		if food + add >= th:
			add = max(0, th - 1 - food)
		if add > 0:
			pCity.changeFood(add)
		if CyGame().getSorenRandNum(100, "AoA spawning pits") < SPAWN_PCT:
			u = spawnPitUnit(pCity)
			if u != -1:
				gc.getPlayer(iOwner).initUnit(u, pCity.getX(), pCity.getY(), UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
				if gc.getPlayer(iOwner).isHuman():
					fadeMessage(iOwner, "Spawning Pits: a %s crawls out of %s." % (gc.getUnitInfo(u).getDescription(), pCity.getName()), pCity.getX(), pCity.getY())
	elif hasTraitName(iOwner, "TRAIT_ELVEN"):
		keep = pCity.growthThreshold() * pCity.getMaxFoodKeptPercent() // 100
		if pCity.getFood() > keep:
			pCity.changeFood(keep - pCity.getFood())

def kinFeatures():
	return (iid("FEATURE_FOREST"), iid("FEATURE_JUNGLE"))

def kinRefresh(st, iPlayer):
	"Elven Forest Kin: +1 crown on every Forest or Jungle tile around the player's cities. True if anything changed."
	if not hasTraitName(iPlayer, "TRAIT_ELVEN"):
		return False
	feats = kinFeatures()
	pMap = CyMap()
	g = CyGame()
	want = {}
	for c in cityList(iPlayer):
		for i in range(gc.getNUM_CITY_PLOTS()):
			p = c.getCityIndexPlot(i)
			if p is None or p.isNone():
				continue
			if p.getOwner() == iPlayer and p.getFeatureType() != -1 and p.getFeatureType() in feats:
				want[pMap.plotNum(p.getX(), p.getY())] = 1
	ekin = st['ekin']
	changed = False
	for k in list(ekin.keys()):
		if ekin[k] == iPlayer and k not in want:
			p = pMap.plotByIndex(k)
			g.setPlotExtraYield(p.getX(), p.getY(), YieldTypes.YIELD_COMMERCE, -1)
			del ekin[k]
			changed = True
	for k in want.keys():
		cur = ekin.get(k, -1)
		if cur == iPlayer:
			continue
		p = pMap.plotByIndex(k)
		if cur != -1:
			g.setPlotExtraYield(p.getX(), p.getY(), YieldTypes.YIELD_COMMERCE, -1)
		g.setPlotExtraYield(p.getX(), p.getY(), YieldTypes.YIELD_COMMERCE, 1)
		ekin[k] = iPlayer
		changed = True
	return changed

def kinFeatureGone(pPlot):
	st = getState()
	k = CyMap().plotNum(pPlot.getX(), pPlot.getY())
	if k in st['ekin']:
		CyGame().setPlotExtraYield(pPlot.getX(), pPlot.getY(), YieldTypes.YIELD_COMMERCE, -1)
		del st['ekin'][k]
		putState(st)

def gatesSync(st, iPlayer):
	"Multiracial Open Gates: +1 trade route in the capital. True if anything changed."
	if iPlayer < 0 or not hasTraitName(iPlayer, "TRAIT_MULTIRACIAL"):
		return False
	pPlayer = gc.getPlayer(iPlayer)
	cap = pPlayer.getCapitalCity()
	want = None
	if cap is not None and not cap.isNone() and pPlayer.isAlive():
		want = (cap.getID(), cap.getX(), cap.getY())
	have = st['gates'].get(iPlayer)
	if have == want:
		return False
	if have is not None:
		old = pPlayer.getCity(have[0])
		if old is not None and not old.isNone() and old.getX() == have[1] and old.getY() == have[2]:
			old.changeExtraTradeRoutes(-1)
		del st['gates'][iPlayer]
	if want is not None:
		cap.changeExtraTradeRoutes(1)
		st['gates'][iPlayer] = want
	return True

def raceCities(iPlayer):
	"A city was founded, taken or lost, or a palace built: Forest Kin and Open Gates catch up."
	if iPlayer < 0:
		return
	if not (hasTraitName(iPlayer, "TRAIT_ELVEN") or hasTraitName(iPlayer, "TRAIT_MULTIRACIAL")):
		return
	st = getState()
	a = kinRefresh(st, iPlayer)
	b = gatesSync(st, iPlayer)
	if a or b:
		putState(st)

def accordCost(iPlayer):
	"10.5: Strained Accord - the extra crowns a Multiracial player pays each turn (10% of total city upkeep)."
	if iPlayer < 0 or not hasTraitName(iPlayer, "TRAIT_MULTIRACIAL"):
		return 0
	try:
		return gc.getPlayer(iPlayer).getTotalMaintenance() * ACCORD_PCT // 100
	except:
		return 0

def raceTurn(iPlayer, iTurn):
	pPlayer = gc.getPlayer(iPlayer)
	n = accordCost(iPlayer)
	if n > 0:
		pPlayer.changeGold(-min(n, max(0, pPlayer.getGold())))
	if hasTraitName(iPlayer, "TRAIT_DWARVEN"):
		inAnarchy = pPlayer.isAnarchy()
		st = getState()
		flagged = iPlayer in st['stub']
		if inAnarchy and not flagged:
			total = pPlayer.getAnarchyTurns() + 1
			extra = (total * STUBBORN_PCT + 50) // 100
			if extra > 0:
				pPlayer.changeAnarchyTurns(extra)
			st['stub'].append(iPlayer)
			putState(st)
		elif flagged and not inAnarchy:
			st['stub'].remove(iPlayer)
			putState(st)
	if iTurn % RACE_REFRESH == 0:
		raceCities(iPlayer)

def faithCountSync(pCity):
	"A faith spread to or left a city: Multiracial Many Peoples (and Concordat Hall) happiness catches up."
	if pCity is None or pCity.isNone():
		return
	if not (hasTraitName(pCity.getOwner(), "TRAIT_MULTIRACIAL") or hasBuilding(pCity, "BUILDING_HOLY_ROMAN_RATHAUS")):
		return
	st = getState()
	if faithSync(st, pCity):
		putState(st)

def faithCityAcquired(iOld, iNew, pCity):
	"A city changed hands: its temples count for the new owner, and both owners' Holy Shrine crowns are worked out again."
	st = getState()
	# the old owner's record of that city is stale (the city is a new one now)
	for key in st['faithhap'].keys():
		try:
			(a, b) = key.split(":")
			if int(a) == iOld and gc.getPlayer(iOld).getCity(int(b)).isNone():
				del st['faithhap'][key]
		except:
			pass
	faithSync(st, pCity)
	putState(st)
	faithShrineCrowns(iOld)
	faithShrineCrowns(iNew)

def faithNearPlot(iX, iY):
	"After a sea improvement is built or lost: the temples of the cities around it."
	try:
		p = CyMap().plot(iX, iY)
		iOwner = p.getOwner()
		if iOwner < 0 or not faithOwns(iOwner, FAITH_TEMPLES['tide']):
			return
		st = getState()
		changed = False
		for c in cityList(iOwner):
			if abs(c.getX() - iX) <= 2 and abs(c.getY() - iY) <= 2 and hasBuilding(c, FAITH_TEMPLES['tide']):
				if faithSync(st, c):
					changed = True
		if changed:
			putState(st)
	except:
		logError("faithNearPlot")

def faithKill(pWinner):
	"The Throne of the Hollow Sun: crowns for every enemy unit killed."
	iOwner = pWinner.getOwner()
	if iOwner < 0 or iOwner == gc.getBARBARIAN_PLAYER():
		return
	if faithOwns(iOwner, FAITH_THRONE):
		gc.getPlayer(iOwner).changeGold(FAITH_KILL_CROWNS)

def faithUnitBuilt(pCity, pUnit):
	"A Hollow Sun Monastery: fighting units built there get Ash Fighter (10.17; Ashborn was the same bonus)."
	if hasBuilding(pCity, FAITH_HOLLOW_MONASTERY) and pUnit.baseCombatStr() > 0:
		givePromotion(pUnit, FAITH_ASHBORN)



# ---- Multiplayer (9.7): advisor actions go to every player's game ----
# A click on an advisor sends a network message; every computer in the game applies it in onModNetMessage, in the same order,
# so the games stay in step. In a single-player game the message comes straight back. Nothing here runs unless a button is clicked.
NET_RITUAL = 7710          # a: ritual number
NET_FINAL_RITE = 7711
NET_THRONE = 7712
NET_EMBER_SETTLE = 7713    # a: opponent, b: wager, c: winner + 1
NET_EMBER_UPGRADE = 7714   # a: card (suit * 32 + rank)
NET_DECK_START = 7715      # a: number of cards
NET_DECK_PART = 7716       # a, b, c: three cards each (8 bits per card)
_netDeck = {}

def netSend(code, a=-1, b=-1, c=-1):
	"Send an advisor action from the player at this computer to every computer in the game."
	CyMessageControl().sendModNetMessage(code, gc.getGame().getActivePlayer(), a, b, c)

def netSendDeck(deck):
	codes = [int(card[0]) * 32 + int(card[1]) for card in deck]
	netSend(NET_DECK_START, len(codes))
	i = 0
	while i < len(codes):
		parts = []
		for k in range(3):
			v = 0
			for j in range(3):
				n = i + k * 3 + j
				if n < len(codes):
					v = v | (codes[n] << (8 * j))
			parts.append(v)
		netSend(NET_DECK_PART, parts[0], parts[1], parts[2])
		i = i + 9

def netScreen(name):
	"The advisor screen object, if this computer has it open."
	try:
		import CvScreensInterface
		scr = getattr(CvScreensInterface, name)
		if scr.getScreen().isActive():
			return scr
	except:
		pass
	return None

def netApply(code, iPlayer, a, b, c):
	"Apply an advisor action on this computer (every computer does the same). True if it was one of these."
	if code < NET_RITUAL or code > NET_DECK_PART:
		return False
	here = (iPlayer == gc.getGame().getActivePlayer())
	try:
		if code == NET_RITUAL:
			if a < 0 or a >= len(RITUALS):
				return True
			ok, text = buyRitual(iPlayer, RITUALS[a][0])
			scr = here and netScreen("ritualAdvisor")
			if scr:
				scr.szStatus = uni(text)
				scr.drawContents()
		elif code == NET_FINAL_RITE:
			if a == 1:
				ok, text = cycle().castSprouting(iPlayer)      # 12.8
			else:
				ok, text = castFinalRite(iPlayer)
			scr = here and netScreen("prophecyAdvisor")
			if scr:
				if ok:
					scr.getScreen().hideScreen()
				else:
					scr.szStatus = uni(text)
					scr.drawContents()
		elif code == NET_THRONE:
			throneOffer(iPlayer)
		elif code == NET_EMBER_SETTLE:
			text = emberSettle(iPlayer, a, b, c - 1)
			if here:
				try:
					import CvScreensInterface
					scr = CvScreensInterface.emberfallAdvisor
					scr.resultText = uni(text)
					if scr.getScreen().isActive():
						scr.redraw()
				except:
					pass
		elif code == NET_EMBER_UPGRADE:
			card = (a / 32, a % 32)
			ok = emberUpgrade(iPlayer, card)
			scr = here and netScreen("emberfallAdvisor")
			if scr:
				try:
					import CvEmberfallAdvisor_6
					if ok:
						scr.deckNote = u"%s upgraded." % CvEmberfallAdvisor_6.cardText(card)
					else:
						scr.deckNote = u"That upgrade could not be used."
				except:
					pass
				scr.loadUpgrades()
				scr.redraw()
		elif code == NET_DECK_START:
			_netDeck[iPlayer] = [a, []]
		elif code == NET_DECK_PART:
			rec = _netDeck.get(iPlayer)
			if rec is None:
				return True
			for v in (a, b, c):
				for j in range(3):
					if len(rec[1]) < rec[0]:
						n = (v >> (8 * j)) & 255
						rec[1].append((n / 32, n % 32))
			if len(rec[1]) >= rec[0]:
				del _netDeck[iPlayer]
				emberSaveDeck(iPlayer, rec[1])
				scr = here and netScreen("emberfallAdvisor")
				if scr:
					scr.deckNote = u"Deck saved."
					scr.redraw()
	except:
		logError("netApply %d" % code)
	return True

def cycle():
	"12.8: Cycle's End, the third path to a Final Rite victory."
	import AoaCycle_1
	return AoaCycle_1

def spawnGarden():
	cycle().spawnGarden()

def spells():
	"The spells module (Clerics, Paladins, Mages, the Aegis' spells)."
	import AoaSpells_1
	return AoaSpells_1


class FfhLiteEventManager(CvEventManager.CvEventManager):

	def __init__(self):
		CvEventManager.CvEventManager.__init__(self)
		try:
			self.Events[EVENT_CONTEXT] = ('FfhEvent', self.ffhEventApply, self.ffhEventBegin)
			self.Events[WB_MANA_CONTEXT] = ('AoaWbMana', self.wbManaApply, self.ffhEventBegin)     # 10.21
		except:
			logError("event register")
		try:
			CvUtil.SilentEvents.append(EVENT_CONTEXT)
			CvUtil.SilentEvents.append(WB_MANA_CONTEXT)
		except:
			pass

	def onUpdate(self, argsList):
		# 10.21: every frame, in a game or not: lets the music player notice that the game was left
		# (quit to the main menu) and stop its song. One counter per frame.
		CvEventManager.CvEventManager.onUpdate(self, argsList)
		try:
			import AoaMusic_1
			AoaMusic_1.frame()
		except:
			pass

	def onWindowActivation(self, argsList):
		# 10.21: after Alt+Tab the game redraws its screen and drops the music panel: draw it again
		CvEventManager.CvEventManager.onWindowActivation(self, argsList)
		try:
			if argsList[0]:
				import AoaMusic_1
				AoaMusic_1.windowBack()
		except:
			pass

	def onUnInit(self, argsList):
		try:
			import AoaMusic_1
			AoaMusic_1.stopNow()
		except:
			pass
		CvEventManager.CvEventManager.onUnInit(self, argsList)

	def onGameUpdate(self, argsList):
		# 10.15: the music player's clock. Called many times a second; the player itself only works once a second.
		try:
			import AoaMusic_1
			AoaMusic_1.tick('slice')
		except:
			pass

	def ffhEventApply(self, playerID, netUserData, popupReturn):
		try:
			iButton = popupReturn.getButtonClicked()
			handleEventClick(iButton, playerID)
		except:
			logError("ffhEventApply")
		return 0

	def ffhEventBegin(self, argsList):
		return 0

	def wbManaApply(self, playerID, netUserData, popupReturn):
		try:
			wbManaClicked(popupReturn.getButtonClicked())
		except:
			logError("wbManaApply")
		return 0

	def onGameStart(self, argsList):
		_unbowed[0] = None
		crossing().reset()
		try:
			import AoaMusic_1
			AoaMusic_1.newGame()
		except:
			pass
		CvEventManager.CvEventManager.onGameStart(self, argsList)
		_turnOf[0] = -1
		_slowAI[0] = None
		_emberOn.clear()
		perpReset()
		try:
			getState()
			fiveWellsStartSwap()
			updateHud()
		except:
			logError("onGameStart")
		try:
			diplomaticStart()
		except:
			logError("diplomaticStart")
		try:
			smugglersStarts()
		except:
			logError("onGameStart")
		try:
			if not crossing().isCrossing():
				spawnWild()
		except:
			logError("spawnWild")
		try:
			crossing().gameStart()      # 11.7: Ashen Crossing
		except:
			logError("crossing start")
		try:
			spawnPirates()
		except:
			logError("spawnPirates")
		try:
			spawnSpire()
		except:
			logError("spawnSpire")
		try:
			fullCivNames()          # 12.8
		except:
			logError("fullCivNames")
		try:
			spawnWound()            # 12.0
		except:
			logError("spawnWound")
		try:
			spawnGarden()           # 12.8: Cycle's End
		except:
			logError("spawnGarden")
		try:
			st = getState()
			ashSeed(st)             # 11.13: the map's starting ash takes its fixed yields
			putState(st)
		except:
			logError("ashSeed")
		try:
			# queue the opening windows now (scenario starts may not send the first turn-start event)
			for i in range(gc.getMAX_CIV_PLAYERS()):
				p = gc.getPlayer(i)
				if p.isAlive() and p.isHuman() and not p.isMinorCiv():
					_introPending[i] = 1
		except:
			logError("onGameStart intro")
		_movie['wanted'] = 1
		if isUnbowed():
			_movie['wanted'] = 0      # no intro movie in the Unbowed scenario
			try:
				# 10.11: the four faiths placed by the scenario count as founded, so no one founds them again
				for r in ("RELIGION_CONFUCIANISM", "RELIGION_BUDDHISM", "RELIGION_HINDUISM", "RELIGION_JUDAISM"):
					e = iid(r)
					if e != -1 and not gc.getGame().getHolyCity(e).isNone():
						try:
							gc.getGame().setReligionSlotTaken(e, True)
						except:
							pass
			except:
				logError("unbowed faiths")
		_movie['open'] = 0

	def onLoadGame(self, argsList):
		ret = CvEventManager.CvEventManager.onLoadGame(self, argsList)
		_movie['wanted'] = 0
		try:
			import AoaMusic_1
			AoaMusic_1.newGame()
		except:
			pass
		_unbowed[0] = None
		_turnOf[0] = -1
		_slowAI[0] = None
		_wound[0] = -2
		try:
			cycle().resetCache()      # 12.8
		except:
			pass
		_emberOn.clear()
		_ownCount.clear()
		perpReset()
		try:
			updateHud()
		except:
			logError("onLoadGame")
		return ret

	def onKbdEvent(self, argsList):
		ret = CvEventManager.CvEventManager.onKbdEvent(self, argsList)
		try:
			if argsList[0] == self.EventKeyDown and int(argsList[1]) == int(InputTypes.KB_M) and self.bCtrl and self.bShift:
				if hasArcane(gc.getGame().getActivePlayer()):      # 12.8: no Ritual Advisor before Arcane Lore
					openRitualAdvisor()
				return 1
			if argsList[0] == self.EventKeyDown and int(argsList[1]) == int(InputTypes.KB_N) and self.bCtrl and self.bShift:
				openManaAdvisor()
				return 1
		except:
			logError("onKbdEvent")
		return ret

	def onPlotFeatureRemoved(self, argsList):
		ret = CvEventManager.CvEventManager.onPlotFeatureRemoved(self, argsList)
		try:
			pPlot = argsList[0]
			iFeature = argsList[1]
			if iFeature == fallout() and fallout() != -1:
				st = getState()
				restoreAfterAshfall(st, pPlot, True)
				putState(st)
		except:
			logError("onPlotFeatureRemoved")
		try:
			if argsList[1] in kinFeatures():
				kinFeatureGone(argsList[0])
		except:
			logError("kinFeatureGone")
		return ret

	def onBeginGameTurn(self, argsList):
		CvEventManager.CvEventManager.onBeginGameTurn(self, argsList)
		_turnOf[0] = -1
		if TIMING:
			timingReport(argsList[0])
			t0 = time.clock()
		try:
			armageddonTurn(argsList[0])
		except:
			logError("onBeginGameTurn")
		try:
			crossing().gameTurn(argsList[0])     # 11.7
		except:
			logError("crossing turn")
		try:
			if argsList[0] % 10 == 0 and argsList[0] > 0 and not crossing().isCrossing():
				topUpWild()
		except:
			logError("topUpWild")
		try:
			if argsList[0] % 10 == 5 and argsList[0] > 0:
				pirateFleet()
		except:
			logError("pirateFleet")
		try:
			spireTurn(argsList[0])
		except:
			logError("spireTurn")
		if TIMING:
			tAdd("armageddon", t0)

	def onBeginPlayerTurn(self, argsList):
		CvEventManager.CvEventManager.onBeginPlayerTurn(self, argsList)
		if TIMING:
			t0 = time.clock()
		_turnOf[0] = argsList[1]
		seaHolyCheck()
		try:
			if gc.getPlayer(argsList[1]).isHuman():
				flushMessages(argsList[1])
		except:
			logError("flushMessages")
		try:
			if gc.getPlayer(argsList[1]).isHuman():
				spireRumor(argsList[1])
		except:
			logError("spireRumor")
		try:
			if DIAG and gc.getPlayer(argsList[1]).isHuman():
				diagReport(argsList[1])
		except:
			logError("diagReport")
		try:
			if gc.getPlayer(argsList[1]).isHuman():
				unbowedTurn(argsList[1])
		except:
			logError("unbowedTurn")
		try:
			iTurn, iPlayer = argsList
			self.playerTurn(iTurn, iPlayer)
		except:
			logError("onBeginPlayerTurn")
		try:
			woundMadness(argsList[1])      # 12.0
		except:
			logError("woundMadness")
		try:
			iP = argsList[1]
			pP = gc.getPlayer(iP)
			if iP != gc.getBARBARIAN_PLAYER() and not pP.isMinorCiv() and pP.isAlive():
				perpTurn(iP)
		except:
			logError("perpTurn")
		try:
			if gc.getPlayer(argsList[1]).isHuman():
				checkTwinPathsNote(argsList[1])
				cycle().checkMythsNote(argsList[1])      # 12.8
		except:
			logError("checkTwinPathsNote")
		try:
			if gc.getPlayer(argsList[1]).isHuman():
				throneTurn(argsList[1])
		except:
			logError("throneTurn")
		try:
			if gc.getPlayer(argsList[1]).isHuman():
				masterTurn(argsList[1])
		except:
			logError("masterTurn")
		try:
			iP = argsList[1]
			if iP != gc.getBARBARIAN_PLAYER():
				faithPlayerTurn(iP)
		except:
			logError("faithPlayerTurn")
		try:
			iP = argsList[1]
			if iP != gc.getBARBARIAN_PLAYER():
				devotionTurn(iP)
		except:
			logError("devotionTurn")
		try:
			iP = argsList[1]
			if iP != gc.getBARBARIAN_PLAYER() and gc.getPlayer(iP).isAlive():
				spells().leyLinkTurn(iP)
		except:
			logError("leyLinkTurn")
		try:
			iP = argsList[1]
			if iP != gc.getBARBARIAN_PLAYER() and gc.getPlayer(iP).isAlive():
				raceTurn(iP, argsList[0])
		except:
			logError("raceTurn")
		if TIMING:
			try:
				if argsList[1] == gc.getBARBARIAN_PLAYER():
					tAdd("hellspawn", t0)
				elif gc.getPlayer(argsList[1]).isHuman():
					tAdd("human", t0)
				else:
					tAdd("players", t0)
			except:
				pass

	def onCityRazed(self, argsList):
		CvEventManager.CvEventManager.onCityRazed(self, argsList)
		try:
			st = getState()
			armRaise(st, argsList[1], RAZE_PENALTY)
			try:
				spireRazed(argsList[0], argsList[1], st)      # 11.1
			except:
				logError("spireRazed")
			try:
				if gc.getPlayer(argsList[1]).isHuman():
					chronLog(argsList[1], "cityrazed", argsList[0].getName(), "", st)
			except:
				logError("chronRazed")
			putState(st)
		except:
			logError("onCityRazed")

	def onProjectBuilt(self, argsList):
		ret = CvEventManager.CvEventManager.onProjectBuilt(self, argsList)
		try:
			pCity, iProject = argsList
			if iProject == iid("PROJECT_MANHATTAN_PROJECT"):
				st = getState()
				if st.get('ember', -1) < 0:
					st['ember'] = gc.getGame().getGameTurn()
					putState(st)
					msgAllHumans("The Ashfire Rite is complete. The Elder Age is over, and the Ember Age begins.")
		except:
			logError("onProjectBuilt")
		return ret

	def onGoodyReceived(self, argsList):
		CvEventManager.CvEventManager.onGoodyReceived(self, argsList)
		try:
			emberGrant(argsList[0], 'village')
		except:
			logError("onGoodyReceived")

	def onBuildingBuilt(self, argsList):
		CvEventManager.CvEventManager.onBuildingBuilt(self, argsList)
		try:
			if gc.getBuildingInfo(argsList[1]).getType() == "BUILDING_NATIONAL_EPIC":
				unbowedSagaBuilt(argsList[0])
		except:
			logError("unbowedSagaBuilt")
		try:
			faithBuildingBuilt(argsList[0], gc.getBuildingInfo(argsList[1]).getType(), argsList[0].getOwner())
		except:
			logError("faithBuildingBuilt")
		try:
			if argsList[1] == iid(COURT):
				courtBuilt(argsList[0])      # 12.4
		except:
			logError("courtBuilt")
		try:
			if argsList[1] == iid(ACADEMY):
				academySync(argsList[0], veilBand(getState()['arm']))
			if argsList[1] == iid(VILLA):
				villaSync(argsList[0], villaBand(getState()['arm']))      # 12.5
		except:
			logError("academyBuilt")
		try:
			hearthBuilt(argsList[0], argsList[1])
		except:
			logError("hearthBuilt")
		try:
			if gc.getBuildingInfo(argsList[1]).getType() == HUNTRESS:
				huntressBuilt(argsList[0])
		except:
			logError("huntressBuilt")
		try:
			if gc.getBuildingInfo(argsList[1]).getType() == spells().PAGODA:
				spells().pagodaSync(argsList[0].getOwner())
		except:
			logError("pagoda built")
		try:
			if gc.getBuildingInfo(argsList[1]).getBuildingClassType() == iid("BUILDINGCLASS_PALACE"):
				raceCities(argsList[0].getOwner())
			if gc.getBuildingInfo(argsList[1]).getType() == "BUILDING_HOLY_ROMAN_RATHAUS":
				faithCountSync(argsList[0])
		except:
			logError("race palace built")
		try:
			pCity, iBuilding = argsList
			handleBuildingBuilt(pCity, iBuilding)
		except:
			logError("onBuildingBuilt")

	def onUnitCreated(self, argsList):
		CvEventManager.CvEventManager.onUnitCreated(self, argsList)
		try:
			spells().leyLinkUnit(argsList[0])
		except:
			logError("leyLinkUnit")

	def onUnitBuilt(self, argsList):
		CvEventManager.CvEventManager.onUnitBuilt(self, argsList)
		try:
			aegisBuilt(argsList[0], argsList[1])
		except:
			logError("aegisBuilt")
		try:
			faithUnitBuilt(argsList[0], argsList[1])
		except:
			logError("faithUnitBuilt")
		try:
			wheelMarkBuilt(argsList[0], argsList[1])
		except:
			logError("wheelMarkBuilt")
		try:
			spells().unitBuilt(argsList[0], argsList[1])
		except:
			logError("spells unitBuilt")
		try:
			raceUnitBuilt(argsList[0], argsList[1])
		except:
			logError("raceUnitBuilt")
		try:
			wayUnitBuilt(argsList[0], argsList[1])
		except:
			logError("wayUnitBuilt")
		try:
			if argsList[1].isHasPromotion(iid(VEILSWORN)):
				veilUnitSync(argsList[1], veilBand(getState()['arm']))
			if argsList[1].isHasPromotion(iid(VOIDTOUCHED)):
				voidUnitSync(argsList[1], voidBand(getState()['arm']))
		except:
			logError("veilUnitBuilt")
		try:
			huntressUnitBuilt(argsList[0], argsList[1])
		except:
			logError("huntressUnitBuilt")
		try:
			spells().tcBuilt(argsList[0], argsList[1])
		except:
			logError("tcBuilt")
		try:
			perpExperience(argsList[0], argsList[1])
		except:
			logError("perpExperience")
		try:
			n = unitTypeName(argsList[1])
			if n == "UNIT_AOA_SEEDBEARER" or n == "UNIT_AOA_GARDEN_MAUL":
				cycle().unitBuilt(argsList[0], argsList[1], n)      # 12.8
				return
		except:
			logError("cycle unitBuilt")
		try:
			pCity, pUnit = argsList
			side = heroSide(unitTypeName(pUnit))
			if side is None:
				return
			iOwner = pUnit.getOwner()
			st = getState()
			setHeroState(st, iOwner, side, 1)
			chronLog(iOwner, "hero_" + side, pCity.getName(), "", st)
			if gc.getPlayer(iOwner).isHuman():
				throneHero(st, iOwner, side)
			if side == 'evil':
				armRaise(st, iOwner, DREAD_COUNTER)
				text = TEXT_DREAD
				rum = RUMOR_DREAD
			else:
				st['mana'][iOwner] = st['mana'].get(iOwner, 0) + PRELATE_MANA
				text = TEXT_PRELATE
				rum = RUMOR_PRELATE
			putState(st)
			msg(iOwner, text.replace("[city]", pCity.getName()), pCity.getX(), pCity.getY())
			rumor(iOwner, rum)
			updateHud()
		except:
			logError("onUnitBuilt")

	def onUnitLost(self, argsList):
		CvEventManager.CvEventManager.onUnitLost(self, argsList)
		try:
			spells().unitLost(argsList[0])
		except:
			logError("spells unitLost")
		try:
			if argsList[0].getUnitType() == iid("UNIT_AOA_MONK"):
				spells().monkLeft(argsList[0])
		except:
			logError("monkLeft")
		try:
			if argsList[0].getUnitType() == iid("UNIT_AOA_SEEDBEARER"):
				cycle().unitLost(argsList[0])      # 12.8
				return
		except:
			logError("cycle unitLost")
		try:
			pUnit = argsList[0]
			side = heroSide(unitTypeName(pUnit))
			if side is None:
				return
			iOwner = pUnit.getOwner()
			st = getState()
			setHeroState(st, iOwner, side, 2)
			chronLog(iOwner, "fall_" + side, "", "", st)
			called = heroCallFall(st, iOwner, side, pUnit)
			putState(st)
			if called:
				msg(iOwner, "%s has fallen, but his calling is not finished. He will rise again in his wonder's city in %d turns." % (HERO_SIDES[side][2], HERO_CALL_TURNS))
			else:
				msg(iOwner, "%s has fallen. If you hold his wonder, the Rekindling can bring him back." % HERO_SIDES[side][2])
		except:
			logError("onUnitLost")

	def onCombatResult(self, argsList):
		CvEventManager.CvEventManager.onCombatResult(self, argsList)
		unbowedCalm()
		try:
			captureSea(argsList[0], argsList[1])
		except:
			logError("captureSea")
		try:
			faithKill(argsList[0])
		except:
			logError("faithKill")
		try:
			wheelReturn(argsList[1])
		except:
			logError("wheelReturn")
		noteBattle(argsList[1])
		try:
			spells().combatWon(argsList[0])
		except:
			logError("spells combatWon")
		try:
			pWinner = argsList[0]
			iOwner = pWinner.getOwner()
			if iOwner == gc.getBARBARIAN_PLAYER():
				return
			name = unitTypeName(pWinner)
			gain = WIN_MANA.get(name, 0)
			if hasTraitName(iOwner, "TRAIT_MALEFIC"):
				gain = gain + MALEFIC_WIN_MANA
			relief = WIN_RELIEF.get(name, 0)
			crowns = WIN_CROWNS.get(name, 0)
			if crowns:
				gc.getPlayer(iOwner).changeGold(crowns)
			if gain == 0 and relief == 0:
				return
			st = getState()
			if gain:
				st['mana'][iOwner] = st['mana'].get(iOwner, 0) + gain
			if relief:
				st['arm'] = max(0, st['arm'] - relief)
			putState(st)
			updateHud()
		except:
			logError("onCombatResult")

	def onUnitMove(self, argsList):
		CvEventManager.CvEventManager.onUnitMove(self, argsList)
		# Called for every move of every unit on the map: only the two heroes matter here,
		# so everything else leaves after one number comparison.
		if TIMING:
			t0 = time.clock()
		try:
			if _wound[0] is not None:
				woundTurnBack(argsList[0], argsList[1], argsList[2])      # 12.0
		except:
			logError("woundTurnBack")
		try:
			t = argsList[1].getUnitType()
			if t == iid("UNIT_AOA_MONK"):
				try:
					spells().monkLeft(argsList[1])      # 11.17: Meditate ends when the Monk leaves
				except:
					logError("monkLeft")
				return
			if t == iid("UNIT_AOA_SEEDBEARER"):
				try:
					cycle().unitMoved(argsList[0], argsList[1])      # 12.8: the Garden of the World and the five wells
				except:
					logError("cycle unitMoved")
				return
			if t != iid("UNIT_EMBER_PRELATE") and t != iid("UNIT_DREAD_MARSHAL"):
				if TIMING:
					tAdd("unitMove", t0)
				return
		except:
			pass
		try:
			pPlot = argsList[0]
			pUnit = argsList[1]
			iFall = fallout()
			if iFall != -1 and pPlot.getFeatureType() == iFall and unitTypeName(pUnit) == "UNIT_EMBER_PRELATE":
				st = getState()
				setFeature(pPlot, -1)
				restoreAfterAshfall(st, pPlot)
				putState(st)
		except:
			logError("onUnitMove")
		try:
			noteHeroVisit(argsList[0], argsList[1])
		except:
			logError("noteHeroVisit")
		if TIMING:
			tAdd("unitMove", t0)

	def onUnitSpreadReligionAttempt(self, argsList):
		"A missionary never fails to spread its owner's State religion in the owner's own cities."
		try:
			base = CvEventManager.CvEventManager.onUnitSpreadReligionAttempt
		except:
			base = None
		if base is not None:
			base(self, argsList)
		bRallied = False
		try:
			pUnit = argsList[0]
			iReligion = argsList[1]
			if not argsList[2]:
				iOwner = pUnit.getOwner()
				if gc.getPlayer(iOwner).getStateReligion() == iReligion and iReligion >= 0:
					pCity = pUnit.plot().getPlotCity()
					if pCity is not None and not pCity.isNone() and pCity.getOwner() == iOwner and not pCity.isHasReligion(iReligion):
						pCity.setHasReligion(iReligion, True, True, False)
						bRallied = True
						msg(iOwner, "Your faithful rally behind the missionary, and the faith takes hold in %s." % pCity.getName(), pCity.getX(), pCity.getY())
		except:
			logError("onUnitSpreadReligionAttempt")
		try:
			# 10.11: a spread the faithful rallied counts as a success (it uses the Cleric's spread)
			spells().spreadAttempt(argsList[0], argsList[1], argsList[2] or bRallied)
		except:
			logError("spells spreadAttempt")

	def onUnitKilled(self, argsList):
		try:
			CvEventManager.CvEventManager.onUnitKilled(self, argsList)
		except:
			pass
		try:
			spells().unitKilled(argsList[0], argsList[1])
		except:
			logError("spells unitKilled")
		try:
			graveKilled(argsList[0])      # 12.2
		except:
			logError("graveKilled")
		try:
			courtKill(argsList[1])        # 12.4
		except:
			logError("courtKill")

	def onUnitPromoted(self, argsList):
		try:
			CvEventManager.CvEventManager.onUnitPromoted(self, argsList)
		except:
			pass
		try:
			if argsList[1] == iid(VEILSWORN):
				veilUnitSync(argsList[0], veilBand(getState()['arm']))     # 11.17
			if argsList[1] == iid(VOIDTOUCHED):
				voidUnitSync(argsList[0], voidBand(getState()['arm']))
		except:
			logError("veilsworn learned")
		try:
			spells().unitPromoted(argsList[0], argsList[1])
		except:
			logError("spells unitPromoted")
		try:
			aiCounterPromotion(argsList[0], argsList[1])     # 12.0
		except:
			logError("aiCounterPromotion")

	def onUnitGifted(self, argsList):
		try:
			CvEventManager.CvEventManager.onUnitGifted(self, argsList)
		except:
			pass
		try:
			spells().unitGifted(argsList[0], argsList[1])
		except:
			logError("spells unitGifted")

	def onPlotPicked(self, argsList):
		try:
			CvEventManager.CvEventManager.onPlotPicked(self, argsList)
		except:
			pass
		try:
			spells().plotPicked(argsList[0])
		except:
			logError("spells plotPicked")

	def onModNetMessage(self, argsList):
		try:
			iData1, iData2, iData3, iData4, iData5 = argsList
			if not netApply(iData1, iData2, iData3, iData4, iData5):
				spells().netMessage(iData1, iData2, iData3, iData4, iData5)
		except:
			logError("spells netMessage")

	def onImprovementBuilt(self, argsList):
		CvEventManager.CvEventManager.onImprovementBuilt(self, argsList)
		_wellCache.clear()
		try:
			iImprovement = argsList[0]
			iX = argsList[1]
			iY = argsList[2]
			if iImprovement == leyWell() and iImprovement != -1:
				iOwn = CyMap().plot(iX, iY).getOwner()
				if iOwn >= 0 and gc.getPlayer(iOwn).isHuman():
					st = getState()
					if (iX, iY) in st['nodes']:
						chronLog(iOwn, "leywell", SOURCE_TYPES[sourceTypeOf(st, st['nodes'].index((iX, iY)))][0], "", st)
						putState(st)
			tameLoad()
			if iImprovement in _tameImp:
				spawnTamed(iX, iY, iImprovement)
			faithNearPlot(iX, iY)
			if iImprovement == iid("IMPROVEMENT_ASHEN_RENEWAL"):
				renewalDone(iX, iY)
			if iImprovement == iid(HERDS_IMP):
				herdsDone(iX, iY)
			if iImprovement == iid("IMPROVEMENT_ASH_RITE"):
				p = CyMap().plot(iX, iY)
				st = getState()
				placeAshfall(st, p)
				putState(st)
		except:
			logError("onImprovementBuilt")

	def onPlayerChangeStateReligion(self, argsList):
		CvEventManager.CvEventManager.onPlayerChangeStateReligion(self, argsList)
		try:
			heraldsReligionChanged(argsList[0], argsList[1])
		except:
			logError("heralds faith lock")

	def onCityBuilt(self, argsList):
		CvEventManager.CvEventManager.onCityBuilt(self, argsList)
		try:
			pCity = argsList[0]
			if gc.getPlayer(pCity.getOwner()).isHuman():
				chronLog(pCity.getOwner(), "cityfounded", pCity.getName())
		except:
			logError("onCityBuilt")
		try:
			spells().pagodaSync(argsList[0].getOwner())
		except:
			logError("pagoda city built")
		try:
			heraldsCityBuilt(argsList[0])
		except:
			logError("heralds city built")
		try:
			raceCities(argsList[0].getOwner())
		except:
			logError("race city built")

	def onCityAcquired(self, argsList):
		CvEventManager.CvEventManager.onCityAcquired(self, argsList)
		try:
			wornPlayer(argsList[1])
		except:
			logError("worn acquired")
		try:
			if argsList[2].getNumRealBuilding(iid(ACADEMY)) > 0:
				academySync(argsList[2], veilBand(getState()['arm']))
			villaSync(argsList[2], villaBand(getState()['arm']))      # 12.5
		except:
			logError("academy acquired")
		unbowedCalm()
		try:
			chronCity(argsList[0], argsList[1], argsList[2], argsList[3], argsList[4])
		except:
			logError("onCityAcquired")
		try:
			faithCityAcquired(argsList[0], argsList[1], argsList[2])
		except:
			logError("faithCityAcquired")
		try:
			spells().pagodaSync(argsList[1])
			spells().pagodaSync(argsList[0])
		except:
			logError("pagoda city acquired")
		try:
			raceCities(argsList[0])
			raceCities(argsList[1])
		except:
			logError("race city acquired")
		try:
			unbowedCityLost(argsList[0], argsList[2])
		except:
			logError("unbowedCityLost")
		try:
			spireTaken(argsList[0], argsList[1], argsList[2])
		except:
			logError("spireTaken")
		try:
			crossing().cityAcquired(argsList[0], argsList[1], argsList[2])     # 11.7
		except:
			logError("crossing city")
		try:
			cycle().cityAcquired(argsList[0], argsList[1], argsList[2])     # 12.8: a path's wonder or the Garden of the World
		except:
			logError("cycle city")

	def onCityAcquiredAndKept(self, argsList):
		try:
			CvEventManager.CvEventManager.onCityAcquiredAndKept(self, argsList)
		except:
			pass
		try:
			spireKept(argsList[0], argsList[1])
		except:
			logError("spireKept")

	def onCityGrowth(self, argsList):
		try:
			CvEventManager.CvEventManager.onCityGrowth(self, argsList)
		except:
			pass
		try:
			pCity = argsList[0]
			if hasBuilding(pCity, FAITH_TEMPLES['wheel']):
				st = getState()
				if faithSync(st, pCity):
					putState(st)
		except:
			logError("onCityGrowth")
		try:
			raceGrowth(argsList[0])
		except:
			logError("raceGrowth")

	def onReligionSpread(self, argsList):
		CvEventManager.CvEventManager.onReligionSpread(self, argsList)
		try:
			faithCountSync(argsList[2])
		except:
			logError("religion spread")

	def onReligionRemove(self, argsList):
		CvEventManager.CvEventManager.onReligionRemove(self, argsList)
		try:
			faithCountSync(argsList[2])
		except:
			logError("religion remove")

	def onCultureExpansion(self, argsList):
		try:
			CvEventManager.CvEventManager.onCultureExpansion(self, argsList)
		except:
			pass
		try:
			pCity = argsList[0]
			if hasBuilding(pCity, FAITH_TEMPLES['well']):
				st = getState()
				if faithSync(st, pCity):
					putState(st)
		except:
			logError("onCultureExpansion")

	def onImprovementDestroyed(self, argsList):
		try:
			CvEventManager.CvEventManager.onImprovementDestroyed(self, argsList)
		except:
			pass
		try:
			faithNearPlot(argsList[2], argsList[3])
		except:
			logError("onImprovementDestroyed")

	def onChangeWar(self, argsList):
		CvEventManager.CvEventManager.onChangeWar(self, argsList)
		try:
			chronWar(argsList[0], argsList[1], argsList[2])
		except:
			logError("onChangeWar")

	def onGoldenAge(self, argsList):
		CvEventManager.CvEventManager.onGoldenAge(self, argsList)
		try:
			if gc.getPlayer(argsList[0]).isHuman():
				chronLog(argsList[0], "goldenage")
				throneGolden(argsList[0])
		except:
			logError("onGoldenAge")

	def onReligionFounded(self, argsList):
		CvEventManager.CvEventManager.onReligionFounded(self, argsList)
		try:
			iReligion = argsList[0]
			iFounder = argsList[1]
			sea = None
			if iReligion == iid(SEA_FAITH):
				try:
					sea = seaHolyTarget(iReligion)
					if sea is not None:
						_seaHolyPending.append(iReligion)
				except:
					logError("seaHoly")
			if gc.getPlayer(iFounder).isHuman():
				holy = ""
				try:
					holy = gc.getGame().getHolyCity(iReligion).getName()
					if sea is not None:
						holy = sea.getName()
				except:
					pass
				chronLog(iFounder, "religion", gc.getReligionInfo(iReligion).getDescription(), holy)
		except:
			logError("onReligionFounded")

	def onTechAcquired(self, argsList):
		CvEventManager.CvEventManager.onTechAcquired(self, argsList)
		try:
			pass      # 12.8: no Arcane Lore window
		except:
			logError("arcaneLearned")
		try:
			wornTech(argsList[0], argsList[1])
		except:
			logError("wornTech")
		try:
			perpAcquired(argsList[0], argsList[2])
		except:
			logError("perpAcquired")
		try:
			if argsList[0] == iid(CARRY_TECH):
				eagleCarry(argsList[1])
		except:
			logError("eagleCarry")
		try:
			iPlayer = argsList[2]
			if iPlayer >= 0 and gc.getPlayer(iPlayer).isHuman():
				chronTech(iPlayer, argsList[0])
		except:
			logError("onTechAcquired")
		try:
			iPlayer = argsList[2]
			if iPlayer >= 0 and gc.getPlayer(iPlayer).isHuman() and argsList[3]:     # not for techs handed out at the start
				radiantLore(iPlayer, argsList[0])
		except:
			logError("radiantLore")

	def onGreatPersonBorn(self, argsList):
		CvEventManager.CvEventManager.onGreatPersonBorn(self, argsList)
		try:
			pUnit = argsList[0]
			iPlayer = argsList[1]
			pCity = argsList[2]
			if gc.getPlayer(iPlayer).isHuman():
				chronLog(iPlayer, "greatperson", gc.getUnitInfo(pUnit.getUnitType()).getDescription(), pCity.getName())
		except:
			logError("onGreatPersonBorn")

	def playerTurn(self, iTurn, iPlayer):
		pPlayer = gc.getPlayer(iPlayer)
		try:
			if iPlayer != gc.getBARBARIAN_PLAYER() and pPlayer.isAlive():
				selfSufficientSync(iPlayer)
		except:
			logError("selfSufficientSync")
		if iPlayer == gc.getBARBARIAN_PLAYER():
			st = getState()
			bandsTurn(st)
			putState(st)
			return
		if pPlayer.isMinorCiv():
			return
		if not pPlayer.isAlive():
			return
		if pPlayer.isHuman():
			st = getState()
			if iPlayer not in st.get('welcomed', []):
				_introPending[iPlayer] = 1
		if pPlayer.getNumCities() == 0:
			return
		_wellCache.pop(iPlayer, None)
		st = getState()
		try:
			diplomaticTurn(st, iPlayer)
		except:
			logError("diplomaticTurn")
		try:
			voidCalmTurn(iPlayer)
		except:
			logError("voidCalmTurn")
		try:
			pastoralTurn(st, iPlayer)      # 12.2
		except:
			logError("pastoralTurn")
		try:
			courtTurn(st, iPlayer)         # 12.4
		except:
			logError("courtTurn")
		human = pPlayer.isHuman()
		pMap = CyMap()

		income = 0
		(c, it) = pPlayer.firstCity(False)
		while c:
			income = income + cityMana(c)
			(c, it) = pPlayer.nextCity(it, False)

		idx = 0
		iTeam = pPlayer.getTeam()
		seen = st['seen'].get(iTeam, [])
		typeseen = st['typeseen'].get(iTeam, [])
		concord = hasCivic(iPlayer, DEVO_CONCORD)
		iWell = leyWell()
		concordWells = 0
		iFav = favoriteSource(iPlayer)
		favy = st.setdefault('favy', {})
		arcane = hasArcane(iPlayer)
		for (x, y) in st['nodes']:
			p = pMap.plot(x, y)
			if p.getOwner() == iPlayer:
				income = income + nodeMana(p)
				if concord and iWell != -1 and p.getImprovementType() == iWell:
					concordWells = concordWells + 1
			# 10.0: the favorite source's Ley Wells give +1 food, +1 hammer, +1 crown on the tile (same pass, no extra loop)
			cur = favy.get(idx, -1)
			if cur == iPlayer or iFav != -1:
				want = (iFav != -1 and p.getOwner() == iPlayer and iWell != -1 and p.getImprovementType() == iWell and sourceTypeOf(st, idx) == iFav)
				if want and cur != iPlayer:
					if cur != -1:
						favYield(x, y, -1)
					favYield(x, y, 1)
					favy[idx] = iPlayer
				elif cur == iPlayer and not want:
					favYield(x, y, -1)
					del favy[idx]
			if human and (idx not in seen) and p.isRevealed(iTeam, False):      # 12.8: shown before Arcane Lore too
				seen.append(idx)
				t = sourceTypeOf(st, idx)
				try:
					CyEngine().addSign(p, iPlayer, SOURCE_TYPES[t][0])
				except:
					pass
				if t not in typeseen:
					text = "You have discovered %s. %s" % (aOrAn(SOURCE_TYPES[t][0]), SOURCE_TYPES[t][1])
					if not typeseen:
						text = text + "\n\n" + (FIRST_SOURCE_NOTE % MANA_PER_NODE)
					typeseen.append(t)
					msg(iPlayer, text, x, y)
			idx = idx + 1
		st['seen'][iTeam] = seen
		st['typeseen'][iTeam] = typeseen

		pct = 0
		if hasTraitName(iPlayer, "TRAIT_MAGICAL"):
			pct = pct + MAGICAL_MANA_PCT
		if spireCodex(iTeam):
			pct = pct + CODEX_MANA_PCT      # 11.1: the Ancient Codex
		if income > 0 and pct:
			income = income + income * pct // 100
		if hasCivic(iPlayer, MEMORY_CIVIC):
			income = income + MEMORY_MANA       # 11.13: Memory of the Elders
		if hasArcane(iPlayer):
			st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) + income
		else:
			st['mana'][iPlayer] = 0          # 12.7: without Arcane Lore all mana is lost
		if concordWells:
			pPlayer.changeGold(CONCORD_CROWNS * concordWells)
		try:
			rationalLore(iPlayer)
		except:
			logError("rationalLore")
		if not human:
			casts = 0
			while casts < 3 and castRandom(st, iPlayer):
				casts = casts + 1

		inc = st.get('income', {})
		inc[iPlayer] = income
		st['income'] = inc
		if human:
			try:
				checkHeroes(st, iPlayer)
				heroCallTurn(st, iPlayer)
			except:
				logError("checkHeroes")
			try:
				chronOfferCheck(st, iPlayer)
			except:
				logError("chronOfferCheck")
			try:
				checkEvents(st, iPlayer)
			except:
				logError("checkEvents")
		try:
			updateMastery(st, iPlayer)
			circleTurn(iPlayer)
		except:
			logError("aegisTurn")
		try:
			spells().playerTurn(st, iPlayer)
		except:
			logError("spells playerTurn")
		putState(st)
		if iPlayer == gc.getGame().getActivePlayer():
			updateHud()
