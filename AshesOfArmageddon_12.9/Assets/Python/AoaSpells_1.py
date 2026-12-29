## AoaSpells_1.py - Ashes of Armageddon 9.6: unit spells, Clerics, Paladins and Mages.
##
## Python 2.4 (what BtS ships): no 'x if y else z', no 'with', no any()/all().
##
## Nothing here runs every turn for every unit. The spell buttons are worked out only for the selected unit,
## when the bottom bar is redrawn. Turn-start work is limited to a few short lists (Insight cities and
## Ancestor Spirits that are about to fade) and to AI casters.

from CvPythonExtensions import *
import CvUtil
try:
	import cPickle as pickle
except:
	import pickle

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

# ---------------------------------------------------------------- the spells
# Source numbers are the mod's mana source numbers: 0 Celestial, 1 Life, 2 Mind, 3 Spirit, 4 Primal.
SOURCE_NAMES = ("Celestial", "Life", "Mind", "Spirit", "Primal")
SOURCE_PROMOS = ("PROMOTION_SOURCE_CELESTIAL", "PROMOTION_SOURCE_LIFE", "PROMOTION_SOURCE_MIND", "PROMOTION_SOURCE_SPIRIT", "PROMOTION_SOURCE_PRIMAL")
TIER_COST = (0, 50, 100, 300)
COST_STEP = 10            # each cast raises that spell's price for that unit by this percent of its base price
BTN_BASE = 7700           # button numbers: 7700 + spell, 7750 + faith action

# (key, name, source, tier)
SPELLS = [("mending", "Mending Light", 1, 1), ("harvest", "Bountiful Harvest", 1, 2), ("sanctuary", "Sanctuary of Life", 1, 3),
          ("starchild", "Star Child", 0, 1), ("starfall", "Starfall", 0, 2), ("gate", "Celestial Gate", 0, 3),
          ("mindshare", "Mind Share", 2, 1), ("insight", "Insight", 2, 2), ("dominate", "Dominate", 2, 3),
          ("shift", "Spirit Shift", 3, 1), ("ghost", "Ghost Step", 3, 2), ("ancestors", "Call the Ancestors", 3, 3),
          ("earthshake", "Earth Shake", 4, 1), ("flameball", "Flameball", 4, 2), ("worldbreaker", "Worldbreaker", 4, 3),
          ("devotion", "Devotion", -1, 1), ("shadow", "Shadow", -1, 1),
          ("lightning", "Lightning Bolt", -1, 1), ("meditate", "Meditate", -1, 1),
          ("mendveil", "Mend the Veil", -1, 1),
          ("raisedead", "Raise Dead", -1, 1), ("raisegreater", "Raise Greater Zombie", -1, 2),
          ("creation", "Glorious Creation", -1, 2), ("devour", "Devour Life", -1, 1),
          ("spreadgarden", "Spread the New Garden", -1, 2)]     # 12.8: Garden Maul     # 12.5: Valaria     # 12.4: Akalan     # 12.2: Thanalos     # 11.17: Veil Keeper, once per unit, free     # 10.16: from the Stormcaller promotion, any Magical unit     # 10.1: source -1 = needs no source promotion
SPELL_INDEX = {}
for _i in range(len(SPELLS)):
	SPELL_INDEX[SPELLS[_i][0]] = _i
SPELL_HELP = {
	"mending": "Fully heals the 5 most damaged units of yours on this tile.",
	"harvest": "The city this unit stands in gains 1 population.",
	"sanctuary": "Fully heals every unit you own.",
	"starchild": "Summons a Star Child on this tile: strength 4, 2 moves. It stays for good and costs upkeep like any unit.",
	"starfall": "The 3 strongest enemy units on the strongest adjacent enemy stack lose 20% of their health (Gunpowder units 25%). Can kill.",
	"gate": "Sends every unit of yours on this tile to a tile you have explored (land units to land, ships to water). Not into the lands of a civ you are at war with or have no Open Borders with, and not onto enemy units. They arrive unable to move or attack until your next turn.",
	"mindshare": "+2 experience to every unit of yours on this tile.",
	"insight": "The city this unit stands in gets +25% research for 10 turns. Casting it again there restarts the 10 turns.",
	"dominate": "Takes control of one adjacent enemy unit (not units with Unbroken Mind or units that cannot fight). Chance to fail: 5% + 1% per point of the target's strength, at most 40%. A unit can hold only one dominated unit at a time.",
	"shift": "Every unit of yours on this tile gains Spirit Shift (+10% defense in cities, on hills and in forest and jungle). Once per unit.",
	"ghost": "Every unit of yours on this tile gains Ghost Step (+1 move, for good). Once per unit.",
	"ancestors": "Two Ancestor Spirits appear on this tile for 5 turns. Strength 10, +1 each time this unit has called them before, at most 30. Cannot be cast again while they remain.",
	"earthshake": "Lowers the defenses of an adjacent enemy city by 12%. If two are adjacent, hits the one with the most defense left.",
	"flameball": "Hits the 2 strongest units on an adjacent enemy stack you choose for 25% of their health each (Gunpowder units 31%). Can kill. The caster is not hurt.",
	"worldbreaker": "The 8 strongest adjacent enemy units lose 30% of their health (Gunpowder units 37%; can kill), and every adjacent enemy city's defenses drop to 0.",
	"devotion": "Every unit of yours on this tile gains Devoted (+5% strength). Once per unit.",
	"lightning": "The strongest enemy unit on a tile up to 2 away that you choose loses 30% of its health (Gunpowder units 37%). Can kill. Uses this unit's attack.",
	"devour": "Devours the weakest unit of yours on this tile: it dies and this Life-Lord gains +1 strength for good. Raises the Armageddon counter by 2.",
	"creation": "Creates a random new life form on this tile: a Wolf, Lion, Panther, Bear or Eagle, a Star Child, an Ancestor Spirit, a Zombie, a Greater Zombie or a Bladesworn. A Bladesworn also gives +1 happiness in all your cities for 10 turns.",
	"raisedead": "Raises a Zombie (strength 6) from a grave on or next to this unit's tile. The grave is used up.",
	"raisegreater": "Raises a Greater Zombie (strength 9) from a grave on or next to this unit's tile. The grave is used up.",
	"spreadgarden": "The New Garden spreads to the city this unit stands in (+2 health there), and the city gains 1 population. Each cast by this Garden Maul costs 100 mana more.",
	"mendveil": "Lowers the Armageddon counter by 2. Each Veil Keeper can do this once. Costs no mana.",
	"meditate": "The city this Monk stands in gets +10% research while the Monk stays there.",
	"shadow": "This Shadow Rider turns invisible: only Scouts and Explorers next to it can see it. It cannot attack or pillage while in shadow; Leave Shadow (free) makes it visible again."}
WARD_CUT = 25           # 10.16: Ward Line
HELL_GUNS = ("UNIT_HELLSPAWN_MUSKETMAN", "UNIT_HELLSPAWN_RIFLEMAN", "UNIT_HELLSPAWN_INFANTRY")   # 10.16: Hellspawn type, still gunpowder for spells
MENDING_MAX = 5
STARFALL_MAX = 3          # 12.0: most units each damage spell hits
FLAMEBALL_MAX = 2
WORLDBREAKER_MAX = 8
GUN_MAGIC = 25            # 10.1: Starfall, Flameball and Worldbreaker do this much more damage to Gunpowder units
DEVOTED = "PROMOTION_DEVOTED"
STAR_WAND = "PROMOTION_STAR_WAND"
FORGE = "BUILDING_SPANISH_CITADEL"       # the Artificer's Forge (Naldora)
WAND_PCT = 15
WAND_BTN = 7766
LEARN_BASE = 7740           # 10.11: Learn-a-source buttons 7740 + source (Celestial, Life, Mind, Spirit, Primal)
LEAVE_BTN = 7767
SHADOW_UNIT = "UNIT_SPANISH_CONQUISTADOR"
SHADOWED_UNIT = "UNIT_SHADOW_RIDER_SHADOWED"
SPIRES = "BUILDINGCLASS_ANGKOR_WAT"     # The Thousand Spires: religious units' limited faith actions +1
PAGODA = "BUILDING_SHWEDAGON_PAYA"      # The Gilded Pagoda
PAGODA_CLASS = "BUILDINGCLASS_SHWEDAGON_PAYA"
PAGODA_LEGACY = 2
_swapping = []

# which units cast what: unit type -> ('mage', max tier) / ('aegis', source, max tier) / ('list', [spell keys])
CASTERS = {"UNIT_AOA_APPRENTICE": ('mage', 1), "UNIT_AOA_ADEPT": ('mage', 2), "UNIT_AOA_ARCHMAGE": ('mage', 3),
           "UNIT_AOA_NECROMANCER": ('mage', 2), "UNIT_AOA_LICH": ('mage', 3),
           "UNIT_AOA_MASTER_WIZARD": ('mage', 3), "UNIT_AOA_LIFE_LORD": ('list', ["devour"]), "UNIT_AOA_FLESH_CRAFTER": ('list', ["mending", "creation"]),
           "UNIT_AOA_ORC_SHAMAN": ('mage', 1), "UNIT_AOA_CHIEF_SHAMAN": ('mage', 2), "UNIT_AOA_GRAND_SHAMAN": ('mage', 3),
           "UNIT_AOA_PALADIN_DAWN": ('list', ["mending", "devotion"]), "UNIT_AOA_PALADIN_HOLLOW": ('list', ["shift", "devotion"]),
           "UNIT_AOA_PALADIN_WELL": ('list', ["mindshare", "insight", "devotion"]), "UNIT_AOA_PALADIN_WHEEL": ('list', ["earthshake", "devotion"]),
           "UNIT_AOA_PALADIN_FLAME": ('list', ["earthshake", "devotion"]), "UNIT_AOA_PALADIN_SCROLL": ('list', ["starchild", "devotion"]),
           "UNIT_AOA_PALADIN_TIDE": ('list', ["shift", "devotion"]), "UNIT_AOA_CLERIC_WELL": ('list', ["mindshare"]),
           "UNIT_SPANISH_CONQUISTADOR": ('list', ["shadow"]), "UNIT_AOA_FYRDWELL": ('list', ["mending"]),
           "UNIT_AOA_MONK": ('list', ["meditate"]), "UNIT_AOA_VEIL_KEEPER": ('list', ["mendveil"]),
           "UNIT_AOA_SEEDBEARER": ('list', ["mending", "harvest", "sanctuary"]), "UNIT_AOA_GARDEN_MAUL": ('list', ["spreadgarden"])}
NO_SOURCE = ("UNIT_AOA_SEEDBEARER",)      # 12.8: casts its Life spells with no source promotion
AEGIS_KINDS = ("CELESTIAL", "LIFE", "MIND", "SPIRIT", "PRIMAL")
for _k in range(5):
	CASTERS["UNIT_AEGIS_%s_3" % AEGIS_KINDS[_k]] = ('aegis', _k, 1)
	CASTERS["UNIT_AEGIS_%s_4" % AEGIS_KINDS[_k]] = ('aegis', _k, 2)
	CASTERS["UNIT_AEGIS_%s_5" % AEGIS_KINDS[_k]] = ('aegis', _k, 3)

# the faiths: key -> (prefix, religion)
FAITHS = {'DAWN': ("CHRISTIAN", "RELIGION_CHRISTIANITY"), 'HOLLOW': ("ISLAMIC", "RELIGION_ISLAM"), 'WELL': ("BUDDHIST", "RELIGION_BUDDHISM"),
          'WHEEL': ("HINDU", "RELIGION_HINDUISM"), 'FLAME': ("JEWISH", "RELIGION_JUDAISM"), 'SCROLL': ("CONFUCIAN", "RELIGION_CONFUCIANISM"),
          'TIDE': ("TAOIST", "RELIGION_TAOISM")}
# faith actions: 0 clear Ashfall, 1 spread Ashfall, 2 raise temple, 3 raise monastery, 4 a hero's summon (11.6),
# 5 Embrace the End, 6 Peaceful Rest (12.6 Consoler of Sorrows)
ACT_NAMES = ("Cleanse Ashfall", "Spread Ashfall", "Raise Temple", "Raise Monastery", "Summon", "Embrace the End", "Peaceful Rest")
RISEN = "UNIT_AOA_RISEN_SOLDIER"
ANCESTOR_NAME = "UNIT_AOA_ANCESTOR_SPIRIT"
HERO_SUMMON = {"UNIT_DREAD_MARSHAL": RISEN, "UNIT_EMBER_PRELATE": ANCESTOR_NAME}
STAR_CHILD = "UNIT_AOA_STAR_CHILD"
ANCESTOR = "UNIT_AOA_ANCESTOR_SPIRIT"
SPIRIT_SHIFT = "PROMOTION_SPIRIT_SHIFT"
GHOST_STEP = "PROMOTION_GHOST_STEP"
INSIGHT = "BUILDING_AOA_INSIGHT"
INSIGHT_TURNS = 10                # 12.0: was 5
MEDITATE = "BUILDING_AOA_MONK_STUDY"     # 11.17: Sianyun Monk's Meditate, +10% research
MEDITATE_COST = 25
ANCESTOR_TURNS = 5
ANCESTOR_BASE = 10
ANCESTOR_MAX = 30
SCROLL_GIFT = 2            # Harmonious Scroll Cleric given away: that civ's attitude toward the giver
SCROLL_GIFT_MAX = 4
SCROLL_KILL_CROWNS = 5     # Harmonious Scroll Paladin: crowns for each enemy unit it kills
MSG_CAST = 7701            # mod net message: cast (player, unit, button, plot index)
SELL_BTN = 7768           # 10.21: the Trade Cart's Sell Goods button
TRADE_CART = "UNIT_TRADE_CART"
TC_TAG = "AoaTC:"         # a Trade Cart's script data: the tile of the city that built it
SELL_BASE = 50            # crowns for selling the goods, plus SELL_STEP per tile from the city that built it
SELL_STEP = 2
BEAST_BASE = 7760         # 10.0: Beastmaster buttons 7760 + beast (wolf, lion, panther, bear, eagle, turtle)

# ---------------------------------------------------------------- unit data (kept in the unit's own script data)
UPREFIX = "AoA1:"

def udata(pUnit):
	try:
		s = pUnit.getScriptData()
		if s and s[:len(UPREFIX)] == UPREFIX:
			return pickle.loads(s[len(UPREFIX):])
	except:
		pass
	return {}

def uput(pUnit, d):
	pUnit.setScriptData(UPREFIX + pickle.dumps(d))

def hasData(pUnit):
	try:
		s = pUnit.getScriptData()
		return s and s[:len(UPREFIX)] == UPREFIX
	except:
		return False

# ---------------------------------------------------------------- small helpers
def typeName(pUnit):
	try:
		return gc.getUnitInfo(pUnit.getUnitType()).getType()
	except:
		return ""

def faithOf(name):
	"'DAWN' for UNIT_AOA_CLERIC_DAWN / UNIT_AOA_PALADIN_DAWN, else None."
	for pre in ("UNIT_AOA_CLERIC_", "UNIT_AOA_PALADIN_"):
		if name[:len(pre)] == pre:
			return name[len(pre):]
	return None

def isCleric(name):
	return name[:16] == "UNIT_AOA_CLERIC_"

def isPaladin(name):
	return name[:17] == "UNIT_AOA_PALADIN_"

def mana(iPlayer):
	if not F().hasArcane(iPlayer):
		return 0          # 12.7: no mana can be held or spent before Arcane Lore
	st = F().peekState()
	if st is None:
		return 0
	return st['mana'].get(iPlayer, 0)

def atWar(iPlayer, iOther):
	if iOther < 0 or iOther == iPlayer:
		return False
	try:
		return gc.getTeam(gc.getPlayer(iPlayer).getTeam()).isAtWar(gc.getPlayer(iOther).getTeam())
	except:
		return False

def adjacent(pPlot):
	out = []
	pMap = CyMap()
	x = pPlot.getX()
	y = pPlot.getY()
	for dx in (-1, 0, 1):
		for dy in (-1, 0, 1):
			if dx == 0 and dy == 0:
				continue
			p = pMap.plot(x + dx, y + dy)
			if p is not None and not p.isNone():
				out.append(p)
	return out

def plotUnits(p):
	out = []
	for i in range(p.getNumUnits()):
		out.append(p.getUnit(i))
	return out

def ownUnits(p, iPlayer):
	out = []
	for u in plotUnits(p):
		if u.getOwner() == iPlayer:
			out.append(u)
	return out

def enemyUnits(p, iPlayer):
	"Units on the tile this player is at war with and can see."
	out = []
	iTeam = gc.getPlayer(iPlayer).getTeam()
	for u in plotUnits(p):
		if atWar(iPlayer, u.getOwner()) and not u.isInvisible(iTeam, False):
			out.append(u)
	return out

def unitStrength(u):
	try:
		return u.baseCombatStr() * (100 - u.getDamage()) / 100.0
	except:
		return 0.0

def isHero(u):
	n = typeName(u)
	return n in ("UNIT_EMBER_PRELATE", "UNIT_DREAD_MARSHAL")

def enemyCities(pPlot, iPlayer):
	out = []
	for p in adjacent(pPlot):
		if p.isCity():
			c = p.getPlotCity()
			if atWar(iPlayer, c.getOwner()):
				out.append(c)
	return out

def note(iPlayer, text, x=-1, y=-1):
	try:
		if gc.getPlayer(iPlayer).isHuman():
			F().fadeMessage(iPlayer, text, x, y)
	except:
		pass

# ---------------------------------------------------------------- what a unit may cast
STORM_PROMOS = ("PROMOTION_STORMCALLER", "PROMOTION_STORMCALLER_AEGIS")
STORM_PCT = 30
STORM_RANGE = 2
MAGE_TYPES = ("UNIT_AOA_APPRENTICE", "UNIT_AOA_ADEPT", "UNIT_AOA_ARCHMAGE", "UNIT_AOA_NECROMANCER", "UNIT_AOA_LICH",
              "UNIT_AOA_ORC_SHAMAN", "UNIT_AOA_CHIEF_SHAMAN", "UNIT_AOA_GRAND_SHAMAN", "UNIT_AOA_MASTER_WIZARD")
MAGE_TOP = ("UNIT_AOA_ARCHMAGE", "UNIT_AOA_LICH", "UNIT_AOA_GRAND_SHAMAN", "UNIT_AOA_MASTER_WIZARD")
# 12.4: the four new civs
MASTER_WIZARD = "UNIT_AOA_MASTER_WIZARD"
ASCEND_COST = 100          # Archmage -> Master Wizard (Isallen Wizards)
ASCEND_CIV = "CIVILIZATION_PERSIA"
ASCEND_BTN = 7746
# 12.6 Heralds of the End
CONSOLER = "UNIT_AOA_CONSOLER"
CONSOLE_COST = 80          # an Eternal Wheel Cleric of the Heralds becomes a Consoler of Sorrows
CONSOLE_CIV = "CIVILIZATION_ETHIOPIA"
CONSOLE_BTN = 7747
PEACEFUL_REST = "PROMOTION_AOA_PEACEFUL_REST"
ARGONAUT = "UNIT_AOA_ARGONAUT"
WAYFARER = "UNIT_EXPLORER"
WAYFARER_COST = 80
WAYFARER_BTN = 7745
PLANT_BTN = 7748           # 12.8: the Seedbearer's Plant Seed
TC_SOLD = "AoaTCS:"        # an Argonaut that has made its one sale
SELLERS = ("UNIT_TRADE_CART", "UNIT_AOA_ARGONAUT")
VENTURERS = "BUILDING_AOA_HOUSE_VENTURERS"
ARCANE_COLLEGE = "BUILDING_AOA_ARCANE_COLLEGE"
LIFE_CRADLE = "BUILDING_MAYA_BALL_COURT"
UB_XP = 4
CREATIONS = ("UNIT_TAMED_WOLF", "UNIT_TAMED_LION", "UNIT_TAMED_PANTHER", "UNIT_TAMED_BEAR", "UNIT_TAMED_EAGLE",
             "UNIT_AOA_STAR_CHILD", "UNIT_AOA_ANCESTOR_SPIRIT", "UNIT_AOA_ZOMBIE", "UNIT_AOA_GREATER_ZOMBIE", "UNIT_SWORDSMAN")
BLISS_TURNS = 10
LIFE_LORD = "UNIT_AOA_LIFE_LORD"
LIFE_LORD_BASE = 5         # its starting strength
DEVOUR_COST = 50           # +10 per strength gained
DEVOUR_STEP = 10
DEVOUR_ARM = 2
VILLA = "BUILDING_AOA_VILLA"
_dbl = [False]             # the Master Wizard's cast in progress: its spell goes off twice / doubled
_freeGate = [False]     # tier 3: the Star Wand never burns out
SHAMANS = ("UNIT_AOA_ORC_SHAMAN", "UNIT_AOA_CHIEF_SHAMAN", "UNIT_AOA_GRAND_SHAMAN")
# 12.2: spells a mage of a civ's own line casts on top of its learned sources, with no source needed
MAGE_EXTRA = {"UNIT_AOA_NECROMANCER": ["raisedead", "dominate"], "UNIT_AOA_LICH": ["raisedead", "raisegreater", "dominate"]}
for _n in SHAMANS:
	MAGE_EXTRA[_n] = ["mending", "starchild", "mindshare", "shift", "earthshake"]
RAISE_COST = 25
ZOMBIE = "UNIT_AOA_ZOMBIE"
GREATER_ZOMBIE = "UNIT_AOA_GREATER_ZOMBIE"
TOTEM = "BUILDING_NATIVE_AMERICA_TOTEM"     # Totem of the Elements: shamans built there +2 experience
TOTEM_XP = 2

def hasStorm(pUnit):
	for n in STORM_PROMOS:
		e = iid(n)
		if e != -1 and pUnit.isHasPromotion(e):
			return True
	return False

def unitSpells(pUnit):
	"10.16: the unit's spells, plus Lightning Bolt for a Stormcaller."
	out = baseSpells(pUnit)
	if hasStorm(pUnit):
		out = out + [SPELL_INDEX["lightning"]]
	return out

def baseSpells(pUnit):
	"The spell numbers this unit can ever cast now (it has the source promotion). Cheap: only casters get past the first check."
	name = typeName(pUnit)
	rec = CASTERS.get(name)
	if rec is None:
		if isCleric(name) and hasData(pUnit) and udata(pUnit).get('devo'):
			return [SPELL_INDEX["devotion"]]      # 10.1: Cleric trained in the Gilded Pagoda's city
		return []
	out = []
	if rec[0] == 'list':
		for key in rec[1]:
			i = SPELL_INDEX[key]
			if SPELLS[i][2] < 0 or name in NO_SOURCE or pUnit.isHasPromotion(iid(SOURCE_PROMOS[SPELLS[i][2]])):
				out.append(i)
		if isCleric(name) and SPELL_INDEX["devotion"] not in out and hasData(pUnit) and udata(pUnit).get('devo'):
			out.append(SPELL_INDEX["devotion"])
		return out
	if rec[0] == 'mage':
		maxTier = rec[1]
		for i in range(len(SPELLS)):
			if SPELLS[i][2] >= 0 and SPELLS[i][3] <= maxTier and pUnit.isHasPromotion(iid(SOURCE_PROMOS[SPELLS[i][2]])):
				out.append(i)
		for key in MAGE_EXTRA.get(name, ()):
			i = SPELL_INDEX[key]
			if i not in out:
				out.append(i)
		return out
	src = rec[1]
	maxTier = rec[2]
	if not pUnit.isHasPromotion(iid(SOURCE_PROMOS[src])):
		return []
	for i in range(len(SPELLS)):
		if SPELLS[i][2] == src and SPELLS[i][3] <= maxTier:
			out.append(i)
	return out

def spellCost(pUnit, i, d=None):
	if d is None:
		d = udata(pUnit)
	base = TIER_COST[SPELLS[i][3]]
	if SPELLS[i][0] == "mendveil":
		return 0
	if SPELLS[i][0] == "gate" and d.get('gate2') == gc.getGame().getGameTurn():
		return 0       # 12.4: the Master Wizard's second jump
	if SPELLS[i][0] == "meditate":
		base = MEDITATE_COST
	if SPELLS[i][0] == "raisedead":
		base = RAISE_COST
	if SPELLS[i][0] == "spreadgarden":
		return SPREAD_COST + SPREAD_COST * d.get('n', {}).get("spreadgarden", 0)      # 12.8: 100, 200, 300...
	if SPELLS[i][0] == "devour":
		base = DEVOUR_COST + DEVOUR_STEP * max(0, pUnit.baseCombatStr() - LIFE_LORD_BASE)
	if SPELLS[i][0] == "lightning":
		base = 100
		if typeName(pUnit) in MAGE_TYPES:
			base = 50
	n = d.get('n', {}).get(SPELLS[i][0], 0)
	cost = base + base * COST_STEP * n / 100
	if SPELLS[i][2] >= 0 and F().favoriteSource(pUnit.getOwner()) == SPELLS[i][2]:
		cost = cost * (100 - FAVORITE_DISCOUNT) // 100     # 10.0: the civ's favorite source
	eFocus = iid("PROMOTION_ARCANE_FOCUS")
	if eFocus != -1 and pUnit.isHasPromotion(eFocus):
		cost = max(0, cost - FOCUS_CUT)                     # 10.16: Arcane Focus, a flat cut on every spell
	return cost

FOCUS_CUT = 25
SPREAD_COST = 100

FAVORITE_DISCOUNT = 25
CITADEL = "BUILDING_BYZANTINE_HIPPODROME"     # the Citadel of Truth (Galdanar)
CITADEL_XP = 4

def tcHome(pUnit):
	"The city tile a Trade Cart came from (its owner's capital if it was not built in a city)."
	sd = pUnit.getScriptData()
	if sd and sd[:len(TC_SOLD)] == TC_SOLD:
		sd = TC_TAG + sd[len(TC_SOLD):]
	if sd and sd[:len(TC_TAG)] == TC_TAG:
		try:
			(a, b) = sd[len(TC_TAG):].split(",")
			return (int(a), int(b))
		except:
			pass
	cap = gc.getPlayer(pUnit.getOwner()).getCapitalCity()
	if cap is not None and not cap.isNone():
		return (cap.getX(), cap.getY())
	return (pUnit.getX(), pUnit.getY())

def tcBuilt(pCity, pUnit):
	"Called when any unit is built: a Trade Cart remembers where it came from."
	if typeName(pUnit) in SELLERS:
		pUnit.setScriptData(TC_TAG + "%d,%d" % (pCity.getX(), pCity.getY()))

def tcSold(pUnit):
	"12.4: True once an Argonaut has made its one sale."
	sd = pUnit.getScriptData()
	return bool(sd) and sd[:len(TC_SOLD)] == TC_SOLD

def atHome(pUnit):
	"11.0: True if this Trade Cart stands in the city that built it (it can't sell or hurry there)."
	return tcHome(pUnit) == (pUnit.getX(), pUnit.getY())

def sellAmount(pUnit):
	(hx, hy) = tcHome(pUnit)
	return SELL_BASE + SELL_STEP * plotDistance(hx, hy, pUnit.getX(), pUnit.getY())

def sellBlock(pUnit):
	"Why this Trade Cart (or Argonaut) cannot sell its goods here ('' if it can)."
	if tcSold(pUnit):
		return "This Argonaut has already sold its goods."
	p = pUnit.plot()
	if not p.isCity():
		return "Must be in a city."
	c = p.getPlotCity()
	if gc.getPlayer(c.getOwner()).isBarbarian():
		return "Barbarians do not trade."
	if atHome(pUnit):
		return "Not in the city that built it."
	if not pUnit.canMove():
		return "No moves left this turn."
	return ""

def doSell(pUnit):
	why = sellBlock(pUnit)
	if why:
		return why
	n = sellAmount(pUnit)
	iPlayer = pUnit.getOwner()
	name = pUnit.plot().getPlotCity().getName()
	gc.getPlayer(iPlayer).changeGold(n)
	if typeName(pUnit) == ARGONAUT:
		(hx, hy) = tcHome(pUnit)
		pUnit.setScriptData(TC_SOLD + "%d,%d" % (hx, hy))      # 12.4: the Argonaut sails on
		note(iPlayer, "The Argonaut sells its goods in %s for %d crowns." % (name, n), pUnit.getX(), pUnit.getY())
		return ""
	note(iPlayer, "The Trade Cart sells its goods in %s for %d crowns." % (name, n), pUnit.getX(), pUnit.getY())
	pUnit.kill(False, -1)
	return ""

def wayfarerBlock(pUnit):
	"12.4: why this Argonaut cannot take on a Wayfarer here ('' if it can)."
	p = pUnit.plot()
	iPlayer = pUnit.getOwner()
	if not p.isWater() or p.isCity():
		return "Must be at sea."
	if p.getOwner() != -1 and p.getOwner() != iPlayer:
		return "Not inside another civ's borders."
	if pUnit.getCargo() >= pUnit.cargoSpace():
		return "No room aboard."
	if gc.getPlayer(iPlayer).getGold() < WAYFARER_COST:
		return "Not enough crowns (%d)." % WAYFARER_COST
	return ""

def doWayfarer(pUnit):
	why = wayfarerBlock(pUnit)
	if why:
		return why
	iPlayer = pUnit.getOwner()
	gc.getPlayer(iPlayer).changeGold(-WAYFARER_COST)
	u = newUnit(iPlayer, WAYFARER, pUnit.getX(), pUnit.getY())
	u.setTransportUnit(pUnit)
	note(iPlayer, "A Wayfarer signs on with the Argonaut (%d crowns)." % WAYFARER_COST, pUnit.getX(), pUnit.getY())
	return ""

def canAscend(pUnit):
	"12.4: an Isallen Archmage may become a Master Wizard."
	return typeName(pUnit) == "UNIT_AOA_ARCHMAGE" and gc.getPlayer(pUnit.getOwner()).getCivilizationType() == iid(ASCEND_CIV)

def ascendBlock(pUnit):
	if not canAscend(pUnit):
		return "Only an Archmage of the Isallen Wizards can ascend."
	if mana(pUnit.getOwner()) < ASCEND_COST:
		return "Not enough mana (%d)." % ASCEND_COST
	return ""

def doAscend(pUnit):
	why = ascendBlock(pUnit)
	if why:
		return why
	iPlayer = pUnit.getOwner()
	st = F().getState()
	st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) - ASCEND_COST
	F().putState(st)
	sd = pUnit.getScriptData()
	u = newUnit(iPlayer, MASTER_WIZARD, pUnit.getX(), pUnit.getY())
	u.setScriptData(sd)
	u.convert(pUnit)          # keeps its promotions (sources) and experience; the Archmage is gone
	u.setScriptData(sd)
	u.finishMoves()
	note(iPlayer, "The Archmage ascends: a Master Wizard stands in its place.", u.getX(), u.getY())
	return ""

def canConsole(pUnit):
	"12.6: an Eternal Wheel Cleric of the Heralds may become a Consoler of Sorrows."
	return typeName(pUnit) == "UNIT_AOA_CLERIC_WHEEL" and gc.getPlayer(pUnit.getOwner()).getCivilizationType() == iid(CONSOLE_CIV)

def consoleBlock(pUnit):
	if not canConsole(pUnit):
		return "Only an Eternal Wheel Cleric of the Heralds can become a Consoler."
	if gc.getPlayer(pUnit.getOwner()).getGold() < CONSOLE_COST:
		return "Not enough crowns (%d)." % CONSOLE_COST
	return ""

def doConsole(pUnit):
	why = consoleBlock(pUnit)
	if why:
		return why
	iPlayer = pUnit.getOwner()
	gc.getPlayer(iPlayer).changeGold(-CONSOLE_COST)
	sd = pUnit.getScriptData()
	u = newUnit(iPlayer, CONSOLER, pUnit.getX(), pUnit.getY())
	u.setScriptData(sd)
	u.convert(pUnit)          # keeps its promotions and experience; the Cleric is gone
	u.setScriptData(sd)
	u.finishMoves()
	note(iPlayer, "The Cleric takes up the path of the Consolers of Sorrows.", u.getX(), u.getY())
	return ""

def buttonName(iData1):
	try:
		if iData1 == SELL_BTN:
			return "Sell Goods"
		if iData1 == WAYFARER_BTN:
			return "Buy Wayfarer"
		if iData1 == PLANT_BTN:
			return "Plant Seed"
		if iData1 == ASCEND_BTN:
			return "Ascend"
		if iData1 == CONSOLE_BTN:
			return "Become a Consoler"
		if iData1 == WAND_BTN:
			return "Star Wand"
		if iData1 == LEAVE_BTN:
			return "Leave Shadow"
		if LEARN_BASE <= iData1 < LEARN_BASE + 5:
			return "Learn " + SOURCE_NAMES[iData1 - LEARN_BASE]
		if iData1 >= BEAST_BASE:
			return "tame " + F().TAME_ORDER[iData1 - BEAST_BASE][len("BUILD_TAME_"):].lower()
		if iData1 < BTN_BASE + 50:
			return SPELLS[iData1 - BTN_BASE][1]
		return ACT_NAMES[iData1 - BTN_BASE - 50]
	except:
		return str(iData1)

def castWhy(pUnit, i, target):
	"Why cast() refused (for the failure message)."
	try:
		if i not in unitSpells(pUnit):
			return "this unit cannot cast it."
		b = spellBlock(pUnit, i)
		if b:
			return b
		if SPELLS[i][0] in ("gate", "flameball", "dominate", "lightning"):
			return "that tile cannot be targeted."
		return "not enough mana."
	except:
		return "unknown reason."

def actedThisTurn(pUnit, d=None):
	if d is None:
		d = udata(pUnit)
	if d.get('t', -1) == gc.getGame().getGameTurn():
		return True
	try:
		if pUnit.isMadeAttack():
			return True
	except:
		pass
	return False

def unitAlive(iPlayer, uid, typeId):
	try:
		u = gc.getPlayer(iPlayer).getUnit(uid)
		if u is None or u.isNone() or u.getUnitType() != typeId:
			return None
		return u
	except:
		return None

def ancestorsAlive(pUnit, d):
	tId = iid(ANCESTOR)
	for uid in d.get('anc', []):
		if unitAlive(pUnit.getOwner(), uid, tId) is not None:
			return True
	return False

def dominatedAlive(pUnit, d):
	rec = d.get('dom')
	if rec is None:
		return False
	return unitAlive(pUnit.getOwner(), rec[0], rec[1]) is not None

def spellBlock(pUnit, i, d=None):
	"Why this unit cannot cast spell i right now ('' if it can)."
	if d is None:
		d = udata(pUnit)
	iPlayer = pUnit.getOwner()
	key = SPELLS[i][0]
	if actedThisTurn(pUnit, d):
		return "This unit has already cast a spell or attacked this turn."
	if not pUnit.canMove():
		return "This unit has no moves left."
	if mana(iPlayer) < spellCost(pUnit, i, d):
		return "Not enough mana."
	p = pUnit.plot()
	if key == "mending":
		for u in ownUnits(p, iPlayer):
			if u.getDamage() > 0:
				return ""
		return "No unit of yours on this tile is hurt."
	if key == "spreadgarden":
		return F().cycle().spreadBlock(pUnit)
	if key == "mendveil":
		if d.get('mended'):
			return "This Veil Keeper has already mended the Veil."
		return ""
	if key in ("harvest", "insight", "meditate"):
		if not p.isCity() or p.getPlotCity().getOwner() != iPlayer:
			return "Must stand in one of your cities."
		if key == "meditate":
			st = F().peekState()
			if st is not None and pUnit.getID() in st.get('meditate', {}).get((iPlayer, p.getPlotCity().getID()), []):
				return "This Monk is already meditating here."
		return ""
	if key in ("starchild", "ancestors"):
		if p.isWater():
			return "Must stand on land."
		if key == "ancestors" and ancestorsAlive(pUnit, d):
			return "This unit's Ancestor Spirits are still here."
		return ""
	if key == "starfall":
		if bestEnemyStack(p, iPlayer) is None:
			return "No enemy units next to this unit."
		return ""
	if key == "flameball":
		if bestEnemyStack(p, iPlayer) is None:
			return "No enemy units next to this unit."
		return ""
	if key == "lightning":
		if lightningTarget(pUnit) is None:
			return "No enemy units within 2 tiles."
		return ""
	if key == "dominate":
		if dominatedAlive(pUnit, d):
			return "This unit still holds the unit it dominated."
		if not dominateTargets(pUnit):
			return "No enemy unit next to this unit can be dominated."
		return ""
	if key == "devour":
		if devourTarget(pUnit) is None:
			return "No other unit of yours on this tile to devour."
		return ""
	if key in ("raisedead", "raisegreater"):
		if p.isWater():
			return "Must stand on land."
		if graveNear(pUnit) is None:
			return "No grave on or next to this unit's tile."
		return ""
	if key == "shift":
		return needsPromo(p, iPlayer, SPIRIT_SHIFT)
	if key == "ghost":
		return needsPromo(p, iPlayer, GHOST_STEP)
	if key == "devotion":
		return needsPromo(p, iPlayer, DEVOTED)
	if key == "shadow":
		return ""
	if key == "earthshake":
		for c in enemyCities(p, iPlayer):
			if c.getDefenseModifier(False) > 0:
				return ""
		return "No enemy city with defenses left next to this unit."
	if key == "worldbreaker":
		for q in adjacent(p):
			if enemyUnits(q, iPlayer):
				return ""
		if enemyCities(p, iPlayer):
			return ""
		return "No enemy units or cities next to this unit."
	return ""

def needsPromo(p, iPlayer, name):
	pro = iid(name)
	for u in ownUnits(p, iPlayer):
		if not u.isHasPromotion(pro):
			return ""
	return "Every unit of yours on this tile already has it."

def bestEnemyStack(pPlot, iPlayer):
	"The adjacent tile whose visible enemy units are strongest in all."
	best = None
	bestV = 0.0
	for q in adjacent(pPlot):
		v = 0.0
		for u in enemyUnits(q, iPlayer):
			v = v + max(1.0, unitStrength(u))
		if v > bestV:
			bestV = v
			best = q
	return best

def dominateTargets(pUnit):
	"Adjacent enemy units that can be dominated (12.0: heroes too, but not units with Unbroken Mind; must be able to fight and stand on the caster's tile)."
	out = []
	p = pUnit.plot()
	eUM = gc.getInfoTypeForString("PROMOTION_AOA_UNBROKEN_MIND")
	for q in adjacent(p):
		for u in enemyUnits(q, pUnit.getOwner()):
			if (eUM != -1 and u.isHasPromotion(eUM)) or u.baseCombatStr() <= 0:
				continue
			if (u.getDomainType() == DomainTypes.DOMAIN_SEA) != p.isWater():
				continue
			out.append(u)
	return out

# ---------------------------------------------------------------- faith actions (no mana)
def faithActions(pUnit):
	"Faith actions this unit could use now: list of (action number, can use?, reason)."
	name = typeName(pUnit)
	if name == CONSOLER:
		d = udata(pUnit)
		lim = actLimit(pUnit.getOwner(), pUnit)
		acted = actedThisTurn(pUnit, d) or not pUnit.canMove()
		out = []
		if d.get('rite5', 0) < lim:
			out.append((5, why(acted, riteBlock(pUnit, 5))))
		if d.get('rite6', 0) < lim:
			out.append((6, why(acted, riteBlock(pUnit, 6))))
		return out
	if name in HERO_SUMMON:
		d = udata(pUnit)
		if summonsUsed(pUnit) < actLimit(pUnit.getOwner(), pUnit):
			acted = actedThisTurn(pUnit, d) or not pUnit.canMove()
			return [(4, why(acted, ""))]
		return []
	f = faithOf(name)
	if f is None:
		return []
	d = udata(pUnit)
	out = []
	pal = isPaladin(name)
	p = pUnit.plot()
	iPlayer = pUnit.getOwner()
	acted = actedThisTurn(pUnit, d) or not pUnit.canMove()
	lim = actLimit(iPlayer, pUnit)     # 10.1 Thousand Spires +1, 10.16 Second Calling +1
	if f == 'DAWN' and (pal or d.get('ash', 0) < lim):
		out.append((0, why(acted, ashClearBlock(p, iPlayer))))
	if f == 'HOLLOW' and (pal or d.get('ash', 0) < lim):
		out.append((1, why(acted, ashSpreadBlock(p))))
	if pal and d.get('temple', 0) < lim:
		out.append((2, why(acted, templeBlock(p, iPlayer, f, True))))
	if f == 'FLAME' and d.get('mon', 0) < lim:
		out.append((3, why(acted, monasteryBlock(p, iPlayer, f, pal))))
	return out

WHEEL_UNITS = ("UNIT_AOA_CLERIC_WHEEL", "UNIT_AOA_PALADIN_WHEEL", CONSOLER)

def riteCan(u, a, eRest):
	"Can this unit take the rite? Eternal Wheel units can hold both; any other unit only one of the two."
	hasEmb = F().embraceHas(u)
	hasRest = eRest != -1 and u.isHasPromotion(eRest)
	if a == 5:
		if hasEmb:
			return False
		return (not hasRest) or typeName(u) in WHEEL_UNITS
	if eRest == -1 or hasRest:
		return False
	return (not hasEmb) or typeName(u) in WHEEL_UNITS

def riteBlock(pUnit, a):
	"Embrace the End / Peaceful Rest: refused when no unit of yours on the tile can take it."
	eRest = iid(PEACEFUL_REST)
	for u in ownUnits(pUnit.plot(), pUnit.getOwner()):
		if riteCan(u, a, eRest):
			return ""
	return "No unit here can take it."

def riteUse(pUnit, a):
	"The Consoler blesses every unit of yours on its tile. Uses its turn."
	iPlayer = pUnit.getOwner()
	d = udata(pUnit)
	band = F().embraceBand(F().armNow())
	eRest = iid(PEACEFUL_REST)
	n = 0
	for u in ownUnits(pUnit.plot(), iPlayer):
		if not riteCan(u, a, eRest):
			continue
		if a == 5:
			F().embraceSet(u, band)
		else:
			u.setHasPromotion(eRest, True)
		n = n + 1
	k = 'rite%d' % a
	d[k] = d.get(k, 0) + 1
	d['t'] = gc.getGame().getGameTurn()
	uput(pUnit, d)
	pUnit.finishMoves()
	if a == 5:
		text = "The Consoler speaks of the End, and %d units embrace it without fear." % n
	else:
		text = "The Consoler grants %d units the peace of the Wheel." % n
	note(iPlayer, text, pUnit.getX(), pUnit.getY())

def why(acted, block):
	if acted:
		return "This unit has already acted this turn."
	return block

def ashClearBlock(p, iPlayer):
	iFall = F().fallout()
	if iFall == -1 or p.getFeatureType() != iFall:
		return "No Ashfall on this tile."
	o = p.getOwner()
	if o != -1 and gc.getPlayer(o).getTeam() != gc.getPlayer(iPlayer).getTeam():
		return "Not in another realm's lands."
	return ""

def ashSpreadBlock(p):
	iFall = F().fallout()
	if iFall == -1:
		return "Ashfall is not available."
	if p.getFeatureType() == iFall:
		return "This tile already has Ashfall."
	if p.isWater() or p.isCity() or p.isPeak():
		return "Not on water, peaks or cities."
	return ""

def cityHere(p, iPlayer):
	if not p.isCity():
		return None
	c = p.getPlotCity()
	if c.getOwner() != iPlayer:
		return None
	return c

def templeBlock(p, iPlayer, f, pal):
	c = cityHere(p, iPlayer)
	if c is None:
		return "Must stand in one of your cities."
	b = iid("BUILDING_%s_TEMPLE" % FAITHS[f][0])
	if b == -1 or c.getNumRealBuilding(b) > 0:
		return "This city already has that temple."
	return ""

def monasteryBlock(p, iPlayer, f, pal):
	c = cityHere(p, iPlayer)
	if c is None:
		return "Must stand in one of your cities."
	b = iid("BUILDING_%s_MONASTERY" % FAITHS[f][0])
	if b == -1 or c.getNumRealBuilding(b) > 0:
		return "This city already has that monastery."
	if not pal and not c.isHasReligion(iid(FAITHS[f][1])):
		return "The city must already follow the Flamebound Covenant."
	return ""

# ---------------------------------------------------------------- the bottom bar (called by CvMainInterface)
# ---------------------------------------------------------------- 10.11: learning a source with a button
# Sources are no longer picked from the game's own promotion list (the engine kept refusing them). When a caster has a
# level-up waiting, a Learn button for each source it may take appears beside its spells; learning uses that level-up.
def learnSources(pUnit):
	"The sources this unit may ever learn and does not have yet (a Mage any of the five; an attuned unit only its own)."
	rec = CASTERS.get(typeName(pUnit))
	if rec is None:
		return []
	out = []
	for k in range(5):
		e = iid(SOURCE_PROMOS[k])
		if e == -1 or pUnit.isHasPromotion(e):
			continue
		if rec[0] == 'mage':
			out.append(k)
		else:
			a = iid(ATTUNE_PROMOS[k])
			if a != -1 and pUnit.isHasPromotion(a):
				out.append(k)
	return out

def levelReady(pUnit):
	"True if the unit has a level-up waiting."
	try:
		return pUnit.isPromotionReady()
	except:
		pass
	try:
		return pUnit.getExperience() >= pUnit.experienceNeeded()
	except:
		return False

def learnBlock(pUnit, k, links=None):
	"Why this unit cannot learn source k right now, or '' if it can."
	if k not in learnSources(pUnit):
		return "This unit cannot learn that source."
	if not levelReady(pUnit):
		return "Needs a level-up waiting (more experience) first."
	if links is None:
		links = linkNow(pUnit.getOwner())
	if not links[k]:
		return "Needs a Ley Well on a %s joined to your capital (by road, river or coast). The Mana Advisor shows what is missing." % F().SOURCE_TYPES[k][0]
	return ""

def learnSource(pUnit, k):
	"Give the source and use up the level-up, as picking a promotion would. Returns True if it was learned."
	if learnBlock(pUnit, k):
		return False
	pUnit.setHasPromotion(iid(SOURCE_PROMOS[k]), True)
	pUnit.setLevel(pUnit.getLevel() + 1)
	try:
		pUnit.setDamage(pUnit.getDamage() // 2, -1)    # a level-up heals half the damage, as the game's own does
	except:
		pass
	try:
		pUnit.setExperience(pUnit.getExperience(), -1)   # lets the game look again for the next level-up
	except:
		pass
	return True

def learnHelp(pUnit, k):
	names = []
	rec = CASTERS.get(typeName(pUnit))
	top = 3
	if rec is not None and rec[0] == 'mage':
		top = rec[1]
	elif rec is not None and rec[0] == 'aegis':
		top = rec[2]
	for i in range(len(SPELLS)):
		if SPELLS[i][2] == k and SPELLS[i][3] <= top:
			names.append(SPELLS[i][1])
	return u"<color=255,215,120>Learn %s</color>\nThis unit learns the %s source and can then cast: %s. Uses its waiting level-up." % (SOURCE_NAMES[k], SOURCE_NAMES[k], ", ".join(names))

def aiLearn(iPlayer, links):
	"Computer players: casters with a level-up waiting learn a joined source (their favorite first)."
	if not (links[0] or links[1] or links[2] or links[3] or links[4]):
		return
	fav = F().favoriteSource(iPlayer)
	pPlayer = gc.getPlayer(iPlayer)
	(u, it) = pPlayer.firstUnit(False)
	while u:
		if CASTERS.get(typeName(u)) is not None and levelReady(u):
			opts = [k for k in learnSources(u) if links[k]]
			if opts:
				k = opts[0]
				if fav in opts:
					k = fav
				learnSource(u, k)
		(u, it) = pPlayer.nextUnit(it, False)

def addButtons(screen, pUnit, iCount):
	"Append this unit's spell and faith buttons to the bottom bar. Returns the new button count."
	try:
		if pUnit is None or pUnit.isNone():
			return iCount
		if typeName(pUnit) == ARGONAUT:
			if not tcSold(pUnit):
				btn = gc.getMissionInfo(gc.getInfoTypeForString("MISSION_TRADE")).getButton()
				screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, SELL_BTN, pUnit.getID(), False)
				screen.show("BottomButtonContainer")
				if sellBlock(pUnit):
					screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
				iCount = iCount + 1
			btn = gc.getUnitInfo(iid(WAYFARER)).getButton()
			screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, WAYFARER_BTN, pUnit.getID(), False)
			screen.show("BottomButtonContainer")
			if wayfarerBlock(pUnit):
				screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
			return iCount + 1
		if F().cycle().canPlant(pUnit):
			btn = "Art/Interface/Buttons/Spells/AoaPlantSeed_1.dds"
			screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, PLANT_BTN, pUnit.getID(), False)
			screen.show("BottomButtonContainer")
			if F().cycle().plantBlock(pUnit):
				screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
			iCount = iCount + 1
		if canAscend(pUnit):
			btn = gc.getUnitInfo(iid(MASTER_WIZARD)).getButton()
			screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, ASCEND_BTN, pUnit.getID(), False)
			screen.show("BottomButtonContainer")
			if ascendBlock(pUnit):
				screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
			iCount = iCount + 1
		if canConsole(pUnit):
			btn = gc.getUnitInfo(iid(CONSOLER)).getButton()
			screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, CONSOLE_BTN, pUnit.getID(), False)
			screen.show("BottomButtonContainer")
			if consoleBlock(pUnit):
				screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
			iCount = iCount + 1
		if typeName(pUnit) == TRADE_CART:
			# the game's own Trade Mission button (the Great Merchant's)
			btn = gc.getMissionInfo(gc.getInfoTypeForString("MISSION_TRADE")).getButton()
			screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, SELL_BTN, pUnit.getID(), False)
			screen.show("BottomButtonContainer")
			if sellBlock(pUnit):
				screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
			return iCount + 1
		if typeName(pUnit) == F().BEASTMASTER:
			for b in range(len(F().TAME_ORDER)):
				btn = gc.getBuildInfo(iid(F().TAME_ORDER[b])).getButton()
				screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, BEAST_BASE + b, pUnit.getID(), False)
				screen.show("BottomButtonContainer")
				if F().beastBlock(pUnit, b):
					screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
				iCount = iCount + 1
			return iCount
		if typeName(pUnit) == SHADOWED_UNIT:
			btn = spellButton(SPELL_INDEX["shadow"])
			screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, LEAVE_BTN, pUnit.getID(), False)
			screen.show("BottomButtonContainer")
			iCount = iCount + 1
		if pUnit.isHasPromotion(iid(STAR_WAND)):
			btn = "Art/Interface/Buttons/Promotions/AoaStarWand_1.dds"
			screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, WAND_BTN, pUnit.getID(), False)
			screen.show("BottomButtonContainer")
			if wandBlock(pUnit):
				screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
			iCount = iCount + 1
		if CASTERS.get(typeName(pUnit)) is not None and levelReady(pUnit):
			links = linkNow(pUnit.getOwner())
			for k in learnSources(pUnit):
				btn = "Art/Interface/Buttons/Promotions/AoaSource%s_1.dds" % SOURCE_NAMES[k]
				screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, LEARN_BASE + k, pUnit.getID(), False)
				screen.show("BottomButtonContainer")
				if learnBlock(pUnit, k, links):
					screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
				iCount = iCount + 1
		spells = unitSpells(pUnit)
		acts = faithActions(pUnit)
		if not spells and not acts:
			return iCount
		d = udata(pUnit)
		for i in spells:
			btn = spellButton(i)
			screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, BTN_BASE + i, pUnit.getID(), False)
			screen.show("BottomButtonContainer")
			if spellBlock(pUnit, i, d):
				screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
			iCount = iCount + 1
		for (a, block) in acts:
			btn = actionButton(a, pUnit)
			screen.appendMultiListButton("BottomButtonContainer", btn, 0, WidgetTypes.WIDGET_PYTHON, BTN_BASE + 50 + a, pUnit.getID(), False)
			screen.show("BottomButtonContainer")
			if block:
				screen.disableMultiListButton("BottomButtonContainer", 0, iCount, btn)
			iCount = iCount + 1
	except:
		logError("spell buttons")
	return iCount

def spellButton(i):
	if SPELLS[i][2] < 0:
		if SPELLS[i][0] == "shadow":
			return "Art/Interface/Buttons/Spells/AoaSpellShadow_2.dds"    # 10.2: redrawn icon
		return "Art/Interface/Buttons/Spells/AoaSpell%s_1.dds" % SPELLS[i][1].replace(" ", "")
	return "Art/Interface/Buttons/Spells/AoaSpell%s%d_1.dds" % (SOURCE_NAMES[SPELLS[i][2]], SPELLS[i][3])

def sourceLabel(i):
	if SPELLS[i][2] < 0:
		return "no source needed"
	return "%s %s" % (SOURCE_NAMES[SPELLS[i][2]], "I" * SPELLS[i][3])

def actionButton(a, pUnit):
	try:
		if a == 0:
			return gc.getBuildInfo(iid("BUILD_SCRUB_ASHFALL")).getButton()
		if a == 1:
			return gc.getBuildInfo(iid("BUILD_SPREAD_ASHFALL")).getButton()
		if a == 4:
			return gc.getUnitInfo(iid(HERO_SUMMON[typeName(pUnit)])).getButton()
		if a == 5:
			return "Art/Interface/Buttons/Promotions/AoaEmbraceEnd_1.dds"
		if a == 6:
			return "Art/Interface/Buttons/Promotions/AoaPeacefulRest_1.dds"
		f = faithOf(typeName(pUnit))
		kind = "TEMPLE"
		if a == 3:
			kind = "MONASTERY"
		return gc.getBuildingInfo(iid("BUILDING_%s_%s" % (FAITHS[f][0], kind))).getButton()
	except:
		return "Art/Interface/Buttons/Promotions/AoaArcane_1.dds"

def widgetHelp(iData1, iData2):
	"Hover text for a spell or faith button (CvGameUtils.getWidgetHelp)."
	try:
		if iData1 < BTN_BASE or iData1 >= BTN_BASE + 70:
			return u""
		iPlayer = gc.getGame().getActivePlayer()
		if iData1 == BALLISTA_BTN:
			pCity = gc.getPlayer(iPlayer).getCity(iData2)
			if pCity is None or pCity.isNone():
				return u""
			return ballistaHelp(pCity)
		pUnit = gc.getPlayer(iPlayer).getUnit(iData2)
		if pUnit is None or pUnit.isNone():
			return u""
		if iData1 == PLANT_BTN:
			s = F().cycle().plantHelp(pUnit)
			b = F().cycle().plantBlock(pUnit)
			if b:
				s = s + u"\n<color=255,90,90>" + b + u"</color>"
			return s
		if iData1 == WAYFARER_BTN:
			s = u"<color=255,215,120>Buy Wayfarer</color>\nA Wayfarer joins the Argonaut's cargo for %d crowns. At sea, in your own or neutral waters." % WAYFARER_COST
			b = wayfarerBlock(pUnit)
			if b:
				s = s + u"\n<color=255,90,90>" + b + u"</color>"
			return s
		if iData1 == CONSOLE_BTN:
			s = u"<color=255,215,120>Become a Consoler</color>\nThis Cleric becomes a Consoler of Sorrows for %d crowns, keeping its experience and promotions." % CONSOLE_COST
			b = consoleBlock(pUnit)
			if b:
				s = s + u"\n<color=255,90,90>" + b + u"</color>"
			return s
		if iData1 == ASCEND_BTN:
			s = u"<color=255,215,120>Ascend</color>\nThis Archmage becomes a Master Wizard for %d mana, keeping its sources and experience. A Master Wizard's spells go off twice or with double effect." % ASCEND_COST
			b = ascendBlock(pUnit)
			if b:
				s = s + u"\n<color=255,90,90>" + b + u"</color>"
			return s
		if iData1 == SELL_BTN:
			(hx, hy) = tcHome(pUnit)
			s = u"<color=255,215,120>Sell Goods</color>\nSell the cart's goods in this city, yours or another civ's: %d crowns (%d, plus %d for each of the %d tiles from the city that built it). The cart is used up." % (sellAmount(pUnit), SELL_BASE, SELL_STEP, plotDistance(hx, hy, pUnit.getX(), pUnit.getY()))
			if typeName(pUnit) == ARGONAUT:
				s = u"<color=255,215,120>Sell Goods</color>\nSell the Argonaut's goods in this city, yours or another civ's: %d crowns (%d, plus %d for each of the %d tiles from the city that built it). Once per Argonaut; the ship stays." % (sellAmount(pUnit), SELL_BASE, SELL_STEP, plotDistance(hx, hy, pUnit.getX(), pUnit.getY()))
			b = sellBlock(pUnit)
			if b:
				s = s + u"\n<color=255,90,90>" + b + u"</color>"
			return s
		if iData1 == WAND_BTN:
			s = u"<color=255,215,120>Star Wand</color>\nThe strongest enemy unit on an adjacent tile you choose loses %d%% of its health. Can kill. One use; counts as this unit's attack." % WAND_PCT
			b = wandBlock(pUnit)
			if b:
				s = s + u"\n<color=255,90,90>" + b + u"</color>"
			return s
		if iData1 == LEAVE_BTN:
			return u"<color=255,215,120>Leave Shadow</color>\nThe Shadow Rider becomes visible again and can attack and pillage. Free."
		if LEARN_BASE <= iData1 < LEARN_BASE + 5:
			s = learnHelp(pUnit, iData1 - LEARN_BASE)
			b = learnBlock(pUnit, iData1 - LEARN_BASE)
			if b:
				s = s + u"\n<color=255,90,90>" + b + u"</color>"
			return s
		if iData1 >= BEAST_BASE:
			return F().beastHelp(pUnit, iData1 - BEAST_BASE)
		if iData1 < BTN_BASE + 50:
			i = iData1 - BTN_BASE
			d = udata(pUnit)
			s = u"<color=255,215,120>%s</color> (%s)\n%s\nCost: %d mana (you have %d)" % (
				SPELLS[i][1], sourceLabel(i), SPELL_HELP[SPELLS[i][0]], spellCost(pUnit, i, d), mana(iPlayer))
			b = spellBlock(pUnit, i, d)
			if b:
				s = s + u"\n<color=255,90,90>" + b + u"</color>"
			return s
		a = iData1 - BTN_BASE - 50
		s = u"<color=255,215,120>%s</color>\n%s" % (ACT_NAMES[a], actionHelp(a, pUnit))
		for (aa, block) in faithActions(pUnit):
			if aa == a and block:
				s = s + u"\n<color=255,90,90>" + block + u"</color>"
		return s
	except:
		logError("widgetHelp")
	return u""

def riteLeft(pUnit, a):
	n = actLimit(pUnit.getOwner(), pUnit) - udata(pUnit).get('rite%d' % a, 0)
	if n == 1:
		return "1 use left."
	return "%d uses left." % n

def actionHelp(a, pUnit):
	if a == 5:
		return "Every unit of yours on this tile gains Embrace the End for good: +5%% strength for every 50 on the Armageddon counter, up to +20%%. A unit with Peaceful Rest cannot take it, unless it is an Eternal Wheel unit. Free. Uses this unit's turn. %s" % riteLeft(pUnit, a)
	if a == 6:
		return "Every unit of yours on this tile gains Peaceful Rest for good: +100%% healing, so it heals fully on a turn it rests. A unit with Embrace the End cannot take it, unless it is an Eternal Wheel unit. Free. Uses this unit's turn. %s" % riteLeft(pUnit, a)
	if a == 4:
		if typeName(pUnit) == "UNIT_DREAD_MARSHAL":
			return "Summons a Risen Soldier on this tile (strength 7, -25% defense). Free. Uses this unit's turn. %s" % usesLeftText(pUnit)
		return "Summons an Ancestor Spirit on this tile (strength 10). It fades after %d turns. Free. Uses this unit's turn. %s" % (ANCESTOR_TURNS, usesLeftText(pUnit))
	pal = isPaladin(typeName(pUnit))
	if a == 0:
		if pal:
			return "Removes the Ashfall on this tile (not in another realm's lands). Uses this unit's turn."
		return "Removes the Ashfall on this tile (not in another realm's lands). Once per Cleric."
	if a == 1:
		if pal:
			return "Puts Ashfall on this tile. Uses this unit's turn."
		return "Puts Ashfall on this tile. Once per Cleric."
	if a == 2:
		return "Builds this faith's temple in the city it stands in, and brings the faith there if it is missing. Once per Paladin."
	if pal:
		return "Builds a Flamebound Monastery in the city it stands in, and brings the faith there if it is missing. Once per Paladin."
	return "Builds a Flamebound Monastery in the city it stands in (the city must already follow the faith). The Cleric is used up."

# ---------------------------------------------------------------- clicks and plot picking
_pick = {}
_lastClick = [None, 0.0]

def buttonClicked(iData1, iData2):
	"A spell or faith button was clicked (CvMainInterface.handleInput). Returns 1 if it was ours."
	if iData1 < BTN_BASE or iData1 >= BTN_BASE + 70:
		return 0
	# 10.4: one click can reach us as two events (list select and click); act on it once
	import time
	now = time.clock()
	if _lastClick[0] == (iData1, iData2) and now - _lastClick[1] < 0.5:
		return 1
	_lastClick[0] = (iData1, iData2)
	_lastClick[1] = now
	try:
		if iData1 == BALLISTA_BTN:
			return ballistaClicked(iData2)       # 11.7: iData2 is a city here, not a unit
		iPlayer = gc.getGame().getActivePlayer()
		pUnit = gc.getPlayer(iPlayer).getUnit(iData2)
		if pUnit is None or pUnit.isNone():
			return 1
		if iData1 == SELL_BTN or iData1 == WAYFARER_BTN or iData1 == ASCEND_BTN or iData1 == CONSOLE_BTN or iData1 == PLANT_BTN:
			if iData1 == PLANT_BTN:
				why = F().cycle().plantBlock(pUnit)
			elif iData1 == SELL_BTN:
				why = sellBlock(pUnit)
			elif iData1 == WAYFARER_BTN:
				why = wayfarerBlock(pUnit)
			elif iData1 == CONSOLE_BTN:
				why = consoleBlock(pUnit)
			else:
				why = ascendBlock(pUnit)
			if why:
				note(iPlayer, why)
				return 1
			CyMessageControl().sendModNetMessage(MSG_CAST, iPlayer, iData2, iData1, -1)
			return 1
		if iData1 == WAND_BTN:
			why = wandBlock(pUnit)
			if why:
				note(iPlayer, why)
				return 1
			_pick['unit'] = iData2
			_pick['button'] = iData1
			CyInterface().setInterfaceMode(InterfaceModeTypes.INTERFACEMODE_PYTHON_PICK_PLOT)
			return 1
		if iData1 == LEAVE_BTN:
			CyMessageControl().sendModNetMessage(MSG_CAST, iPlayer, iData2, iData1, -1)
			return 1
		if LEARN_BASE <= iData1 < LEARN_BASE + 5:
			why = learnBlock(pUnit, iData1 - LEARN_BASE)
			if why:
				note(iPlayer, why)
				return 1
			CyMessageControl().sendModNetMessage(MSG_CAST, iPlayer, iData2, iData1, -1)
			return 1
		if iData1 >= BEAST_BASE:
			why = F().beastBlock(pUnit, iData1 - BEAST_BASE)
			if why:
				note(iPlayer, why)
				return 1
			CyMessageControl().sendModNetMessage(MSG_CAST, iPlayer, iData2, iData1, -1)
			return 1
		if iData1 < BTN_BASE + 50:
			i = iData1 - BTN_BASE
			why = spellBlock(pUnit, i)
			if why:
				note(iPlayer, why)
				return 1
			key = SPELLS[i][0]
			if key in ("gate", "flameball", "dominate", "lightning"):
				_pick['unit'] = iData2
				_pick['button'] = iData1
				CyInterface().setInterfaceMode(InterfaceModeTypes.INTERFACEMODE_PYTHON_PICK_PLOT)
				return 1
		CyMessageControl().sendModNetMessage(MSG_CAST, iPlayer, iData2, iData1, -1)
	except:
		logError("buttonClicked")
	return 1

def canPickPlot(pPlot):
	"Highlight check while choosing a tile for Celestial Gate, Flameball or Dominate."
	try:
		if not _pick:
			return True
		iPlayer = gc.getGame().getActivePlayer()
		if _pick.get('button') == BALLISTA_BTN:
			pCity = gc.getPlayer(iPlayer).getCity(_pick['city'])
			return pCity is not None and not pCity.isNone() and ballistaOk(pCity, pPlot)
		pUnit = gc.getPlayer(iPlayer).getUnit(_pick['unit'])
		if pUnit is None or pUnit.isNone():
			return False
		if _pick['button'] == WAND_BTN:
			near = abs(pPlot.getX() - pUnit.getX()) <= 1 and abs(pPlot.getY() - pUnit.getY()) <= 1
			return near and wandTarget(pPlot, iPlayer) is not None
		return pickOk(pUnit, _pick['button'] - BTN_BASE, pPlot)
	except:
		return False

def pickOk(pUnit, i, pPlot):
	key = SPELLS[i][0]
	iPlayer = pUnit.getOwner()
	p = pUnit.plot()
	near = abs(pPlot.getX() - p.getX()) <= 1 and abs(pPlot.getY() - p.getY()) <= 1 and not (pPlot.getX() == p.getX() and pPlot.getY() == p.getY())
	if key == "flameball":
		return near and len(enemyUnits(pPlot, iPlayer)) > 0
	if key == "lightning":
		return lightningOk(pUnit, pPlot)
	if key == "dominate":
		if not near:
			return False
		for u in dominateTargets(pUnit):
			if u.getX() == pPlot.getX() and u.getY() == pPlot.getY():
				return True
		return False
	if key == "gate":
		return gateBlock(pUnit, pPlot) == ""
	return False

def gateBlock(pUnit, pPlot):
	iPlayer = pUnit.getOwner()
	pPlayer = gc.getPlayer(iPlayer)
	iTeam = pPlayer.getTeam()
	if not pPlot.isRevealed(iTeam, False):
		return "You have not explored that tile."
	if pPlot.isImpassable() or pPlot.isPeak():
		return "Nothing can stand there."
	if pPlot.getX() == pUnit.getX() and pPlot.getY() == pUnit.getY():
		return "Already here."
	o = pPlot.getOwner()
	if o != -1 and gc.getPlayer(o).getTeam() != iTeam:
		if atWar(iPlayer, o):
			return "Not into the lands of a civ you are at war with."
		if not gc.getTeam(iTeam).isOpenBorders(gc.getPlayer(o).getTeam()):
			return "Not into the lands of a civ you have no Open Borders with."
		if pPlot.isCity():
			return "Not into another civ's city."
	for u in plotUnits(pPlot):
		if u.getOwner() != iPlayer and gc.getPlayer(u.getOwner()).getTeam() != iTeam:
			if atWar(iPlayer, u.getOwner()) or not u.isInvisible(iTeam, False):
				return "Not onto other civs' units."
	if not gateMovers(pUnit, pPlot):
		return "None of your units here can go there."
	return ""

def gateMovers(pUnit, pPlot):
	out = []
	water = pPlot.isWater()
	for u in ownUnits(pUnit.plot(), pUnit.getOwner()):
		if u.isCargo():
			continue
		isSea = (u.getDomainType() == DomainTypes.DOMAIN_SEA)
		if isSea == water and u.getDomainType() != DomainTypes.DOMAIN_AIR:
			out.append(u)
	return out

def plotPicked(pPlot):
	"onPlotPicked: send the chosen tile with the cast."
	try:
		if not _pick:
			return
		if _pick.get('button') == BALLISTA_BTN:
			iCity = _pick['city']
			_pick.clear()
			iPlayer = gc.getGame().getActivePlayer()
			CyMessageControl().sendModNetMessage(MSG_CAST, iPlayer, iCity, BALLISTA_BTN, CyMap().plotNum(pPlot.getX(), pPlot.getY()))
			return
		iUnit = _pick['unit']
		iBtn = _pick['button']
		_pick.clear()
		iPlayer = gc.getGame().getActivePlayer()
		CyMessageControl().sendModNetMessage(MSG_CAST, iPlayer, iUnit, iBtn, CyMap().plotNum(pPlot.getX(), pPlot.getY()))
	except:
		logError("plotPicked")

def netMessage(iData1, iData2, iData3, iData4, iData5):
	"onModNetMessage: every computer in the game runs the cast the same way."
	if iData1 != MSG_CAST:
		return
	try:
		if iData4 == BALLISTA_BTN:
			ballistaNet(iData2, iData3, iData5)      # 11.7: iData3 is a city here
			return
		pUnit = gc.getPlayer(iData2).getUnit(iData3)
		if pUnit is None or pUnit.isNone():
			return
		target = None
		if iData5 >= 0:
			target = CyMap().plotByIndex(iData5)
		if iData4 == SELL_BTN:
			why = doSell(pUnit)
			if why:
				note(iData2, "The goods were not sold: " + why)
			refresh(iData2)
			return
		if iData4 == PLANT_BTN:
			why = F().cycle().plantSeed(pUnit)
			if why:
				note(iData2, "The Seed was not planted: " + why)
			refresh(iData2)
			return
		if iData4 == WAYFARER_BTN:
			why = doWayfarer(pUnit)
			if why:
				note(iData2, "No Wayfarer came aboard: " + why)
			refresh(iData2)
			return
		if iData4 == CONSOLE_BTN:
			why = doConsole(pUnit)
			if why:
				note(iData2, "The Cleric did not become a Consoler: " + why)
			refresh(iData2)
			return
		if iData4 == ASCEND_BTN:
			why = doAscend(pUnit)
			if why:
				note(iData2, "The Archmage did not ascend: " + why)
			refresh(iData2)
			return
		if iData4 == WAND_BTN:
			if target is None or not useWand(pUnit, target):
				note(iData2, "The Star Wand was not used: " + (wandBlock(pUnit) or "that tile cannot be targeted."))
		elif iData4 == LEAVE_BTN:
			leaveShadow(pUnit)
		elif LEARN_BASE <= iData4 < LEARN_BASE + 5:
			k = iData4 - LEARN_BASE
			if learnSource(pUnit, k):
				note(iData2, "%s has learned the %s source." % (gc.getUnitInfo(pUnit.getUnitType()).getDescription(), SOURCE_NAMES[k]), pUnit.getX(), pUnit.getY())
			else:
				note(iData2, "The %s source was not learned: %s" % (SOURCE_NAMES[k], learnBlock(pUnit, k)))
		elif iData4 >= BEAST_BASE:
			why = F().beastTame(pUnit, iData4 - BEAST_BASE)
			if why:
				note(iData2, "Taming failed: " + why)
		elif iData4 < BTN_BASE + 50:
			if not cast(pUnit, iData4 - BTN_BASE, target):
				note(iData2, "%s was not cast: %s" % (SPELLS[iData4 - BTN_BASE][1], castWhy(pUnit, iData4 - BTN_BASE, target)))
		else:
			faithAct(pUnit, iData4 - BTN_BASE - 50)
		refresh(iData2)
	except:
		logError("netMessage")

def refresh(iPlayer):
	try:
		if iPlayer == gc.getGame().getActivePlayer():
			F().updateHud()
			import CvMainInterface
			CvMainInterface.g_pSelectedUnit = 0
			CyInterface().setDirty(InterfaceDirtyBits.SelectionButtons_DIRTY_BIT, True)
			CyInterface().setDirty(InterfaceDirtyBits.InfoPane_DIRTY_BIT, True)
	except:
		pass

# ---------------------------------------------------------------- 10.1: Shadow Rider swap, Star Wand, Thousand Spires, Gilded Pagoda
def swapUnit(pUnit, newType, d):
	"Replace a unit with another type on the same tile, keeping promotions, experience, level, damage, moves, name and spell data."
	iPlayer = pUnit.getOwner()
	x = pUnit.getX()
	y = pUnit.getY()
	n = gc.getPlayer(iPlayer).initUnit(iid(newType), x, y, UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
	if n is None or n.isNone():
		return None
	for k in range(gc.getNumPromotionInfos()):
		if pUnit.isHasPromotion(k) != n.isHasPromotion(k):
			n.setHasPromotion(k, pUnit.isHasPromotion(k))
	n.setLevel(pUnit.getLevel())
	n.setExperience(pUnit.getExperience(), -1)
	n.setDamage(pUnit.getDamage(), -1)
	try:
		n.setMoves(pUnit.getMoves())
		if pUnit.isMadeAttack():
			n.setMadeAttack(True)
	except:
		pass
	try:
		if pUnit.getNameNoDesc():
			n.setName(pUnit.getNameNoDesc())
	except:
		pass
	uput(n, d)
	_swapping.append(pUnit.getID())
	try:
		pUnit.kill(False, -1)
	finally:
		_swapping.remove(pUnit.getID())
	try:
		if iPlayer == gc.getGame().getActivePlayer():
			CyInterface().selectUnit(n, True, False, False)
	except:
		pass
	return n

def isSwapping(pUnit):
	return pUnit.getID() in _swapping

def leaveShadow(pUnit):
	if typeName(pUnit) != SHADOWED_UNIT:
		return
	n = swapUnit(pUnit, SHADOW_UNIT, udata(pUnit))
	if n is not None:
		note(n.getOwner(), "The Shadow Rider steps out of the shadow.", n.getX(), n.getY())

def wandBlock(pUnit):
	if not pUnit.isHasPromotion(iid(STAR_WAND)):
		return "This unit has no Star Wand."
	if typeName(pUnit) == SHADOWED_UNIT:
		return "Leave Shadow first."
	if pUnit.isMadeAttack() or actedThisTurn(pUnit):
		return "This unit has already attacked or cast this turn."
	if not pUnit.canMove():
		return "This unit has no moves left."
	if bestEnemyStack(pUnit.plot(), pUnit.getOwner()) is None:
		return "No enemy units next to this unit."
	return ""

def wandTarget(pPlot, iPlayer):
	best = None
	for u in enemyUnits(pPlot, iPlayer):
		if best is None or unitStrength(u) > unitStrength(best):
			best = u
	return best

def useWand(pUnit, pPlot):
	"Star Wand: the strongest enemy unit on an adjacent tile loses 15% of its health (can kill). One use; counts as the attack."
	if wandBlock(pUnit):
		return False
	near = abs(pPlot.getX() - pUnit.getX()) <= 1 and abs(pPlot.getY() - pUnit.getY()) <= 1
	if not near:
		return False
	t = wandTarget(pPlot, pUnit.getOwner())
	if t is None:
		return False
	name = gc.getUnitInfo(t.getUnitType()).getDescription()
	hurt(t, WAND_PCT, pUnit.getOwner())
	if typeName(pUnit) not in MAGE_TOP:
		pUnit.setHasPromotion(iid(STAR_WAND), False)    # 10.6: an Archmage's wand never burns out
	try:
		pUnit.setMadeAttack(True)
	except:
		pass
	d = udata(pUnit)
	d['t'] = gc.getGame().getGameTurn()
	uput(pUnit, d)
	note(pUnit.getOwner(), "The Star Wand flares and strikes the enemy %s." % name, pPlot.getX(), pPlot.getY())
	return True

def actLimit(iPlayer, pUnit=None):
	"""How many times a religious unit may use each limited faith action: 1, +1 while its team owns The Thousand Spires,
	+1 if the unit has Second Calling (10.16), so up to 3."""
	n = 1
	try:
		c = iid(SPIRES)
		if c != -1 and gc.getTeam(gc.getPlayer(iPlayer).getTeam()).getBuildingClassCount(c) > 0:
			n = n + 1
	except:
		pass
	try:
		e = iid("PROMOTION_SECOND_CALLING")
		if pUnit is not None and e != -1 and pUnit.isHasPromotion(e):
			n = n + 1
	except:
		pass
	return n

def isMissionary(name):
	return name.endswith("_MISSIONARY")

PAGODA_KINDS = ("TEMPLE", "MONASTERY", "CATHEDRAL", "SHRINE")
PAGODA_TAG = "AoAP"

def pagodaSync(iPlayer):
	"Gilded Pagoda: +2 Legacy from every faith building in every city of the player who owns it (only on events)."
	try:
		if iPlayer < 0 or iPlayer == gc.getBARBARIAN_PLAYER():
			return
		pPlayer = gc.getPlayer(iPlayer)
		if not pPlayer.isAlive():
			return
		c = iid(PAGODA_CLASS)
		want = (c != -1 and pPlayer.getBuildingClassCount(c) > 0)
		classes = []
		for f in FAITHS.keys():
			for k in PAGODA_KINDS:
				e = iid("BUILDINGCLASS_%s_%s" % (FAITHS[f][0], k))
				if e != -1:
					classes.append(e)
		ec = CommerceTypes.COMMERCE_CULTURE
		(city, it) = pPlayer.firstCity(False)
		while city:
			has = (city.getScriptData() == PAGODA_TAG)
			if has != want:
				step = PAGODA_LEGACY
				if not want:
					step = -PAGODA_LEGACY
				for e in classes:
					city.setBuildingCommerceChange(e, ec, city.getBuildingCommerceChange(e, ec) + step)
				if want:
					city.setScriptData(PAGODA_TAG)
				else:
					city.setScriptData("")
			(city, it) = pPlayer.nextCity(it, False)
	except:
		logError("pagodaSync")

# ---------------------------------------------------------------- casting
def cast(pUnit, i, target=None):
	"Cast spell i. Checks everything again (the click may be old). Returns True if mana was spent."
	if i < 0 or i >= len(SPELLS) or i not in unitSpells(pUnit):
		return False
	d = udata(pUnit)
	if spellBlock(pUnit, i, d):
		return False
	key = SPELLS[i][0]
	if key in ("gate", "flameball", "dominate", "lightning"):
		if target is None or not pickOk(pUnit, i, target):
			return False
	iPlayer = pUnit.getOwner()
	cost = spellCost(pUnit, i, d)
	st = F().getState()
	if st['mana'].get(iPlayer, 0) < cost:
		return False
	st['mana'][iPlayer] = st['mana'].get(iPlayer, 0) - cost
	n = d.get('n', {})
	n[key] = n.get(key, 0) + 1
	d['n'] = n
	d['t'] = gc.getGame().getGameTurn()
	if key == "shadow":
		F().putState(st)
		n2 = swapUnit(pUnit, SHADOWED_UNIT, d)
		if n2 is not None:
			try:
				n2.setMadeAttack(True)
			except:
				pass
			note(iPlayer, "The Shadow Rider slips into shadow.", n2.getX(), n2.getY())
		return True
	text = ""
	_dbl[0] = (typeName(pUnit) == MASTER_WIZARD)
	_freeGate[0] = (key == "gate" and d.get('gate2') == gc.getGame().getGameTurn())
	if _freeGate[0]:
		del d['gate2']
	try:
		try:
			text = SPELL_DO[key](pUnit, d, st, target)
		except:
			logError("cast " + key)
	finally:
		_dbl[0] = False
		_freeGate[0] = False
	F().putState(st)
	uput(pUnit, d)
	try:
		pUnit.setMadeAttack(True)
	except:
		pass
	if text:
		note(iPlayer, text, pUnit.getX(), pUnit.getY())
	return True

def doMending(pUnit, d, st, target):
	n = 0
	hurtUs = [u for u in ownUnits(pUnit.plot(), pUnit.getOwner()) if u.getDamage() > 0]
	hurtUs.sort(lambda a, b: cmp(b.getDamage(), a.getDamage()))
	for u in hurtUs[:MENDING_MAX * dblN()]:      # 12.0: the 5 most damaged only
		u.setDamage(0, -1)
		n = n + 1
	return "Mending Light heals %d unit(s)." % n

def doHarvest(pUnit, d, st, target):
	c = pUnit.plot().getPlotCity()
	c.changePopulation(dblN())
	return "Bountiful Harvest: %s grows to %d." % (c.getName(), c.getPopulation())

def doSanctuary(pUnit, d, st, target):
	pPlayer = gc.getPlayer(pUnit.getOwner())
	n = 0
	(u, it) = pPlayer.firstUnit(False)
	while u:
		if u.getDamage() > 0:
			u.setDamage(0, -1)
			n = n + 1
		(u, it) = pPlayer.nextUnit(it, False)
	if _dbl[0]:
		st.setdefault('sanct2', {})[pUnit.getOwner()] = gc.getGame().getGameTurn() + 1     # 12.4: heals again next turn
		return "Sanctuary of Life heals %d unit(s), and will heal them again next turn." % n
	return "Sanctuary of Life heals %d unit(s)." % n

def newUnit(iPlayer, name, x, y):
	return gc.getPlayer(iPlayer).initUnit(iid(name), x, y, UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)

def doStarChild(pUnit, d, st, target):
	for j in range(dblN()):
		u = newUnit(pUnit.getOwner(), STAR_CHILD, pUnit.getX(), pUnit.getY())
		u.finishMoves()
	if _dbl[0]:
		return "Two Star Children answer the call."
	return "A Star Child answers the call."

def dblN():
	"12.4: 2 while a Master Wizard casts, else 1."
	if _dbl[0]:
		return 2
	return 1

def devourTarget(pUnit):
	"12.5: the weakest other unit of this Life-Lord's owner on its tile (least experience breaks ties)."
	best = None
	for u in ownUnits(pUnit.plot(), pUnit.getOwner()):
		if u.getID() == pUnit.getID():
			continue
		if best is None or (u.baseCombatStr(), u.getExperience()) < (best.baseCombatStr(), best.getExperience()):
			best = u
	return best

def doDevour(pUnit, d, st, target):
	"12.5: Devour Life (Life-Lord)."
	u = devourTarget(pUnit)
	if u is None:
		return ""
	name = gc.getUnitInfo(u.getUnitType()).getDescription()
	u.kill(False, -1)
	pUnit.setBaseCombatStr(pUnit.baseCombatStr() + 1)
	F().armRaise(st, pUnit.getOwner(), DEVOUR_ARM)
	return "The Life-Lord devours a %s and grows stronger (strength %d)." % (name, pUnit.baseCombatStr())

def doCreation(pUnit, d, st, target):
	"12.4: Glorious Creation (Flesh-Crafter): one random new life form on this tile."
	iPlayer = pUnit.getOwner()
	opts = [n for n in CREATIONS if iid(n) != -1]
	name = opts[gc.getGame().getSorenRandNum(len(opts), "AoA Creation")]
	u = newUnit(iPlayer, name, pUnit.getX(), pUnit.getY())
	u.finishMoves()
	text = "Glorious Creation: a %s is born." % gc.getUnitInfo(u.getUnitType()).getDescription()
	if name == "UNIT_SWORDSMAN":
		pPlayer = gc.getPlayer(iPlayer)
		(c, it) = pPlayer.firstCity(False)
		while c:
			F().addTimer(st, iPlayer, c.getID(), 1, BLISS_TURNS)
			(c, it) = pPlayer.nextCity(it, False)
		text = text + " Your cities rejoice: +1 happiness for %d turns." % BLISS_TURNS
	return text

def hurt(u, pct, iBy):
	"Take pct of a unit's full health; it dies at 0."
	u.changeDamage(pct * u.maxHitPoints() / 100, iBy)

def hurtMagic(u, pct, iBy):
	"A damage spell: Gunpowder units take GUN_MAGIC% more (20 -> 25, 25 -> 31, 30 -> 37)."
	try:
		if u.getUnitCombatType() == iid("UNITCOMBAT_GUN") or typeName(u) in HELL_GUNS:
			pct = pct * (100 + GUN_MAGIC) / 100
	except:
		pass
	try:
		eWard = iid("PROMOTION_WARD_LINE")       # 10.16: a Ward Line unit on the tile shields its side
		if eWard != -1:
			for v in plotUnits(u.plot()):
				if v.getOwner() == u.getOwner() and v.isHasPromotion(eWard):
					pct = pct * (100 - WARD_CUT) / 100
					break
	except:
		pass
	hurt(u, pct, iBy)

def doStarfall(pUnit, d, st, target):
	iPlayer = pUnit.getOwner()
	q = bestEnemyStack(pUnit.plot(), iPlayer)
	if q is None:
		return ""
	spellFx(q)
	if spellwarded(q, iPlayer, "Starfall"):
		return ""
	us = enemyUnits(q, iPlayer)
	us.sort(lambda a, b: cmp(unitStrength(b), unitStrength(a)))
	us = us[:STARFALL_MAX * dblN()]          # 12.0: strongest 3 only
	for u in us:
		hurtMagic(u, 20, iPlayer)
	return "Starfall strikes %d enemy unit(s)." % len(us)

def doGate(pUnit, d, st, target):
	movers = gateMovers(pUnit, target)
	for u in movers:
		u.setXY(target.getX(), target.getY(), False, True, True)
	for u in movers:
		try:
			u.finishMoves()
			u.setMadeAttack(True)
		except:
			pass
	if _dbl[0] and not _freeGate[0]:
		d['gate2'] = gc.getGame().getGameTurn() + 1      # 12.4: the Master Wizard may jump again next turn, free
	return "The Celestial Gate opens: %d unit(s) cross." % len(movers)

def doMindShare(pUnit, d, st, target):
	n = 0
	for u in ownUnits(pUnit.plot(), pUnit.getOwner()):
		u.changeExperience(2 * dblN(), -1, False, False, False)
		n = n + 1
	return "Mind Share: +%d experience for %d unit(s)." % (2 * dblN(), n)

def doInsight(pUnit, d, st, target):
	c = pUnit.plot().getPlotCity()
	b = iid(INSIGHT)
	if b != -1:
		c.setNumRealBuilding(b, dblN())      # 12.4: two copies (+50%) from a Master Wizard
	ins = st.setdefault('insight', {})
	ins[(c.getOwner(), c.getID())] = gc.getGame().getGameTurn() + INSIGHT_TURNS
	return "Insight: %s researches %d%% faster for %d turns." % (c.getName(), 25 * dblN(), INSIGHT_TURNS)

def doMeditate(pUnit, d, st, target):
	"11.17: the Sianyun Monk meditates in one of your cities."
	c = pUnit.plot().getPlotCity()
	b = iid(MEDITATE)
	if b != -1:
		c.setNumRealBuilding(b, 1)
	med = st.setdefault('meditate', {})
	ids = med.setdefault((c.getOwner(), c.getID()), [])
	if pUnit.getID() not in ids:
		ids.append(pUnit.getID())
	return "Meditate: %s researches 10%% faster while the Monk stays." % c.getName()

def monkLeft(pUnit):
	"11.17: a meditating Monk moved, died or was upgraded: its city keeps Meditation only while another meditating Monk is there."
	st = F().peekState()
	if st is None or not st.get('meditate'):
		return
	med = st['meditate']
	uid = pUnit.getID()
	iOwner = pUnit.getOwner()
	for key in list(med.keys()):
		if key[0] == iOwner and uid in med[key]:
			med[key].remove(uid)
			if not med[key]:
				del med[key]
				c = gc.getPlayer(iOwner).getCity(key[1])
				b = iid(MEDITATE)
				if c is not None and not c.isNone() and b != -1:
					c.setNumRealBuilding(b, 0)
			F().putState(st)
			return

def doMendVeil(pUnit, d, st, target):
	"11.17: the Veil Keeper's one-time Mend the Veil."
	st['arm'] = max(0, st['arm'] - 2)
	d['mended'] = 1
	return "Mend the Veil: the Armageddon counter falls by 2 (now %d)." % st['arm']

_stHint = [None]      # 12.2: the state aiCast is working with, so grave checks need not read it again

def graveNear(pUnit, st=None):
	"12.2: the nearest grave of this unit's owner on or next to its tile, as (x, y), or None."
	gs = st
	if gs is None:
		gs = _stHint[0]
	if gs is None:
		gs = F().peekState()
	if gs is None:
		return None
	g = gs.get('graves', {})
	if not g:
		return None
	iPlayer = pUnit.getOwner()
	x = pUnit.getX()
	y = pUnit.getY()
	if g.get((x, y)) == iPlayer:
		return (x, y)
	for q in adjacent(pUnit.plot()):
		k = (q.getX(), q.getY())
		if g.get(k) == iPlayer:
			return k
	return None

def doRaise(pUnit, d, st, target):
	"12.2: Raise Dead / Raise Greater Zombie: the grave is used up and the zombie rises on the caster's tile."
	k = graveNear(pUnit, st)
	if k is None:
		return ""
	F().graveRemove(st, k[0], k[1])
	name = ZOMBIE
	if d.get('_raise') == "raisegreater":
		name = GREATER_ZOMBIE
	u = newUnit(pUnit.getOwner(), name, pUnit.getX(), pUnit.getY())
	u.finishMoves()
	return "The dead rise: a %s answers the call." % gc.getUnitInfo(u.getUnitType()).getDescription()

def doRaiseDead(pUnit, d, st, target):
	d['_raise'] = "raisedead"
	r = doRaise(pUnit, d, st, target)
	del d['_raise']
	return r

def doRaiseGreater(pUnit, d, st, target):
	d['_raise'] = "raisegreater"
	r = doRaise(pUnit, d, st, target)
	del d['_raise']
	return r

def doDominate(pUnit, d, st, target):
	iPlayer = pUnit.getOwner()
	best = None
	for u in dominateTargets(pUnit):
		if u.getX() == target.getX() and u.getY() == target.getY():
			if best is None or unitStrength(u) > unitStrength(best):
				best = u
	if best is None:
		return ""
	if spellwarded(target, iPlayer, "Dominate"):
		return ""
	fail = 5 + best.baseCombatStr()
	if fail > 40:
		fail = 40
	if _dbl[0]:
		fail = fail // 2       # 12.4: Master Wizard
	if gc.getGame().getSorenRandNum(100, "AoA Dominate") < fail:
		return "Dominate fails: the %s resists." % gc.getUnitInfo(best.getUnitType()).getDescription()
	u = gc.getPlayer(iPlayer).initUnit(best.getUnitType(), pUnit.getX(), pUnit.getY(), UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
	for k in range(gc.getNumPromotionInfos()):
		if best.isHasPromotion(k) and not u.isHasPromotion(k):
			u.setHasPromotion(k, True)
	u.setLevel(best.getLevel())
	u.setExperience(best.getExperience(), -1)
	u.setDamage(best.getDamage(), -1)
	u.finishMoves()
	name = gc.getUnitInfo(best.getUnitType()).getDescription()
	best.kill(False, -1)
	d['dom'] = (u.getID(), u.getUnitType())
	return "Dominate: the %s now fights for you." % name

def doShift(pUnit, d, st, target):
	pro = iid(SPIRIT_SHIFT)
	if _dbl[0]:
		pro = iid(SPIRIT_SHIFT + "2")      # 12.4: +20%
	n = 0
	for u in ownUnits(pUnit.plot(), pUnit.getOwner()):
		if not u.isHasPromotion(pro):
			u.setHasPromotion(pro, True)
			n = n + 1
	return "Spirit Shift settles over %d unit(s)." % n

def doGhost(pUnit, d, st, target):
	pro = iid(GHOST_STEP)
	if _dbl[0]:
		pro = iid(GHOST_STEP + "2")        # 12.4: +2 moves
	n = 0
	for u in ownUnits(pUnit.plot(), pUnit.getOwner()):
		if not u.isHasPromotion(pro):
			u.setHasPromotion(pro, True)
			n = n + 1
	return "Ghost Step: %d unit(s) gain a move." % n

def doAncestors(pUnit, d, st, target):
	iPlayer = pUnit.getOwner()
	k = d.get('ancN', 0)
	stren = ANCESTOR_BASE + k
	if stren > ANCESTOR_MAX:
		stren = ANCESTOR_MAX
	ids = []
	anc = st.setdefault('anc', [])
	until = gc.getGame().getGameTurn() + ANCESTOR_TURNS
	for j in range(2 * dblN()):
		u = newUnit(iPlayer, ANCESTOR, pUnit.getX(), pUnit.getY())
		u.setBaseCombatStr(stren)
		u.finishMoves()
		ids.append(u.getID())
		anc.append((iPlayer, u.getID(), until))
	d['anc'] = ids
	d['ancN'] = k + 1
	return "%d Ancestor Spirits (strength %d) answer for %d turns." % (2 * dblN(), stren, ANCESTOR_TURNS)

def defensePoints(c, pct):
	"Defense damage that takes pct points off this city's defense, like a bombard."
	total = 0
	try:
		total = c.getTotalDefense(False)
	except:
		total = 0
	maxD = 100
	try:
		maxD = gc.getMAX_CITY_DEFENSE_DAMAGE()
	except:
		pass
	if total <= 0:
		return maxD
	return (pct * maxD + total - 1) / total

def doEarthShake(pUnit, d, st, target):
	best = None
	for c in enemyCities(pUnit.plot(), pUnit.getOwner()):
		if best is None or c.getDefenseModifier(False) > best.getDefenseModifier(False):
			best = c
	if best is None:
		return ""
	spellFx(best.plot())
	best.changeDefenseDamage(defensePoints(best, 12 * dblN()))
	return "Earth Shake: the walls of %s crack (defense %d%%)." % (best.getName(), best.getDefenseModifier(False))

def lightningOk(pUnit, pPlot):
	"A tile Lightning Bolt can hit: up to 2 away (not its own tile), seen by the caster's team, with enemy units."
	dx = abs(pPlot.getX() - pUnit.getX())
	dy = abs(pPlot.getY() - pUnit.getY())
	if dx > STORM_RANGE or dy > STORM_RANGE or (dx == 0 and dy == 0):
		return False
	if not pPlot.isVisible(gc.getPlayer(pUnit.getOwner()).getTeam(), False):
		return False
	return len(enemyUnits(pPlot, pUnit.getOwner())) > 0

def lightningTarget(pUnit):
	"The tile in range with the strongest enemy unit, or None."
	pMap = CyMap()
	best = None
	bestS = -1
	for dx in range(-STORM_RANGE, STORM_RANGE + 1):
		for dy in range(-STORM_RANGE, STORM_RANGE + 1):
			q = pMap.plot(pUnit.getX() + dx, pUnit.getY() + dy)
			if q.isNone() or not lightningOk(pUnit, q):
				continue
			t = wandTarget(q, pUnit.getOwner())
			if t is not None and unitStrength(t) > bestS:
				best = q
				bestS = unitStrength(t)
	return best

def doLightning(pUnit, d, st, target):
	t = wandTarget(target, pUnit.getOwner())
	if t is None:
		return ""
	name = gc.getUnitInfo(t.getUnitType()).getDescription()
	spellFx(target)
	if spellwarded(target, pUnit.getOwner(), "Lightning Bolt"):
		return ""
	hurtMagic(t, STORM_PCT, pUnit.getOwner())
	return "Lightning Bolt strikes the enemy %s." % name

def doFlameball(pUnit, d, st, target):
	iPlayer = pUnit.getOwner()
	spellFx(target)
	if spellwarded(target, iPlayer, "Flameball"):
		return ""
	us = enemyUnits(target, iPlayer)
	us.sort(lambda a, b: cmp(unitStrength(b), unitStrength(a)))
	us = us[:FLAMEBALL_MAX * dblN()]         # 12.0: strongest 2 only (was 8)
	for u in us:
		hurtMagic(u, 25, iPlayer)
	return "Flameball strikes %d enemy unit(s)." % len(us)

def doWorldbreaker(pUnit, d, st, target):
	iPlayer = pUnit.getOwner()
	n = 0
	hit = []                        # 12.0: the 8 strongest adjacent enemy units in all, not every one
	for q in adjacent(pUnit.plot()):
		us = enemyUnits(q, iPlayer)
		if not us and not (q.isCity() and atWar(iPlayer, q.getOwner())):
			continue
		spellFx(q)
		if us and spellwarded(q, iPlayer, "Worldbreaker"):
			continue
		hit.extend(us)
	hit.sort(lambda a, b: cmp(unitStrength(b), unitStrength(a)))
	for u in hit[:WORLDBREAKER_MAX]:
		hurtMagic(u, 30 * dblN(), iPlayer)
		n = n + 1
	maxD = 100
	try:
		maxD = gc.getMAX_CITY_DEFENSE_DAMAGE()
	except:
		pass
	cs = enemyCities(pUnit.plot(), iPlayer)
	for c in cs:
		c.changeDefenseDamage(maxD - c.getDefenseDamage())
	return "Worldbreaker: %d enemy unit(s) struck, %d city wall(s) broken." % (n, len(cs))

def doDevotion(pUnit, d, st, target):
	e = iid(DEVOTED)
	n = 0
	for u in ownUnits(pUnit.plot(), pUnit.getOwner()):
		if not u.isHasPromotion(e) and u.canFight():
			u.setHasPromotion(e, True)
			n = n + 1
	return "Devotion: %d unit(s) are now Devoted." % n

def doShadow(pUnit, d, st, target):
	return ""     # done in cast(): the unit is swapped for its shadowed twin

def doSpreadGarden(pUnit, d, st, target):
	return F().cycle().spreadGarden(pUnit)

SPELL_DO = {"spreadgarden": doSpreadGarden, "devotion": doDevotion, "shadow": doShadow, "mending": doMending, "harvest": doHarvest, "sanctuary": doSanctuary, "starchild": doStarChild, "starfall": doStarfall,
            "gate": doGate, "lightning": doLightning, "mindshare": doMindShare, "insight": doInsight, "meditate": doMeditate, "mendveil": doMendVeil, "dominate": doDominate, "shift": doShift, "ghost": doGhost,
            "ancestors": doAncestors, "earthshake": doEarthShake, "flameball": doFlameball, "worldbreaker": doWorldbreaker,
            "raisedead": doRaiseDead, "raisegreater": doRaiseGreater, "creation": doCreation, "devour": doDevour}

# ---------------------------------------------------------------- faith actions
def summonsUsed(pUnit):
	"Kept per player and hero in the saved state, so a hero brought back to life does not get his summons again."
	try:
		st = F().peekState()
		return st.get('herosum', {}).get("%d:%s" % (pUnit.getOwner(), typeName(pUnit)), 0)
	except:
		return 0

def usesLeftText(pUnit):
	n = actLimit(pUnit.getOwner(), pUnit) - summonsUsed(pUnit)
	if n == 1:
		return "1 use left."
	return "%d uses left." % n

def heroSummon(pUnit):
	"11.6: the Dread Marshal raises a Risen Soldier, the Ember Prelate calls one Ancestor Spirit (strength 10, 5 turns)."
	iPlayer = pUnit.getOwner()
	d = udata(pUnit)
	name = typeName(pUnit)
	u = newUnit(iPlayer, HERO_SUMMON[name], pUnit.getX(), pUnit.getY())
	if u is None or u.isNone():
		return
	u.finishMoves()
	st = F().getState()
	if name == "UNIT_EMBER_PRELATE":
		u.setBaseCombatStr(ANCESTOR_BASE)
		st.setdefault('anc', []).append((iPlayer, u.getID(), gc.getGame().getGameTurn() + ANCESTOR_TURNS))
		text = "The Ember Prelate calls, and an Ancestor Spirit answers for %d turns." % ANCESTOR_TURNS
	else:
		text = "The Dread Marshal speaks a word over the ground, and a Risen Soldier claws its way out."
	hs = st.setdefault('herosum', {})
	k = "%d:%s" % (iPlayer, name)
	hs[k] = hs.get(k, 0) + 1
	F().putState(st)
	d['t'] = gc.getGame().getGameTurn()
	uput(pUnit, d)
	pUnit.finishMoves()
	note(iPlayer, text, pUnit.getX(), pUnit.getY())

def faithAct(pUnit, a):
	ok = False
	for (aa, block) in faithActions(pUnit):
		if aa == a and not block:
			ok = True
	if not ok:
		return
	if a == 4:
		heroSummon(pUnit)
		return
	if a == 5 or a == 6:
		riteUse(pUnit, a)
		return
	name = typeName(pUnit)
	f = faithOf(name)
	pal = isPaladin(name)
	d = udata(pUnit)
	p = pUnit.plot()
	iPlayer = pUnit.getOwner()
	st = F().getState()
	if a == 0:
		F().setFeature(p, -1)
		F().restoreAfterAshfall(st, p)
		if not pal:
			d['ash'] = d.get('ash', 0) + 1
		text = "The Ashfall here is cleansed."
	elif a == 1:
		F().placeAshfall(st, p)
		if not pal:
			d['ash'] = d.get('ash', 0) + 1
		text = "Ashfall settles on the land."
	else:
		c = p.getPlotCity()
		rel = iid(FAITHS[f][1])
		if not c.isHasReligion(rel):
			c.setHasReligion(rel, True, True, False)
		kind = "TEMPLE"
		if a == 3:
			kind = "MONASTERY"
		c.setNumRealBuilding(iid("BUILDING_%s_%s" % (FAITHS[f][0], kind)), 1)
		if a == 2:
			d['temple'] = d.get('temple', 0) + 1
		else:
			d['mon'] = d.get('mon', 0) + 1
		text = "%s raises a %s in %s." % (gc.getUnitInfo(pUnit.getUnitType()).getDescription(), kind.lower(), c.getName())
	F().putState(st)
	d['t'] = gc.getGame().getGameTurn()
	if a == 3 and not pal and d.get('mon', 0) >= actLimit(iPlayer, pUnit):
		note(iPlayer, text, p.getX(), p.getY())
		pUnit.kill(False, -1)
		return
	uput(pUnit, d)
	pUnit.finishMoves()
	note(iPlayer, text, p.getX(), p.getY())

# ---------------------------------------------------------------- source promotions: the Ley Well check
def unitPromoted(pUnit, iPromotion):
	"A unit took a source promotion as a level-up: it needs a Ley Well of that source connected to its owner's capital."
	try:
		src = -1
		for k in range(5):
			if iPromotion == iid(SOURCE_PROMOS[k]):
				src = k
		if src < 0:
			return
		pPlayer = gc.getPlayer(pUnit.getOwner())
		if not pPlayer.isHuman():
			return    # the computer players are not checked (a refused pick could make them pick it again forever)
		cap = pPlayer.getCapitalCity()
		if cap is not None and not cap.isNone() and F().wellConnected(cap, src):
			return
		pUnit.setHasPromotion(iPromotion, False)
		pUnit.setLevel(pUnit.getLevel() - 1)
		note(pUnit.getOwner(), "The %s promotion needs a Ley Well on a %s connected to your capital. Pick another promotion, or connect a well first." % (SOURCE_NAMES[src], F().SOURCE_TYPES[src][0]))
	except:
		logError("unitPromoted")

# ---------------------------------------------------------------- Ley Link markers (10.0)
# A source promotion can only be picked while the unit has that source's Ley Link marker (XML PromotionPrereq). Casters carry the
# marker while their owner's capital is connected to a Ley Well of that source. Worked out at the start of each player's turn
# (5 connection checks); units are only touched when the set changed, plus each new caster when it is created.
LINK_PROMOS = ("PROMOTION_LEYLINK_CELESTIAL", "PROMOTION_LEYLINK_LIFE", "PROMOTION_LEYLINK_MIND", "PROMOTION_LEYLINK_SPIRIT", "PROMOTION_LEYLINK_PRIMAL")
_linkSet = {}       # player -> tuple of 5 flags (not saved: a loaded game works it out again on the first turn)

def linkNow(iPlayer):
	out = [0, 0, 0, 0, 0]
	try:
		cap = gc.getPlayer(iPlayer).getCapitalCity()
		if cap is not None and not cap.isNone():
			for k in range(5):
				if F().wellConnected(cap, k):
					out[k] = 1
	except:
		logError("linkNow")
	return tuple(out)

def isCaster(pUnit):
	"Units that can learn a source promotion (and so carry Ley Link markers)."
	rec = CASTERS.get(typeName(pUnit))
	if rec is None:
		return False
	if rec[0] != 'list':
		return True
	if typeName(pUnit) in NO_SOURCE:
		return False
	for key in rec[1]:
		if SPELLS[SPELL_INDEX[key]][2] >= 0:
			return True
	return False

ATTUNE_PROMOS = ("PROMOTION_ATTUNE_CELESTIAL", "PROMOTION_ATTUNE_LIFE", "PROMOTION_ATTUNE_MIND", "PROMOTION_ATTUNE_SPIRIT", "PROMOTION_ATTUNE_PRIMAL")
ALL_LINKS = (1, 1, 1, 1, 1)
NO_LINKS = (0, 0, 0, 0, 0)

def linkMask(pUnit):
	"""10.4: which Ley Link markers a unit may carry: a Mage (Arcane) all five; a unit attuned to one source
	(Aegis III to V, most Paladins) only that one; anything else none (e.g. the Wellspring Cleric, which starts with Mind)."""
	rec = CASTERS.get(typeName(pUnit))
	if rec is None:
		return NO_LINKS
	if rec[0] == 'mage':
		return ALL_LINKS
	out = [0, 0, 0, 0, 0]
	for k in range(5):
		e = iid(ATTUNE_PROMOS[k])
		if e != -1 and pUnit.isHasPromotion(e):
			out[k] = 1
	return tuple(out)

def maskLinks(links, mask):
	return (links[0] and mask[0], links[1] and mask[1], links[2] and mask[2], links[3] and mask[3], links[4] and mask[4])

def applyLinks(pUnit, links):
	for k in range(5):
		e = iid(LINK_PROMOS[k])
		if e == -1:
			continue
		want = (links[k] == 1)
		if pUnit.isHasPromotion(e) != want:
			pUnit.setHasPromotion(e, want)

def leyLinkTurn(iPlayer):
	"Start of a player's turn: refresh the markers on that player's casters when the connected sources changed."
	links = linkNow(iPlayer)
	try:
		if not gc.getPlayer(iPlayer).isHuman():
			aiLearn(iPlayer, links)
	except:
		logError("aiLearn")
	if _linkSet.get(iPlayer) == links:
		return
	_linkSet[iPlayer] = links
	pPlayer = gc.getPlayer(iPlayer)
	(u, it) = pPlayer.firstUnit(False)
	while u:
		if isCaster(u):
			applyLinks(u, maskLinks(links, linkMask(u)))    # 10.4: also clears markers older versions gave that the unit can't use
		(u, it) = pPlayer.nextUnit(it, False)

def leyLinkUnit(pUnit):
	"A unit was created: it gets the markers its owner holds now that it can use (10.4)."
	if not isCaster(pUnit):
		return
	iPlayer = pUnit.getOwner()
	links = _linkSet.get(iPlayer)
	if links is None:
		links = linkNow(iPlayer)
		_linkSet[iPlayer] = links
	applyLinks(pUnit, maskLinks(links, linkMask(pUnit)))

# ---------------------------------------------------------------- built, lost, killed, gifted
def unitBuilt(pCity, pUnit):
	name = typeName(pUnit)
	try:
		e = iid(FORGE)
		if e != -1 and pCity.getNumActiveBuilding(e) > 0 and pUnit.canFight():
			pUnit.setHasPromotion(iid(STAR_WAND), True)     # 10.1: Artificer's Forge
		elif CASTERS.get(name, ('',))[0] == 'mage':
			pUnit.setHasPromotion(iid(STAR_WAND), True)     # 10.5: every Mage is trained with a Star Wand (not on upgrade)
	except:
		logError("star wand")
	if isPaladin(name) or name == "UNIT_BYZANTINE_CATAPHRACT":
		try:
			e = iid(CITADEL)
			if e != -1 and pCity.getNumActiveBuilding(e) > 0:
				pUnit.changeExperience(CITADEL_XP, -1, False, False, False)    # 10.0: Citadel of Truth (Radiant Knights too, 11.17)
		except:
			logError("citadel xp")
	if isCleric(name) or isPaladin(name):
		d = udata(pUnit)
		d['home'] = (pCity.getX(), pCity.getY())
		if isCleric(name):
			try:
				e = iid(PAGODA)
				if e != -1 and pCity.getNumActiveBuilding(e) > 0:
					d['devo'] = 1      # 10.1: Clerics trained in the Gilded Pagoda's city can cast Devotion
			except:
				logError("pagoda cleric")
		uput(pUnit, d)
	try:
		ubBuilt(pCity, pUnit, name)       # 12.4
	except:
		logError("ub built 12.4")
	if name in SHAMANS:
		try:
			e = iid(TOTEM)
			if e != -1 and pCity.getNumActiveBuilding(e) > 0:
				pUnit.changeExperience(TOTEM_XP, -1, False, False, False)    # 12.2: Totem of the Elements
		except:
			logError("totem xp")
	if name in ("UNIT_AOA_APPRENTICE", "UNIT_AOA_ORC_SHAMAN") and not (isCleric(name) or isPaladin(name)):
		try:
			need = pUnit.experienceNeeded()
		except:
			need = 2
		if pUnit.getExperience() < need:
			pUnit.setExperience(need, -1)

def ubBuilt(pCity, pUnit, name):
	"12.4: House of Venturers (Argonauts +4 XP), Arcane College (magical units +4 XP), Life-Cradle (mages learn Life)."
	e = iid(VENTURERS)
	if name == ARGONAUT and e != -1 and pCity.getNumActiveBuilding(e) > 0:
		pUnit.changeExperience(UB_XP, -1, False, False, False)
	e = iid(VILLA)
	if name == LIFE_LORD and e != -1 and pCity.getNumActiveBuilding(e) > 0:
		pUnit.changeExperience(UB_XP, -1, False, False, False)      # 12.5: Aristocratic Villa
	e = iid(ARCANE_COLLEGE)
	if e != -1 and pCity.getNumActiveBuilding(e) > 0:
		if pUnit.getUnitCombatType() == iid("UNITCOMBAT_MAGIC") or F().isMagicalUnit(pUnit):
			pUnit.changeExperience(UB_XP, -1, False, False, False)
	e = iid(LIFE_CRADLE)
	if e != -1 and pCity.getNumActiveBuilding(e) > 0 and CASTERS.get(name, ('',))[0] == 'mage':
		pUnit.setHasPromotion(iid(SOURCE_PROMOS[1]), True)

def spreadAttempt(pUnit, iReligion, bSuccess):
	"""A Cleric spread its faith: the game uses it up, so put an identical Cleric back. Only a success uses one of its spreads.
	10.1: with The Thousand Spires a Missionary's first successful spread puts it back too (its second uses it up)."""
	name = typeName(pUnit)
	if isMissionary(name):
		if not bSuccess or actLimit(pUnit.getOwner()) < 2:
			return
		d = {}
		if hasData(pUnit):
			d = udata(pUnit)
		if d.get('spent', 0) >= 1:
			return
		d['spent'] = d.get('spent', 0) + 1
	elif not isCleric(name):
		return
	else:
		d = udata(pUnit)
		if d.get('spent', 0) >= actLimit(pUnit.getOwner(), pUnit):
			return      # 10.11: it had no spread left (the block was missed): the game uses it up, no copy comes back
		if bSuccess:
			d['spent'] = d.get('spent', 0) + 1
	u = gc.getPlayer(pUnit.getOwner()).initUnit(pUnit.getUnitType(), pUnit.getX(), pUnit.getY(), UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
	for k in range(gc.getNumPromotionInfos()):
		if pUnit.isHasPromotion(k) and not u.isHasPromotion(k):
			u.setHasPromotion(k, True)
	u.setLevel(pUnit.getLevel())
	u.setExperience(pUnit.getExperience(), -1)
	u.setDamage(pUnit.getDamage(), -1)
	u.finishMoves()
	uput(u, d)

def cannotSpread(iOwner, iUnitID):
	"Cleric that already spread its faith once (CvGameUtils.cannotSpreadReligion)."
	try:
		u = gc.getPlayer(iOwner).getUnit(iUnitID)
		if u is None or u.isNone():
			return False
		if not isCleric(typeName(u)):
			return False
		return udata(u).get('spent', 0) >= actLimit(iOwner, u)
	except:
		return False

def homeCity(pUnit, d):
	h = d.get('home')
	if h is None:
		return None
	p = CyMap().plot(h[0], h[1])
	if p.isNone() or not p.isCity():
		return None
	c = p.getPlotCity()
	if c.getOwner() != pUnit.getOwner():
		return None
	return c

def unitKilled(pUnit, iAttacker):
	"An Eternal Wheel Cleric leaves a Missionary in its home city, an Eternal Wheel Paladin leaves a Cleric."
	name = typeName(pUnit)
	if name not in ("UNIT_AOA_CLERIC_WHEEL", "UNIT_AOA_PALADIN_WHEEL"):
		return
	d = udata(pUnit)
	c = homeCity(pUnit, d)
	if c is None:
		return
	if name == "UNIT_AOA_CLERIC_WHEEL":
		newUnit(pUnit.getOwner(), "UNIT_HINDU_MISSIONARY", c.getX(), c.getY())
		note(pUnit.getOwner(), "The Wheel turns: a missionary of the Eternal Wheel rises in %s." % c.getName(), c.getX(), c.getY())
	else:
		u = newUnit(pUnit.getOwner(), "UNIT_AOA_CLERIC_WHEEL", c.getX(), c.getY())
		uput(u, {'home': (c.getX(), c.getY())})
		note(pUnit.getOwner(), "The Wheel turns: a Cleric of the Eternal Wheel rises in %s." % c.getName(), c.getX(), c.getY())

def unitLost(pUnit):
	"""A caster with spell data was upgraded: the game made a new unit and removed the old one, without its data.
	Find the new unit (same owner, made this turn, same level and experience, one of the old unit's upgrades) and copy the data."""
	if not hasData(pUnit) or isSwapping(pUnit):
		return
	try:
		d = udata(pUnit)
		old = gc.getUnitInfo(pUnit.getUnitType())
		pPlayer = gc.getPlayer(pUnit.getOwner())
		turn = gc.getGame().getGameTurn()
		(u, it) = pPlayer.firstUnit(False)
		while u:
			# 10.16: the game gives an upgraded unit the old unit's creation turn, so match that too (the old check
			# looked only for units made this turn, missed every upgrade, and reset spell prices)
			made = u.getGameTurnCreated()
			if u.getID() != pUnit.getID() and (made == turn or made == pUnit.getGameTurnCreated()) and not hasData(u) \
					and u.getLevel() == pUnit.getLevel() and u.getX() == pUnit.getX() and u.getY() == pUnit.getY():
				cls = gc.getUnitInfo(u.getUnitType()).getUnitClassType()
				if old.getUpgradeUnitClass(cls) and u.getExperience() == pUnit.getExperience():
					if isPaladin(typeName(u)):
						# a Cleric that became a Paladin keeps its home and costs, not its Cleric charges
						for k in ('spent', 'ash', 'mon'):
							if k in d:
								del d[k]
					uput(u, d)
					return
			(u, it) = pPlayer.nextUnit(it, False)
	except:
		logError("spells unitLost")

def unitGifted(pUnit, iGiver):
	"A Harmonious Scroll Cleric given to another civ: that civ thinks better of the giver (+2, at most +4 from one civ)."
	if typeName(pUnit) != "UNIT_AOA_CLERIC_SCROLL":
		return
	iTaker = pUnit.getOwner()
	if iTaker == iGiver or iTaker < 0:
		return
	st = F().getState()
	g = st.setdefault('scrollgift', {})
	have = g.get((iTaker, iGiver), 0)
	if have >= SCROLL_GIFT_MAX:
		return
	add = min(SCROLL_GIFT, SCROLL_GIFT_MAX - have)
	gc.getPlayer(iTaker).AI_changeAttitudeExtra(iGiver, add)
	g[(iTaker, iGiver)] = have + add
	F().putState(st)
	note(iGiver, "%s welcomes the Cleric of the Harmonious Scroll (+%d attitude toward you)." % (gc.getPlayer(iTaker).getCivilizationShortDescription(0), add))

def combatWon(pWinner):
	if typeName(pWinner) == "UNIT_AOA_PALADIN_SCROLL":
		gc.getPlayer(pWinner.getOwner()).changeGold(SCROLL_KILL_CROWNS)

# ---------------------------------------------------------------- start of a player's turn
def playerTurn(st, iPlayer):
	"Insight ends, Ancestor Spirits fade, the computer casts. Only short lists are looked at."
	turn = gc.getGame().getGameTurn()
	pPlayer = gc.getPlayer(iPlayer)
	s2 = st.get('sanct2')
	if s2 and iPlayer in s2:
		if s2[iPlayer] <= turn:
			del s2[iPlayer]
			(u, it) = pPlayer.firstUnit(False)
			while u:
				if u.getDamage() > 0:
					u.setDamage(0, -1)
				(u, it) = pPlayer.nextUnit(it, False)
			note(iPlayer, "Sanctuary of Life heals your units again.")
	ins = st.get('insight')
	if ins:
		b = iid(INSIGHT)
		for key in list(ins.keys()):
			if key[0] == iPlayer and ins[key] <= turn:
				c = pPlayer.getCity(key[1])
				if c is not None and not c.isNone() and b != -1:
					c.setNumRealBuilding(b, 0)
				del ins[key]
	med = st.get('meditate')
	if med:
		for key in list(med.keys()):
			if key[0] == iPlayer:
				c = pPlayer.getCity(key[1])
				if c is None or c.isNone():
					del med[key]      # the city was lost
	anc = st.get('anc')
	if anc:
		keep = []
		tId = iid(ANCESTOR)
		for (o, uid, until) in anc:
			if o == iPlayer and until <= turn:
				u = unitAlive(o, uid, tId)
				if u is not None:
					u.kill(False, -1)
			else:
				keep.append((o, uid, until))
		st['anc'] = keep
	# 10.21: the Harmonious Scroll Paladin's upkeep is no longer paid back here: it starts Self-Sufficient
	if not pPlayer.isHuman():
		try:
			aiCast(st, iPlayer)
		except:
			logError("aiCast")

# ---------------------------------------------------------------- the computer's casting (simple: once per caster per turn)
AI_ORDER = ["raisegreater", "raisedead", "creation", "worldbreaker", "earthshake", "flameball", "lightning", "starfall", "mending", "mindshare", "insight", "meditate", "mendveil", "shift", "devotion"]

def aiConsolers(iPlayer, clerics, consolers):
	"12.6: the computer Heralds turn Clerics into Consolers (keeping a reserve of crowns) and bless stacks of 3 or more."
	pPlayer = gc.getPlayer(iPlayer)
	for u in clerics:
		if pPlayer.getGold() < CONSOLE_COST + 100:
			break
		if u.canMove():
			doConsole(u)
	for u in consolers:
		for (a, block) in faithActions(u):
			if block:
				continue
			if len(ownUnits(u.plot(), iPlayer)) < 3:
				break
			riteUse(u, a)
			break

def aiCast(st, iPlayer):
	_stHint[0] = st
	try:
		aiCastAll(st, iPlayer)
	finally:
		_stHint[0] = None

def aiCastAll(st, iPlayer):
	pPlayer = gc.getPlayer(iPlayer)
	casters = []
	wands = []
	eWand = iid(STAR_WAND)
	clerics = []
	consolers = []
	heralds = pPlayer.getCivilizationType() == iid(CONSOLE_CIV)
	(u, it) = pPlayer.firstUnit(False)
	while u:
		if heralds:
			nm = typeName(u)
			if nm == "UNIT_AOA_CLERIC_WHEEL":
				clerics.append(u)
			elif nm == CONSOLER:
				consolers.append(u)
		if typeName(u) in CASTERS:
			casters.append(u)
		if eWand != -1 and u.isHasPromotion(eWand):
			wands.append(u)
		(u, it) = pPlayer.nextUnit(it, False)
	try:
		aiConsolers(iPlayer, clerics, consolers)      # 12.6
	except:
		logError("ai consolers")
	try:
		aiBallista(st, iPlayer)      # 11.7
	except:
		logError("ai ballista")
	for u in wands:
		try:
			if not wandBlock(u):
				q = bestEnemyStack(u.plot(), iPlayer)
				if q is not None:
					useWand(u, q)
		except:
			logError("ai wand")
	if st['mana'].get(iPlayer, 0) < RAISE_COST:
		return
	for u in casters:
		spells = unitSpells(u)
		if not spells:
			continue
		for key in AI_ORDER:
			i = SPELL_INDEX[key]
			if i not in spells:
				continue
			if key == "mindshare" and len(ownUnits(u.plot(), iPlayer)) < 4:
				continue
			if key == "devotion":
				lack = 0
				for v in ownUnits(u.plot(), iPlayer):
					if not v.isHasPromotion(iid(DEVOTED)):
						lack = lack + 1
				if lack < 2:
					continue
			if key == "mending":
				hurtN = 0
				for v in ownUnits(u.plot(), iPlayer):
					if v.getDamage() >= 20:
						hurtN = hurtN + 1
				if hurtN == 0:
					continue
			if key == "meditate":
				p = u.plot()
				if p.isCity() and st.get('meditate', {}).get((iPlayer, p.getPlotCity().getID())):
					continue      # 11.17: a Monk already meditates there
			if key == "shift":
				p = u.plot()
				if not (p.isCity() or p.isHills() or p.getFeatureType() in (iid("FEATURE_FOREST"), iid("FEATURE_JUNGLE"))):
					continue
			if spellBlock(u, i):
				continue
			target = None
			if key == "flameball":
				target = bestEnemyStack(u.plot(), iPlayer)
			if key == "lightning":
				target = lightningTarget(u)
			# cast() reads the state with getState(), which hands back this same object once it is saved
			F().putState(st)
			if cast(u, i, target):
				break
		if st['mana'].get(iPlayer, 0) < RAISE_COST:
			return

# ---------------------------------------------------------------- 11.7: Arcane Ballista, Spellward, spell effects
# The Ballista fires from its city (once per turn, mana per shot) at the strongest enemy unit on a tile in range.
# Nothing here runs every turn for everyone: the targets are looked up only when a player opens the Fire button,
# and for a computer civ only when it owns a Ballista (at most one) and has the mana to fire.
BALLISTA = "BUILDING_AOA_ARCANE_BALLISTA"
BALLISTA_CLASS = "BUILDINGCLASS_AOA_ARCANE_BALLISTA"
BALLISTA_BTN = 7769
BALLISTA_RANGE = 4
BALLISTA_FAR = 8              # with Beam Magic
BALLISTA_FAR_TECH = "TECH_LASER"
BALLISTA_COST = 100
BALLISTA_FAR_COST = 150      # a shot beyond BALLISTA_RANGE
BALLISTA_PCT = 50
SPELLWARD = "PROMOTION_AOA_SPELLWARD"
SPELLWARD_PCT = 50
SPELL_FX = "EFFECT_ARTILLERY_SHELL_EXPLODE"

def spellFx(pPlot):
	"The explosion shown on a tile a spell or a Ballista shot hits (looks only, nothing changes)."
	try:
		e = iid(SPELL_FX)
		if e != -1 and pPlot is not None and not pPlot.isNone():
			CyEngine().triggerEffect(e, pPlot.getPoint())
	except:
		pass

def spellwarded(pPlot, iCaster, what):
	"""Spellward: every unit on the tile with Spellward that is not on the caster's side rolls 50%; the first
	success blocks the spell for the whole tile. Returns True if blocked (both sides are told)."""
	e = iid(SPELLWARD)
	if e == -1:
		return False
	iTeam = gc.getPlayer(iCaster).getTeam()
	game = gc.getGame()
	for u in plotUnits(pPlot):
		if u.isHasPromotion(e) and gc.getPlayer(u.getOwner()).getTeam() != iTeam:
			if game.getSorenRandNum(100, "AoA Spellward") < SPELLWARD_PCT:
				name = gc.getUnitInfo(u.getUnitType()).getDescription()
				note(u.getOwner(), "Your %s's Spellward turns aside the enemy %s." % (name, what), pPlot.getX(), pPlot.getY())
				note(iCaster, "An enemy %s's Spellward turns aside your %s." % (name, what), pPlot.getX(), pPlot.getY())
				return True
	return False

def ballistaId():
	return iid(BALLISTA)

def hasBallista(pCity):
	b = ballistaId()
	return b != -1 and pCity is not None and not pCity.isNone() and pCity.getNumBuilding(b) > 0

def ballistaReach(iPlayer):
	try:
		if gc.getTeam(gc.getPlayer(iPlayer).getTeam()).isHasTech(iid(BALLISTA_FAR_TECH)):
			return BALLISTA_FAR
	except:
		pass
	return BALLISTA_RANGE

def ballistaDist(pCity, pPlot):
	return max(abs(pPlot.getX() - pCity.getX()), abs(pPlot.getY() - pCity.getY()))

def ballistaCost(pCity, pPlot):
	if pCity.getOwner() == gc.getBARBARIAN_PLAYER():
		return 0
	if pPlot is not None and ballistaDist(pCity, pPlot) > BALLISTA_RANGE:
		return BALLISTA_FAR_COST
	return BALLISTA_COST

def ballistaFiredTurn(pCity):
	st = F().peekState()
	if not st:
		return -1
	return st.get('bal', {}).get((pCity.getOwner(), pCity.getID()), -1)

def ballistaOk(pCity, pPlot, iMana=-1):
	"A tile this Ballista can hit now: in range, seen by its owner, with an enemy unit, and the shot affordable."
	iPlayer = pCity.getOwner()
	d = ballistaDist(pCity, pPlot)
	if d < 1 or d > ballistaReach(iPlayer):
		return False
	if iPlayer != gc.getBARBARIAN_PLAYER() and not pPlot.isVisible(gc.getPlayer(iPlayer).getTeam(), False):
		return False
	if wandTarget(pPlot, iPlayer) is None:
		return False
	if iMana < 0:
		iMana = mana(iPlayer)
	return iMana >= ballistaCost(pCity, pPlot)

def ballistaTiles(pCity):
	"Every tile the Ballista could hit now (looked up only on a click or for a computer civ's shot)."
	pMap = CyMap()
	r = ballistaReach(pCity.getOwner())
	m = mana(pCity.getOwner())
	out = []
	for dx in range(-r, r + 1):
		for dy in range(-r, r + 1):
			q = pMap.plot(pCity.getX() + dx, pCity.getY() + dy)
			if q is not None and not q.isNone() and ballistaOk(pCity, q, m):
				out.append(q)
	return out

def ballistaBlock(pCity):
	if not hasBallista(pCity):
		return "This city has no Arcane Ballista."
	if ballistaFiredTurn(pCity) == gc.getGame().getGameTurn():
		return "The Ballista has already fired this turn."
	if mana(pCity.getOwner()) < BALLISTA_COST:
		return "Not enough mana (a shot costs %d)." % BALLISTA_COST
	if not ballistaTiles(pCity):
		return "No enemy units in range that you can afford to hit."
	return ""

def ballistaFire(pCity, pPlot, st):
	"""Fire at the strongest enemy unit on the tile. Checks everything again (the click may be old).
	Uses and changes the caller's state; returns True if the shot was fired."""
	iPlayer = pCity.getOwner()
	turn = gc.getGame().getGameTurn()
	if not hasBallista(pCity):
		return False
	bal = st.setdefault('bal', {})
	if bal.get((iPlayer, pCity.getID()), -1) == turn:
		return False
	cost = ballistaCost(pCity, pPlot)
	have = st['mana'].get(iPlayer, 0)
	if iPlayer == gc.getBARBARIAN_PLAYER():
		have = cost
	if not ballistaOk(pCity, pPlot, have):
		return False
	t = wandTarget(pPlot, iPlayer)
	if t is None:
		return False
	if cost:
		st['mana'][iPlayer] = have - cost
	bal[(iPlayer, pCity.getID())] = turn
	spellFx(pPlot)
	name = gc.getUnitInfo(t.getUnitType()).getDescription()
	iVictim = t.getOwner()
	if spellwarded(pPlot, iPlayer, "Ballista shot"):
		return True
	hurtMagic(t, BALLISTA_PCT, iPlayer)
	note(iPlayer, "The Arcane Ballista of %s strikes the enemy %s." % (pCity.getName(), name), pPlot.getX(), pPlot.getY())
	note(iVictim, "An Arcane Ballista in %s strikes your %s." % (pCity.getName(), name), pPlot.getX(), pPlot.getY())
	return True

def ballistaBest(pCity):
	"The tile with the strongest enemy unit the Ballista can hit now, or None."
	best = None
	bestS = -1
	iPlayer = pCity.getOwner()
	for q in ballistaTiles(pCity):
		t = wandTarget(q, iPlayer)
		if t is not None and unitStrength(t) > bestS:
			best = q
			bestS = unitStrength(t)
	return best

def aiBallista(st, iPlayer):
	"A computer civ fires each of its Ballistas (it builds at most one) at the strongest enemy unit in range."
	pPlayer = gc.getPlayer(iPlayer)
	try:
		if pPlayer.getBuildingClassCount(iid(BALLISTA_CLASS)) <= 0:
			return
	except:
		return
	if st['mana'].get(iPlayer, 0) < BALLISTA_COST:
		return
	(c, it) = pPlayer.firstCity(False)
	while c:
		if hasBallista(c):
			q = ballistaBest(c)
			if q is not None:
				ballistaFire(c, q, st)
		(c, it) = pPlayer.nextCity(it, False)

def addCityButtons(screen, pCity, iRow, iIndex):
	"The Fire button on the city screen's bottom bar, at the end of the last row (iIndex: its place in that row)."
	try:
		if pCity is None or pCity.isNone() or pCity.getOwner() != gc.getGame().getActivePlayer() or not hasBallista(pCity):
			return
		btn = gc.getBuildingInfo(ballistaId()).getButton()
		screen.appendMultiListButton("BottomButtonContainer", btn, iRow, WidgetTypes.WIDGET_PYTHON, BALLISTA_BTN, pCity.getID(), False)
		screen.show("BottomButtonContainer")
		if ballistaBlock(pCity):
			screen.disableMultiListButton("BottomButtonContainer", iRow, iIndex, btn)
	except:
		logError("ballista button")

def ballistaHelp(pCity):
	iPlayer = pCity.getOwner()
	r = ballistaReach(iPlayer)
	s = u"<color=255,215,120>Fire the Arcane Ballista</color>\nPick a tile up to %d away: the strongest enemy unit there loses %d%% of its health (Gunpowder units %d%%) and can die. Once per turn." % (
		r, BALLISTA_PCT, BALLISTA_PCT * (100 + GUN_MAGIC) / 100)
	if r > BALLISTA_RANGE:
		s = s + u"\nCost: %d mana up to %d tiles, %d beyond (you have %d)" % (BALLISTA_COST, BALLISTA_RANGE, BALLISTA_FAR_COST, mana(iPlayer))
	else:
		s = s + u"\nCost: %d mana (you have %d)" % (BALLISTA_COST, mana(iPlayer))
	b = ballistaBlock(pCity)
	if b:
		s = s + u"\n<color=255,90,90>" + b + u"</color>"
	return s

def ballistaClicked(iData2):
	iPlayer = gc.getGame().getActivePlayer()
	pCity = gc.getPlayer(iPlayer).getCity(iData2)
	if pCity is None or pCity.isNone():
		return 1
	why = ballistaBlock(pCity)
	if why:
		note(iPlayer, why)
		return 1
	_pick.clear()
	_pick['city'] = iData2
	_pick['button'] = BALLISTA_BTN
	try:
		CyInterface().clearSelectedCities()
	except:
		pass
	CyInterface().setInterfaceMode(InterfaceModeTypes.INTERFACEMODE_PYTHON_PICK_PLOT)
	return 1

def ballistaNet(iPlayer, iCity, iPlot):
	"onModNetMessage: every computer fires the shot the same way."
	pCity = gc.getPlayer(iPlayer).getCity(iCity)
	if pCity is None or pCity.isNone() or iPlot < 0:
		return
	st = F().getState()
	ok = ballistaFire(pCity, CyMap().plotByIndex(iPlot), st)
	F().putState(st)
	if not ok:
		note(iPlayer, "The Ballista did not fire: " + (ballistaBlock(pCity) or "that tile cannot be hit."))
	refresh(iPlayer)
