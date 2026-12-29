## Sid Meier's Civilization 4
## Copyright Firaxis Games 2005
##
## Implementaion of miscellaneous game functions

import CvUtil
from CvPythonExtensions import *
import CvEventInterface

# globals
gc = CyGlobalContext()

# Ashes of Armageddon: the game calls canBuild, cannotConstruct and cannotTrain thousands of times
# a turn, mostly for things the mod does not care about. The few numbers the mod does care about
# are looked up once, so every other call leaves after a single comparison.
_aoa = {}
_mod = []

def aoaIds():
	if not _aoa:
		look = gc.getInfoTypeForString
		_aoa['leyBuild'] = look("BUILD_LEY_WELL")
		_aoa['scrubBuild'] = look("BUILD_SCRUB_ASHFALL")
		_aoa['renewBuild'] = look("BUILD_ASHEN_RENEWAL")
		_aoa['herdsBuild'] = look("BUILD_AOA_CALL_HERDS")
		_aoa['tame'] = {}
		for n in ("BUILD_TAME_WOLF", "BUILD_TAME_LION", "BUILD_TAME_PANTHER", "BUILD_TAME_BEAR", "BUILD_TAME_EAGLE"):
			v = look(n)
			if v != -1:
				_aoa['tame'][v] = 1
		_aoa['buildings'] = {}
		for n in ("BUILDING_BLASPHEMOUS_ALTAR", "BUILDING_AOA_ABYSSAL_OBELISK", "BUILDING_HOLY_SHRINE", "BUILDING_DOOMFORGE", "BUILDING_HALLOWED_BASTION", "BUILDING_AOA_ARCANE_BALLISTA", "BUILDING_OTTOMAN_HAMMAM",
		          "BUILDING_AOA_CYCLE_ARCHIVES", "BUILDING_AOA_GARDEN_SANCTUARY", "BUILDING_AOA_GARDEN_WALL", "BUILDING_AOA_GARDEN_GROVE", "BUILDING_AOA_GARDEN_SPRING", "BUILDING_AOA_SPROUTING"):
			v = look(n)
			if v != -1:
				_aoa['buildings'][v] = 1
		_aoa['gbuild'] = {}
		for n in ("BUILDING_AOA_GARDEN_SANCTUARY", "BUILDING_AOA_GARDEN_WALL", "BUILDING_AOA_GARDEN_GROVE", "BUILDING_AOA_GARDEN_SPRING", "BUILDING_AOA_SPROUTING"):
			v = look(n)
			if v != -1:
				_aoa['gbuild'][v] = 1
		_aoa['gmaul'] = look("UNIT_AOA_GARDEN_MAUL")
		_aoa['units'] = {}
		for n in ("UNIT_EMBER_PRELATE", "UNIT_DREAD_MARSHAL", "UNIT_HALLOWMAUL", "UNIT_SOULMAUL", "UNIT_HALLOWMAUL_2", "UNIT_HALLOWMAUL_3", "UNIT_SOULMAUL_2", "UNIT_SOULMAUL_3", "UNIT_AOA_VOIDBRINGER", "UNIT_AOA_VOIDBRINGER_2", "UNIT_AOA_VOIDBRINGER_3", "UNIT_AEGIS", "UNIT_AEGIS_LINK", "UNIT_SIEGE_WAIN", "UNIT_SETTLER", "UNIT_AOA_APPRENTICE", "UNIT_AOA_ADEPT", "UNIT_AOA_ARCHMAGE", "UNIT_AOA_NECROMANCER", "UNIT_AOA_LICH", "UNIT_AOA_ORC_SHAMAN", "UNIT_AOA_CHIEF_SHAMAN", "UNIT_AOA_GRAND_SHAMAN", "UNIT_AOA_FLESH_CRAFTER", "UNIT_AOA_LIFE_LORD", "UNIT_AOA_SEEDBEARER", "UNIT_AOA_GARDEN_MAUL"):
			v = look(n)
			if v != -1:
				_aoa['units'][v] = 1
		# 9.6: every Aegis II-V of the five kinds
		for k in ("CELESTIAL", "LIFE", "MIND", "SPIRIT", "PRIMAL"):
			for n in ("UNIT_AEGIS_%s" % k, "UNIT_AEGIS_%s_3" % k, "UNIT_AEGIS_%s_4" % k, "UNIT_AEGIS_%s_5" % k):
				v = look(n)
				if v != -1:
					_aoa['units'][v] = 1
	return _aoa

_gcity = [-2]       # 12.8: (x, y) of the Garden of the World city, None if none yet, -2 not read yet (AoaCycle_1 resets it)

def gardenHere(pCity):
	"12.8: True if this is the Garden of the World city, which builds only Garden buildings and units."
	g = _gcity[0]
	if g == -2:
		try:
			import AoaCycle_1
			g = AoaCycle_1.gardenXY()
		except:
			g = None
		_gcity[0] = g
	return g is not None and pCity.getX() == g[0] and pCity.getY() == g[1]

def aoaMod():
	"The mod's main module, imported the first time it is needed."
	if not _mod:
		import FfhLite
		_mod.append(FfhLite)
	return _mod[0]

_spreadActs = {}
_hurryActs = {}
_wardActs = {}

class CvGameUtils:
	"Miscellaneous game functions"
	def __init__(self): 
		pass
	
	def isVictoryTest(self):
		if ( gc.getGame().getElapsedGameTurns() > 10 ):
			return True
		else:
			return False

	def isVictory(self, argsList):
		eVictory = argsList[0]
		return True

	def isPlayerResearch(self, argsList):
		ePlayer = argsList[0]
		return True

	def getExtraCost(self, argsList):
		ePlayer = argsList[0]
		return 0

	def createBarbarianCities(self):
		return False
		
	def createBarbarianUnits(self):
		return False
		
	def skipResearchPopup(self,argsList):
		ePlayer = argsList[0]
		return False
		
	def showTechChooserButton(self,argsList):
		ePlayer = argsList[0]
		return True

	def getFirstRecommendedTech(self,argsList):
		ePlayer = argsList[0]
		return TechTypes.NO_TECH

	def getSecondRecommendedTech(self,argsList):
		ePlayer = argsList[0]
		eFirstTech = argsList[1]
		return TechTypes.NO_TECH
	
	def canRazeCity(self,argsList):
		iRazingPlayer, pCity = argsList
		if gardenHere(pCity):
			return False      # 12.8: the Garden of the World cannot be razed
		try:
			import AoaCrossing_1
			return AoaCrossing_1.canRaze(pCity)      # 11.7: the Ashen Hold cannot be razed
		except:
			pass
		return True
	
	def canDeclareWar(self,argsList):
		iAttackingTeam, iDefendingTeam = argsList
		return True
	
	def skipProductionPopup(self,argsList):
		pCity = argsList[0]
		return False
		
	def showExamineCityButton(self,argsList):
		pCity = argsList[0]
		return True

	def getRecommendedUnit(self,argsList):
		pCity = argsList[0]
		return UnitTypes.NO_UNIT

	def getRecommendedBuilding(self,argsList):
		pCity = argsList[0]
		return BuildingTypes.NO_BUILDING

	def updateColoredPlots(self):
		return False

	def isActionRecommended(self,argsList):
		pUnit = argsList[0]
		iAction = argsList[1]
		return False

	def unitCannotMoveInto(self,argsList):
		ePlayer = argsList[0]		
		iUnitId = argsList[1]
		iPlotX = argsList[2]
		iPlotY = argsList[3]
		return False

	def cannotHandleAction(self,argsList):
		# 10.11: a second lock on Clerics: the spread order of a Cleric that has used its spread is refused here too.
		# Called for each action button; only the spread actions get past the first (set) check.
		try:
			iAction = argsList[1]
			if not _spreadActs:
				for i in range(gc.getNumActionInfos()):
					if gc.getActionInfo(i).getMissionType() == MissionTypes.MISSION_SPREAD:
						_spreadActs[i] = 1
				_spreadActs[-99] = 1
				# 11.0: Hurry actions too, so a Trade Cart can't hurry production in the city that built it
				for i in range(gc.getNumActionInfos()):
					if gc.getActionInfo(i).getMissionType() == MissionTypes.MISSION_HURRY:
						_hurryActs[i] = 1
				# 11.7: the Spellward promotion, for mages only (its unit category also holds the Ash workers)
				eWard = gc.getInfoTypeForString("PROMOTION_AOA_SPELLWARD")
				for i in range(gc.getNumActionInfos()):
					a = gc.getActionInfo(i)
					if eWard != -1 and a.getCommandType() == CommandTypes.COMMAND_PROMOTION and a.getCommandData() == eWard:
						_wardActs[i] = 1
			if iAction in _wardActs:
				pUnit = CyInterface().getHeadSelectedUnit()
				if pUnit is not None and not pUnit.isNone():
					import AoaSpells_1
					return AoaSpells_1.typeName(pUnit) not in AoaSpells_1.MAGE_TYPES
				return False
			if iAction in _hurryActs:
				pUnit = CyInterface().getHeadSelectedUnit()
				if pUnit is not None and not pUnit.isNone():
					import AoaSpells_1
					if AoaSpells_1.typeName(pUnit) == AoaSpells_1.TRADE_CART and AoaSpells_1.atHome(pUnit):
						return True
				return False
			if iAction in _spreadActs:
				pUnit = CyInterface().getHeadSelectedUnit()
				if pUnit is not None and not pUnit.isNone():
					import AoaSpells_1
					return AoaSpells_1.cannotSpread(pUnit.getOwner(), pUnit.getID())
		except:
			pass
		return False

	def canBuild(self,argsList):
		# Ashes of Armageddon: a Ley Well can be built on any mana node you own (it replaces an improvement there)
		ids = aoaIds()
		if argsList[2] == ids['renewBuild']:
			try:
				return aoaMod().canBuildRenewal(argsList[0], argsList[1], argsList[3])
			except:
				return 0
		if argsList[2] == ids['herdsBuild']:
			try:
				return aoaMod().canBuildHerds(argsList[0], argsList[1], argsList[3])
			except:
				return 0
		if argsList[2] == ids['scrubBuild']:
			try:
				return aoaMod().canBuildScrub(argsList[0], argsList[1], argsList[3])
			except:
				return -1
		if argsList[2] in ids['tame']:
			try:
				return aoaMod().canBuildTame(argsList[0], argsList[1], argsList[2], argsList[3])
			except:
				return 0
		if argsList[2] != ids['leyBuild']:
			return -1	# Returning -1 means ignore; 0 means Build cannot be performed; 1 or greater means it can
		try:
			m = aoaMod()
			if m.TIMING:
				t0 = m.time.clock()
				r = m.canBuildLeyWell(argsList[0], argsList[1], argsList[3])
				m.tAdd("canBuild", t0)
				return r
			return m.canBuildLeyWell(argsList[0], argsList[1], argsList[3])
		except:
			pass
		return -1

	def cannotFoundCity(self,argsList):
		iPlayer, iPlotX, iPlotY = argsList
		# 12.0: no city within 2 tiles of The Wound (a cached position, no saved-state read)
		try:
			if aoaMod().nearWound(iPlotX, iPlotY, 2):
				return True
			import AoaCycle_1
			return AoaCycle_1.onGardenTile(iPlotX, iPlotY)      # 12.8: not on the Garden of the World
		except:
			return False

	def cannotSelectionListMove(self,argsList):
		pPlot = argsList[0]
		bAlt = argsList[1]
		bShift = argsList[2]
		bCtrl = argsList[3]
		return False

	def cannotSelectionListGameNetMessage(self,argsList):
		eMessage = argsList[0]
		iData2 = argsList[1]
		iData3 = argsList[2]
		iData4 = argsList[3]
		iFlags = argsList[4]
		bAlt = argsList[5]
		bShift = argsList[6]
		return False

	def cannotDoControl(self,argsList):
		eControl = argsList[0]
		return False

	def canResearch(self,argsList):
		ePlayer = argsList[0]
		eTech = argsList[1]
		bTrade = argsList[2]
		return False

	def cannotResearch(self,argsList):
		ePlayer = argsList[0]
		eTech = argsList[1]
		bTrade = argsList[2]
		return False

	def canDoCivic(self,argsList):
		ePlayer = argsList[0]
		eCivic = argsList[1]
		return False

	def cannotDoCivic(self,argsList):
		try:
			return aoaMod().cannotDoCivic(argsList[0], argsList[1])
		except:
			pass
		return False
		
	def canTrain(self,argsList):
		pCity = argsList[0]
		eUnit = argsList[1]
		bContinue = argsList[2]
		bTestVisible = argsList[3]
		bIgnoreCost = argsList[4]
		bIgnoreUpgrades = argsList[5]
		return False

	def cannotTrain(self,argsList):
		# the game passes six values here (the last is bIgnoreUpgrades), so read them by position
		if _gcity[0] is not None and gardenHere(argsList[0]) and argsList[1] != aoaIds()['gmaul']:
			return True      # 12.8: the Garden of the World trains only Garden Mauls
		if argsList[1] not in aoaIds()['units']:
			return False
		try:
			return aoaMod().cannotTrain(argsList[0], argsList[1], argsList[4])
		except:
			pass
		return False

	def canConstruct(self,argsList):
		pCity = argsList[0]
		eBuilding = argsList[1]
		bContinue = argsList[2]
		bTestVisible = argsList[3]
		bIgnoreCost = argsList[4]
		return False

	def cannotConstruct(self,argsList):
		if _gcity[0] is not None and gardenHere(argsList[0]) and argsList[1] not in aoaIds()['gbuild']:
			return True      # 12.8: the Garden of the World builds only Garden buildings
		if argsList[1] not in aoaIds()['buildings']:
			return False
		try:
			return aoaMod().cannotConstruct(argsList[0], argsList[1], argsList[3])
		except:
			pass
		return False

	def canCreate(self,argsList):
		pCity = argsList[0]
		eProject = argsList[1]
		bContinue = argsList[2]
		bTestVisible = argsList[3]
		return False

	def cannotCreate(self,argsList):
		pCity = argsList[0]
		eProject = argsList[1]
		bContinue = argsList[2]
		bTestVisible = argsList[3]
		return False

	def canMaintain(self,argsList):
		pCity = argsList[0]
		eProcess = argsList[1]
		bContinue = argsList[2]
		return False

	def cannotMaintain(self,argsList):
		pCity = argsList[0]
		eProcess = argsList[1]
		bContinue = argsList[2]
		return False

	def AI_chooseTech(self,argsList):
		ePlayer = argsList[0]
		bFree = argsList[1]
		return TechTypes.NO_TECH

	def AI_chooseProduction(self,argsList):
		pCity = argsList[0]
		return False

	def AI_unitUpdate(self,argsList):
		pUnit = argsList[0]
		return False

	def AI_doWar(self,argsList):
		eTeam = argsList[0]
		return False

	def AI_doDiplo(self,argsList):
		ePlayer = argsList[0]
		return False

	def calculateScore(self,argsList):
		ePlayer = argsList[0]
		bFinal = argsList[1]
		bVictory = argsList[2]
		
		iPopulationScore = CvUtil.getScoreComponent(gc.getPlayer(ePlayer).getPopScore(), gc.getGame().getInitPopulation(), gc.getGame().getMaxPopulation(), gc.getDefineINT("SCORE_POPULATION_FACTOR"), True, bFinal, bVictory)
		iLandScore = CvUtil.getScoreComponent(gc.getPlayer(ePlayer).getLandScore(), gc.getGame().getInitLand(), gc.getGame().getMaxLand(), gc.getDefineINT("SCORE_LAND_FACTOR"), True, bFinal, bVictory)
		iTechScore = CvUtil.getScoreComponent(gc.getPlayer(ePlayer).getTechScore(), gc.getGame().getInitTech(), gc.getGame().getMaxTech(), gc.getDefineINT("SCORE_TECH_FACTOR"), True, bFinal, bVictory)
		iWondersScore = CvUtil.getScoreComponent(gc.getPlayer(ePlayer).getWondersScore(), gc.getGame().getInitWonders(), gc.getGame().getMaxWonders(), gc.getDefineINT("SCORE_WONDER_FACTOR"), False, bFinal, bVictory)
		return int(iPopulationScore + iLandScore + iWondersScore + iTechScore)

	def doHolyCity(self):
		return False

	def doHolyCityTech(self,argsList):
		eTeam = argsList[0]
		ePlayer = argsList[1]
		eTech = argsList[2]
		bFirst = argsList[3]
		return False

	def doGold(self,argsList):
		ePlayer = argsList[0]
		return False

	def doResearch(self,argsList):
		ePlayer = argsList[0]
		return False

	def doGoody(self,argsList):
		ePlayer = argsList[0]
		pPlot = argsList[1]
		pUnit = argsList[2]
		return False

	def doGrowth(self,argsList):
		pCity = argsList[0]
		return False

	def doProduction(self,argsList):
		pCity = argsList[0]
		return False

	def doCulture(self,argsList):
		pCity = argsList[0]
		return False

	def doPlotCulture(self,argsList):
		pCity = argsList[0]
		bUpdate = argsList[1]
		ePlayer = argsList[2]
		iCultureRate = argsList[3]
		return False

	def doReligion(self,argsList):
		pCity = argsList[0]
		return False

	def cannotSpreadReligion(self,argsList):
		# 9.6: a Cleric spreads its faith only once. The game passes the five values directly (the stock code read argsList[0]).
		try:
			a = argsList
			if len(a) == 1:
				a = a[0]
			import AoaSpells_1
			return AoaSpells_1.cannotSpread(a[0], a[1])
		except:
			pass
		return False

	def doGreatPeople(self,argsList):
		pCity = argsList[0]
		return False

	def doMeltdown(self,argsList):
		pCity = argsList[0]
		return False
	
	def doReviveActivePlayer(self,argsList):
		"allows you to perform an action after an AIAutoPlay"
		iPlayer = argsList[0]
		return False
	
	def doPillageGold(self, argsList):
		"controls the gold result of pillaging"
		pPlot = argsList[0]
		pUnit = argsList[1]
		
		iPillageGold = 0
		iPillageGold = CyGame().getSorenRandNum(gc.getImprovementInfo(pPlot.getImprovementType()).getPillageGold(), "Pillage Gold 1")
		iPillageGold += CyGame().getSorenRandNum(gc.getImprovementInfo(pPlot.getImprovementType()).getPillageGold(), "Pillage Gold 2")

		iPillageGold += (pUnit.getPillageChange() * iPillageGold) / 100
		
		return iPillageGold
	
	def doCityCaptureGold(self, argsList):
		"controls the gold result of capturing a city"
		
		pOldCity = argsList[0]
		
		iCaptureGold = 0
		
		iCaptureGold += gc.getDefineINT("BASE_CAPTURE_GOLD")
		iCaptureGold += (pOldCity.getPopulation() * gc.getDefineINT("CAPTURE_GOLD_PER_POPULATION"))
		iCaptureGold += CyGame().getSorenRandNum(gc.getDefineINT("CAPTURE_GOLD_RAND1"), "Capture Gold 1")
		iCaptureGold += CyGame().getSorenRandNum(gc.getDefineINT("CAPTURE_GOLD_RAND2"), "Capture Gold 2")

		if (gc.getDefineINT("CAPTURE_GOLD_MAX_TURNS") > 0):
			iCaptureGold *= cyIntRange((CyGame().getGameTurn() - pOldCity.getGameTurnAcquired()), 0, gc.getDefineINT("CAPTURE_GOLD_MAX_TURNS"))
			iCaptureGold /= gc.getDefineINT("CAPTURE_GOLD_MAX_TURNS")
		
		return iCaptureGold
	
	def citiesDestroyFeatures(self,argsList):
		iX, iY= argsList
		return True
		
	def canFoundCitiesOnWater(self,argsList):
		iX, iY= argsList
		return False
		
	def doCombat(self,argsList):
		pSelectionGroup, pDestPlot = argsList
		return False

	def getConscriptUnitType(self, argsList):
		iPlayer = argsList[0]
		iConscriptUnitType = -1 #return this with the value of the UNIT TYPE you want to be conscripted, -1 uses default system
		
		return iConscriptUnitType

	def getCityFoundValue(self, argsList):
		iPlayer, iPlotX, iPlotY = argsList
		iFoundValue = -1 # Any value besides -1 will be used
		
		return iFoundValue
		
	def canPickPlot(self, argsList):
		pPlot = argsList[0]
		try:
			import AoaSpells_1
			return AoaSpells_1.canPickPlot(pPlot)
		except:
			pass
		return True
		
	def getUnitCostMod(self, argsList):
		iPlayer, iUnit = argsList
		iCostMod = -1 # Any value > 0 will be used
		
		return iCostMod

	def getBuildingCostMod(self, argsList):
		iPlayer, iCityID, iBuilding = argsList
		pPlayer = gc.getPlayer(iPlayer)
		pCity = pPlayer.getCity(iCityID)
		
		iCostMod = -1 # Any value > 0 will be used
		
		return iCostMod
		
	def canUpgradeAnywhere(self, argsList):
		pUnit = argsList
		
		bCanUpgradeAnywhere = 0
		
		return bCanUpgradeAnywhere
		
	def getWidgetHelp(self, argsList):
		eWidgetType, iData1, iData2, bOption = argsList
		# 11.11: the mod's advisor buttons on the top bar, shown like the game's own advisor popups
		if eWidgetType == WidgetTypes.WIDGET_PYTHON and iData1 >= 7790 and iData1 <= 7795:
			names = ( u"Ritual Advisor", u"Mana Advisor", u"Prophecy Advisor", u"Chronicle", u"Throne Room", u"Emberfall" )
			return u"<color=80,200,235,255>" + names[iData1 - 7790] + u"</color>"
		# 12.0: the owned Ancient Codex in the tech screen: its effect, and how it is won on this map
		if eWidgetType == WidgetTypes.WIDGET_PYTHON and iData1 == 7796:
			try:
				e = gc.getInfoTypeForString("TECH_ANCIENT_CODEX")
				txt = u"<color=0,255,0,255>" + gc.getTechInfo(e).getDescription() + u"</color>\n" + CyTranslator().getText("TXT_KEY_TECH_ANCIENT_CODEX_HELP", ())
				if CyMap().plot(0, 0).getScriptData() == "AOA_CROSSING":
					txt = txt + u"\nGained by taking the Ashen Hold"
				elif CyMap().getMapScriptName().find("Sundered") >= 0:
					txt = txt + u"\nGained by taking or razing Ashen Spire"
				return txt
			except:
				return u""
		# 9.6: the spell and faith buttons on the bottom bar
		if eWidgetType == WidgetTypes.WIDGET_PYTHON and iData1 >= 7700 and iData1 < 7770:
			try:
				import AoaSpells_1
				return AoaSpells_1.widgetHelp(iData1, iData2)
			except:
				pass
		return u""
		
	def getUpgradePriceOverride(self, argsList):
		iPlayer, iUnitID, iUnitTypeUpgrade = argsList
		
		return -1	# Any value 0 or above will be used
	
	def getExperienceNeeded(self, argsList):
		# use this function to set how much experience a unit needs
		iLevel, iOwner = argsList
		
		iExperienceNeeded = 0

		# regular epic game experience		
		iExperienceNeeded = iLevel * iLevel + 1

		iModifier = gc.getPlayer(iOwner).getLevelExperienceModifier()
		if (0 != iModifier):
			iExperienceNeeded += (iExperienceNeeded * iModifier + 99) / 100   # ROUND UP
			
		return iExperienceNeeded
		
