## CvEmberfallAdvisor_6.py - the "Emberfall" card game screen for Ashes of Armageddon.
## 9.0: the Master of Embers in the lobby (no wager, his own record) and the Master's Ember card in the deck builder.
## Views on one screen: the lobby (pick a civ you have met, set a wager), the deck builder (with the card upgrades), the table and the result.
## Same look as the other advisor screens. Python 2.4 compatible.
## Nothing here runs unless the screen is open: the game is driven by clicks and by the screen's own update() calls.
##
## Widget names: the game splits a name such as "EfRow3" into a function name ("EfRow") and a number (3), so every clickable widget is named
## <letters><number> and read back with split_name(), which works whichever way the engine hands the name over.
from CvPythonExtensions import *
import CvUtil
import CvScreenEnums
import time
import random
import EmberfallLogic_6 as EF

# FfhLite is loaded lazily: importing it here would loop back into the game's startup imports.
class _LazyFfhLite:
	def __getattr__(self, name):
		import FfhLite as _m
		return getattr(_m, name)
FfhLite = _LazyFfhLite()

gc = CyGlobalContext()
ArtFileMgr = CyArtFileMgr()
localText = CyTranslator()

# Screen id used to route clicks back to this screen (Ritual 30, Mana 31, Prophecy 32, Chronicle 33, Throne 34).
EMBERFALL_ADVISOR_ID = 35

ART = "Art/Interface/Emberfall/"
def art_card(s, v):
	return ART + "Ember_card_%02d_2.dds" % (s * 10 + v - 1)
def art_dim(s, v):
	return ART + "Ember_dim_%02d_2.dds" % (s * 10 + v - 1)
ART_BACK = ART + "Ember_back_1.dds"

ART_MASTER = ART + "Ember_master_1.dds"
ART_MASTER_DIM = ART + "Ember_masterdim_1.dds"

def card_variant(c, mods, dimmed):
	"(a short tag, the picture) of a card. The tag goes into the widget name, so a card with another look gets another widget. mods None means the full rules."
	s = c[0]
	v = c[1]
	if s == EF.SPECIAL_SUIT:
		if dimmed:
			return ("Md", ART_MASTER_DIM)
		return ("Me", ART_MASTER)
	idx = s * 10 + v - 1
	if mods is not None:
		if v >= 7 and c in mods['plain']:
			if dimmed:
				return ("Pd", ART + "Ember_plaindim_%02d_1.dds" % idx)
			return ("Pl", ART + "Ember_plain_%02d_1.dds" % idx)
		if v == 6 and c in mods['six']:
			if dimmed:
				return ("Ld", ART + "Ember_linkdim_%02d_1.dds" % idx)
			return ("Lk", ART + "Ember_link_%02d_1.dds" % idx)
	if dimmed:
		return ("Off", art_dim(s, v))
	return ("On", art_card(s, v))
def art_solid(name):
	return ART + "Ember_solid_%s_1.dds" % name

SUIT_COLORS = ["240,130,60", "215,75,90", "125,165,230", "80,190,190", "235,180,70", "165,165,170"]

def uni(text):
	if isinstance(text, str) and hasattr(text, "decode"):
		return text.decode("utf-8", "replace")
	return text

GOLD = u"240,200,120,255"
GREY = u"150,150,150,255"
WHITE = u"235,228,218,255"
GREEN = u"130,230,130,255"
RED = u"235,130,120,255"

def suitColor(s):
	"The colour of a suit, as a text colour."
	return SUIT_COLORS[s] + u",255"

# How long each step of a game takes to play out (seconds). The computer's turn is slow on purpose, so every card can be followed.
# The screen keeps its own clock (see advanceClock): the slower of the engine's frame time and the wall clock.
T_BEGIN = 0.5
T_LIMIT = 0.4
T_AI_THINK = 1.2
T_AI_DRAW = 1.4
T_AI_END = 2.4
T_HUMAN_END = 1.3

# a random-deck generator that keeps going between clicks, so every click gives a new deck
_deckRng = random.Random()

def split_name(name, ident):
	"'EfRow3' -> ('EfRow', 3); a name with no number keeps the id the engine gave."
	n = len(name)
	j = n
	while j > 0 and name[j - 1] in "0123456789":
		j = j - 1
	if j < n:
		return (name[0:j], int(name[j:]))
	return (name, ident)

def cardText(c):
	if c[0] == EF.SPECIAL_SUIT:
		return u"The Master's Ember"
	return u"%s %d" % (EF.SUITS[c[0]], c[1])

class CvEmberfallAdvisor:
	"Emberfall screen"

	def __init__(self):
		self.SCREEN_NAME = "EmberfallAdvisor"
		self.EXIT_NAME = "EfExit"
		self.W_SCREEN = 1024
		self.H_SCREEN = 768
		self.X_CENTER = 512
		self.Z_TEXT = -6.3
		self.X_EXIT = 994
		self.Y_EXIT = 726
		self.mode = "lobby"
		self.used = []
		self.shownBefore = {}
		self.panelsMade = False
		self.dbgU = 0
		self.dbgI = 0
		self.fdRun = 0.0          # seconds, from the frame time the engine gives update()
		self.wallRun = 0.0        # seconds, from the wall clock
		self.lastWall = None
		self.clk = 0.0
		self.lastStepAt = 0.0
		self.stepGap = 0.0
		self.lastFd = 0.0
		# lobby
		self.info = None
		self.sel = -1
		self.page = 0
		self.wager = 0
		self.note = u""
		# deck builder
		self.work = []
		self.deckNote = u""
		self.upg = {'up7': [], 'up6': [], 'ready7': 0, 'ready6': 0, 'src': {}}
		self.upMode = False
		self.pend = None
		# game
		self.G = None
		self.opId = -1
		self.opName = u""
		self.opStyle = u""
		self.opStyleNum = 0
		self.gameWager = 0
		self.next = 0.0
		self.cur = []
		self.prev = []
		self.last = {0: None, 1: None}
		self.resultText = u""
		self.settled = False

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, EMBERFALL_ADVISOR_ID)

	# ------------------------------------------------------------ opening
	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return
		screen.setRenderInterfaceOnly(True)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)
		screen.setDimensions(screen.centerX(0), screen.centerY(0), self.W_SCREEN, self.H_SCREEN)
		screen.addDDSGFC("EfBackground", ArtFileMgr.getInterfaceArtInfo("MAINMENU_SLIDESHOW_LOAD").getPath(), 0, 0, self.W_SCREEN, self.H_SCREEN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.addPanel("EfTopPanel", u"", u"", True, False, 0, 0, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_TOPBAR)
		screen.addPanel("EfBottomPanel", u"", u"", True, False, 0, 713, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_BOTTOMBAR)
		screen.showWindowBackground(False)
		# one set of panels for each view; only the current view's are shown
		self.panels = {
			"lobby": [("EfPLobbyList", 22, 66, 520, 640), ("EfPLobbyInfo", 556, 66, 446, 640)],
			"deck": [("EfPDeck", 22, 66, 772, 640), ("EfPDeckSide", 800, 66, 202, 640)],
			"table": [("EfPOpp", 22, 62, 774, 206), ("EfPMid", 22, 272, 774, 172), ("EfPYou", 22, 448, 774, 258), ("EfPTurnT", 806, 62, 196, 644)],
			"over": [("EfPOver", 232, 180, 560, 330), ("EfPTurnO", 806, 62, 196, 644)]}
		for view in self.panels:
			for (name, x, y, w, h) in self.panels[view]:
				screen.addPanel(name, u"", u"", False, False, x, y, w, h, PanelStyles.PANEL_STYLE_MAIN)
				screen.hide(name)
		self.shownBefore = {}
		self.panelsMade = True
		self.load()
		if self.G is not None and self.G.over:
			self.G = None
		if self.G is not None:
			self.mode = "table"
		else:
			self.mode = "lobby"
			if self.info.get('masterStart'):
				# the Master's challenge was accepted: straight to the table
				rows = self.info['rows']
				for i in range(len(rows)):
					if rows[i].get('master'):
						self.sel = i
						self.page = 0
						self.startGame()
						break
		self.redraw()

	def load(self):
		"Read what the lobby needs from the game (opponents, crowns, caps)."
		try:
			self.info = FfhLite.emberOpponents(gc.getGame().getActivePlayer())
		except:
			self.info = {'rows': [], 'cap': 0, 'era': u"", 'gold': 0, 'ready7': 0, 'ready6': 0, 'myUp': 0, 'card': 0}
		rows = self.info['rows']
		for r in rows:
			r['name'] = uni(r['name'])
			r['civ'] = uni(r['civ'])
			r['style'] = uni(r['style'])
		self.info['era'] = uni(self.info['era'])
		self.loadUpgrades()
		if self.sel >= len(rows):
			self.sel = -1
		if self.sel < 0:
			for i in range(len(rows)):
				if not rows[i]['war']:
					self.sel = i
					break
		self.clampWager(True)

	def loadUpgrades(self):
		try:
			self.upg = FfhLite.emberUpgradeInfo(gc.getGame().getActivePlayer())
		except:
			self.upg = {'up7': [], 'up6': [], 'ready7': 0, 'ready6': 0, 'src': {}}

	def myMods(self):
		"The human's card rules as the deck builder shows them."
		return EF.make_mods(self.upg['up7'], self.upg['up6'])

	# ------------------------------------------------------------ the screen's own clock and sounds
	def advanceClock(self, fDelta):
		"Called from update(). The clock is the slower of the frame time the engine reports and the wall clock, and either one is ignored if it is not moving."
		try:
			d = float(fDelta)
		except:
			d = 0.0
		if d > 3.0:
			d = d / 1000.0
		if d < 0.0:
			d = 0.0
		if d > 0.25:
			d = 0.25
		self.lastFd = d
		now = time.clock()   # 11.0: time.time() only moves in 128-second steps in the game
		w = 0.0
		if self.lastWall is not None:
			w = now - self.lastWall
		self.lastWall = now
		if w < 0.0:
			w = 0.0
		if w > 0.25:
			w = 0.25
		self.fdRun = self.fdRun + d
		self.wallRun = self.wallRun + w
		if self.dbgU > 300 and self.fdRun < 0.01 * self.wallRun:
			self.clk = self.wallRun
		elif self.dbgU > 300 and self.wallRun < 0.01 * self.fdRun:
			self.clk = self.fdRun
		elif self.fdRun < self.wallRun:
			self.clk = self.fdRun
		else:
			self.clk = self.wallRun

	def snd(self, name):
		try:
			CyInterface().playGeneralSound("AS2D_EMBERFALL_" + name)
		except:
			pass

	# ------------------------------------------------------------ drawing helpers
	def start(self):
		self.used = []

	def finish(self):
		"Hide every widget the last view drew that this view did not."
		screen = self.getScreen()
		now = {}
		for n in self.used:
			now[n] = 1
		for n in self.shownBefore:
			if n not in now:
				try:
					screen.hide(n)
				except:
					pass
		self.shownBefore = now
		for view in self.panels:
			for (name, x, y, w, h) in self.panels[view]:
				if view == self.mode:
					screen.show(name)
				else:
					screen.hide(name)

	def label(self, name, text, x, y, justify=CvUtil.FONT_LEFT_JUSTIFY, font=FontTypes.GAME_FONT):
		screen = self.getScreen()
		screen.setLabel(name, "Background", uni(text), justify, x, y, self.Z_TEXT, font, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.show(name)
		self.used.append(name)

	def button(self, name, text, x, y, justify=CvUtil.FONT_LEFT_JUSTIFY, d1=1, d2=0, font=FontTypes.TITLE_FONT):
		"A clickable piece of text."
		screen = self.getScreen()
		screen.setText(name, "Background", uni(text), justify, x, y, self.Z_TEXT, font, WidgetTypes.WIDGET_GENERAL, d1, d2)
		screen.show(name)
		self.used.append(name)

	def pic(self, name, art, x, y, w, h, d1=-1, d2=-1):
		screen = self.getScreen()
		screen.setImageButton(name, art, x, y, w, h, WidgetTypes.WIDGET_GENERAL, d1, d2)
		screen.show(name)
		self.used.append(name)

	def mtext(self, name, text, x, y, w, h):
		"Text that wraps inside a box (made again on every redraw)."
		screen = self.getScreen()
		try:
			screen.deleteWidget(name)
		except:
			pass
		screen.addMultilineText(name, uni(text), x, y, w, h, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_CENTER_JUSTIFY)
		screen.show(name)
		self.used.append(name)

	def rect(self, name, color, x, y, w, h, d1=-1, d2=-1):
		if w < 1:
			return
		self.pic(name, art_solid(color), x, y, w, h, d1, d2)

	def drawExit(self):
		szExit = u"<font=4>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>"
		self.button(self.EXIT_NAME, szExit, self.X_EXIT, self.Y_EXIT, CvUtil.FONT_RIGHT_JUSTIFY)

	def title(self, text):
		self.label("EfTitle", u"<font=4b><color=%s>%s</color></font>" % (GOLD, text), self.X_CENTER, 8, CvUtil.FONT_CENTER_JUSTIFY, FontTypes.TITLE_FONT)

	def redraw(self):
		self.start()
		try:
			if self.mode == "lobby":
				self.drawLobby()
			elif self.mode == "deck":
				self.drawDeck()
			elif self.mode == "table":
				self.drawTable()
			else:
				self.drawOver()
		except:
			try:
				FfhLite.logError("emberfall draw " + self.mode)
			except:
				pass
		self.drawExit()
		self.finish()

	# ------------------------------------------------------------ lobby
	ROWS_PER_PAGE = 9

	def clampWager(self, first=False):
		m = self.maxWager()
		if first:
			self.wager = m // 4
		if self.wager > m:
			self.wager = m
		if self.wager < 0:
			self.wager = 0

	def maxWager(self):
		try:
			rows = self.info['rows']
			if self.sel >= 0 and self.sel < len(rows) and not rows[self.sel]['war']:
				return rows[self.sel]['maxWager']
		except:
			pass
		return 0

	def styleNote(self, name):
		for i in range(len(EF.STYLES)):
			if EF.STYLES[i] == name:
				return EF.STYLE_NOTES[i]
		return u""

	def recordText(self, rec, noCrowns=False):
		"(text, colour) for the record against a ruler, or None before the first game."
		if not rec:
			return None
		w = rec[0]
		l = rec[1]
		d = rec[2]
		net = rec[3]
		if w + l + d <= 0:
			return None
		t = u"Record %d-%d" % (w, l)
		if d > 0:
			t = t + u"-%d" % d
		if noCrowns:
			return (t, GREY)
		if net > 0:
			col = GREEN
			t = t + u", net +%d" % net
		elif net < 0:
			col = RED
			t = t + u", net %d" % net
		else:
			col = GREY
			t = t + u", net 0"
		if net == 1 or net == -1:
			t = t + u" crown"
		else:
			t = t + u" crowns"
		return (t, col)

	def drawLobby(self):
		self.title(u"EMBERFALL")
		rows = self.info['rows']
		self.label("EfListHead", u"<font=3b><color=%s>Rulers you have met</color></font>" % GOLD, 42, 76, font=FontTypes.TITLE_FONT)
		if not rows:
			self.label("EfNoRows", u"<font=3><color=%s>You have not met anyone to play yet.</color></font>" % GREY, 42, 120)
		first = self.page * self.ROWS_PER_PAGE
		for k in range(self.ROWS_PER_PAGE):
			i = first + k
			y = 112 + k * 64
			if i >= len(rows):
				continue
			r = rows[i]
			if i == self.sel:
				col = GOLD
				mark = u"> "
			elif r['war']:
				col = GREY
				mark = u""
			else:
				col = WHITE
				mark = u""
			self.button("EfRow%d" % k, u"<font=3b><color=%s>%s%s</color></font>" % (col, mark, r['name']), 46, y, CvUtil.FONT_LEFT_JUSTIFY, i, 0)
			self.label("EfRowCiv%d" % k, u"<font=2><color=%s>(%s)</color></font>" % (GREY, r['civ']), 46 + 16 + 10 * len(mark + r['name']), y + 3)
			self.label("EfRowStyle%d" % k, u"<font=2><color=%s>Playing style: %s</color></font>" % (GREY, r['style']), 46, y + 24)
			self.label("EfRowUp%d" % k, u"<font=2><color=%s>Deck upgrades: %d/%d</color></font>" % (GREY, r['upg'], EF.UPGRADE_TOTAL), 46, y + 42)
			isMaster = r.get('master')
			if not isMaster:
				self.label("EfRowTreas%d" % k, u"<font=2><color=%s>%s</color></font>" % (GREY, self.crowns(r['gold'])), 522, y + 4, CvUtil.FONT_RIGHT_JUSTIFY)
			rt = self.recordText(r.get('rec'), isMaster)
			if rt is not None:
				self.label("EfRowRec%d" % k, u"<font=2><color=%s>%s</color></font>" % (rt[1], rt[0]), 522, y + 24, CvUtil.FONT_RIGHT_JUSTIFY)
			st = u""
			if isMaster:
				st = u"Waits for a rematch"
			elif r['war']:
				st = u"At war with you"
			elif r['room'] <= 0:
				st = u"Maxed this age"
			if st:
				self.label("EfRowState%d" % k, u"<font=2><color=%s>%s</color></font>" % (GREY, st), 522, y + 42, CvUtil.FONT_RIGHT_JUSTIFY)
		if self.page > 0:
			self.button("EfPagePrev", u"<font=3>PREVIOUS</font>", 46, 686, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
		if (self.page + 1) * self.ROWS_PER_PAGE < len(rows):
			self.button("EfPageNext", u"<font=3>NEXT</font>", 522, 686, CvUtil.FONT_RIGHT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
		self.drawLobbyInfo()

	def crowns(self, n):
		if n == 1:
			return u"1 crown"
		return u"%d crowns" % n

	def cantAfford(self, r):
		"Who cannot pay a wager (the most you can wager is half the poorer treasury)."
		mine = self.info['gold'] < 2
		theirs = r['gold'] < 2
		if mine and theirs:
			return u"Neither of you can afford a wager."
		if theirs:
			if r['gold'] <= 0:
				return u"%s has no crowns to wager." % r['name']
			return u"%s cannot afford a wager." % r['name']
		return u"You cannot afford a wager."

	def drawDeckBlock(self, x, y, canStart):
		"Your deck's upgrades, the upgrades ready, BUILD DECK and START GAME."
		self.label("EfDeckInfo", u"<font=3>Your deck: %d/%d upgrades</font>" % (self.info.get('myUp', 0), EF.UPGRADE_TOTAL), x, y)
		ready = self.info.get('ready7', 0) + self.info.get('ready6', 0)
		if ready > 0:
			self.label("EfUpReady", u"<font=3><color=130,230,130,255>Upgrades ready: %d</color></font>" % ready, x, y + 22)
		self.button("EfBuild", u"<font=4><color=%s>BUILD DECK</color></font>" % GOLD, x, y + 58)
		if canStart:
			self.button("EfStart", u"<font=4><color=130,255,130,255>START GAME</color></font>", x, y + 106)
		if self.note:
			self.label("EfNote", u"<font=2><color=240,150,130,255>%s</color></font>" % self.note, x, y + 152)

	def drawLobbyInfo(self):
		x = 576
		rows = self.info['rows']
		r = None
		if self.sel >= 0 and self.sel < len(rows):
			r = rows[self.sel]
		self.label("EfInfoHead", u"<font=3b><color=%s>The table</color></font>" % GOLD, x, 76, font=FontTypes.TITLE_FONT)
		if r is None:
			if rows:
				self.label("EfInfoNone", u"<font=3><color=%s>Choose a ruler to play.</color></font>" % GREY, x, 120)
			else:
				self.label("EfInfoNone", u"<font=3><color=%s>Meet a ruler to play. You can build your deck now.</color></font>" % GREY, x, 120)
			self.drawDeckBlock(x, 200, False)
			return
		self.label("EfInfoName", u"<font=4><color=%s>%s</color></font>" % (WHITE, r['name']), x, 108, font=FontTypes.TITLE_FONT)
		self.label("EfInfoStyle", u"<font=3><color=%s>Playing style: %s</color></font>" % (GOLD, r['style']), x, 138)
		self.label("EfInfoNote", u"<font=2><color=%s>%s</color></font>" % (GREY, self.styleNote(r['style'])), x, 162)
		if r.get('master'):
			self.label("EfInfoMaster", u"<font=3>He plays for the game, not for crowns.</font>", x, 200)
			self.label("EfInfoMaster2", u"<font=2><color=%s>His deck holds the Master's Ember (3 Heat, banks 10 points, no suit).</color></font>" % GREY, x, 226)
			self.drawDeckBlock(x, 300, True)
			return
		self.label("EfInfoTreas", u"<font=3>Your treasury: %d. Theirs: %d.</font>" % (self.info['gold'], r['gold']), x, 192)
		if r['war']:
			self.label("EfInfoWar", u"<font=3><color=200,130,130,255>You cannot play a ruler you are at war with.</color></font>", x, 232)
			self.drawDeckBlock(x, 500, False)
			return
		self.label("EfInfoCap", u"<font=2><color=%s>%s: win up to %d crowns from each ruler.</color></font>" % (GREY, self.info['era'], self.info['cap']), x, 224)
		self.label("EfInfoCap2", u"<font=2><color=%s>Won from %s so far: %d.</color></font>" % (GREY, r['name'], r['won']), x, 244)
		m = r['maxWager']
		if r['room'] <= 0:
			self.label("EfInfoRoom", u"<font=2><color=240,200,120,255>%s will not lose more crowns to you this age.</color></font>" % r['name'], x, 268)
		# ---- the wager: a readout, a bar that runs from 0 to the most you can wager, the buttons, and (apart from them) playing for fun
		BW = 360
		self.label("EfWagerHead", u"<font=3b><color=%s>Wager</color></font>" % GOLD, x, 300, font=FontTypes.TITLE_FONT)
		self.label("EfWagerText", u"<font=4><color=%s>%s</color></font>" % (WHITE, self.crowns(self.wager)), x + BW, 296, CvUtil.FONT_RIGHT_JUSTIFY, FontTypes.TITLE_FONT)
		if m > 0:
			n = 20
			w = BW // n
			count = 0
			if self.wager > 0:
				count = (self.wager * n + m - 1) // m
			for i in range(n):
				if i < count:
					color = "orange"
				else:
					color = "dark"
				self.rect("EfSlide%d" % i, color, x + i * w, 336, w, 18, i, 0)
			for q in range(5):
				self.label("EfSlideT%d" % q, u"<font=1><color=%s>%d</color></font>" % (GREY, (m * q + 2) // 4), x + (BW * q) // 4, 358, CvUtil.FONT_CENTER_JUSTIFY)
			self.button("EfWMinus10", u"<font=3>-10</font>", x, 388, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
			self.button("EfWMinus1", u"<font=3>-1</font>", x + 60, 388, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
			self.button("EfWPlus1", u"<font=3>+1</font>", x + 110, 388, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
			self.button("EfWPlus10", u"<font=3>+10</font>", x + 160, 388, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
			self.button("EfWMax", u"<font=3>MAX (%d)</font>" % m, x + 250, 388, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
		elif r['room'] > 0:
			self.label("EfNoWager", u"<font=2><color=%s>%s</color></font>" % (GREY, self.cantAfford(r)), x, 340)
		self.rect("EfWDivide", "line", x, 424, BW, 2)
		self.button("EfWFun", u"<font=3><color=130,255,130,255>PLAY FOR FUN</color></font>", x, 438, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
		self.drawDeckBlock(x, 490, True)

	# ------------------------------------------------------------ deck builder
	def previewMods(self, mods):
		"While an upgrade is waiting to be confirmed, the card shows as it will look once upgraded."
		if self.pend is None:
			return mods
		c = self.pend
		plain = {}
		for k in mods['plain']:
			if k != c:
				plain[k] = 1
		six = {}
		for k in mods['six']:
			six[k] = 1
		if c[1] == 6:
			six[c] = 1
		return {'plain': plain, 'six': six}

	def drawDeck(self):
		self.title(u"YOUR DECK")
		have = {}
		for c in self.work:
			have[c] = 1
		mods = self.previewMods(self.myMods())
		cw = 56
		ch = 86
		x0 = 104
		y0 = 80
		for s in range(6):
			self.label("EfSuit%d" % s, u"<font=2><color=%s,255>%s</color></font>" % (SUIT_COLORS[s], EF.SUITS[s]), 36, y0 + s * (ch + 6) + 30, CvUtil.FONT_LEFT_JUSTIFY)
			for v in range(1, 11):
				c = (s, v)
				idx = s * 10 + v - 1
				cx = x0 + (v - 1) * (cw + 6) + 8
				cy = y0 + s * (ch + 6)
				# a card that is in the deck and one that is not use different widgets (and so does a plain card and an upgraded one), so the picture always follows the state
				(tag, art) = card_variant(c, mods, c not in have)
				self.pic("EfCard%s%d" % (tag, idx), art, cx, cy, cw, ch)
		if self.pend is not None:
			c = self.pend
			cx = x0 + (c[1] - 1) * (cw + 6) + 8
			cy = y0 + c[0] * (ch + 6)
			self.rect("EfPendT", "gold", cx - 3, cy - 3, cw + 6, 3)
			self.rect("EfPendB", "gold", cx - 3, cy + ch, cw + 6, 3)
			self.rect("EfPendL", "gold", cx - 3, cy, 3, ch)
			self.rect("EfPendR", "gold", cx + cw, cy, 3, ch)
		# the Special slot (once the Master's Ember has been won), right of the six suits
		if self.info.get('card', 0) > 0:
			mc = EF.MASTER_CARD
			sx = x0 + 10 * (cw + 6) + 8
			self.label("EfSpecHead", u"<font=1b><color=%s>SPECIAL</color></font>" % GOLD, sx + cw // 2, y0 - 13, CvUtil.FONT_CENTER_JUSTIFY)
			(tag, art) = card_variant(mc, mods, mc not in have)
			self.pic("EfCard%s%d" % (tag, mc[0] * 10 + mc[1] - 1), art, sx, y0, cw, ch)
			self.label("EfSpecName1", u"<font=1><color=%s>The Master's</color></font>" % WHITE, sx + cw // 2, y0 + ch + 4, CvUtil.FONT_CENTER_JUSTIFY)
			self.label("EfSpecName2", u"<font=1><color=%s>Ember</color></font>" % WHITE, sx + cw // 2, y0 + ch + 18, CvUtil.FONT_CENTER_JUSTIFY)
		x = 816
		n = len(self.work)
		ccol = GOLD
		if n != EF.DECK:
			ccol = RED
		self.label("EfDeckCount", u"<font=4><color=%s>%d / 45 cards</color></font>" % (ccol, n), x, 84, font=FontTypes.TITLE_FONT)
		(avg, hi) = EF.deck_summary(self.work)
		if self.work:
			self.label("EfDeckAvg", u"<font=3>Average value %.1f</font>" % avg, x, 122)
			self.label("EfDeckHi", u"<font=3>Highest %d</font>" % hi, x, 144)
		per = [0, 0, 0, 0, 0, 0]
		for c in self.work:
			if c[0] < 6:
				per[c[0]] = per[c[0]] + 1
		for i in range(6):
			self.label("EfSuitN%d" % i, u"<font=2><color=%s,255>%s %d</color></font>" % (SUIT_COLORS[i], EF.SUITS[i], per[i]), x + (i % 2) * 92, 172 + (i // 2) * 18)
		self.button("EfDeckDefault", u"<font=4>DEFAULT</font>", x, 234)
		self.button("EfDeckRandom", u"<font=4>RANDOM</font>", x, 272)
		self.button("EfDeckClear", u"<font=4>CLEAR</font>", x, 310)
		# upgrades earned from each source (villages first, wonders last)
		src = self.upg.get('src', {})
		self.label("EfUpEarned", u"<font=3b><color=%s>Upgrades earned</color></font>" % GOLD, x, 356, font=FontTypes.TITLE_FONT)
		names = [('village', u"Tribal villages"), ('artifact', u"Elder Artifacts"), ('tithe', u"Tithe Posts"), ('hut', u"Mudder's Huts"), ('wonder', u"Wonders")]
		for i in range(len(names)):
			(key, nm) = names[i]
			got = src.get(key, 0)
			col = WHITE
			if got >= FfhLite.EMBER_CAP:
				col = GREY
			self.label("EfSrcN%d" % i, u"<font=2><color=%s>%s</color></font>" % (col, nm), x, 380 + i * 20)
			self.label("EfSrcV%d" % i, u"<font=2><color=%s>%d/%d</color></font>" % (col, got, FfhLite.EMBER_CAP), x + 176, 380 + i * 20, CvUtil.FONT_RIGHT_JUSTIFY)
		# your deck and the upgrades ready
		r7 = self.upg['ready7']
		r6 = self.upg['ready6']
		used = EF.count_upgrades(self.myMods(), self.work)
		self.label("EfDeckUp", u"<font=2>Your deck: %d/%d upgrades</font>" % (used, EF.UPGRADE_TOTAL), x, 494)
		if r7 + r6 > 0:
			self.label("EfUpHead", u"<font=3b><color=130,230,130,255>Upgrades ready: %d</color></font>" % (r7 + r6), x, 516, font=FontTypes.TITLE_FONT)
			if r6 > 0 and r7 > 0:
				self.label("EfUpSub", u"<font=2><color=%s>%d for a 7-10, %d for a 6</color></font>" % (GREY, r7, r6), x, 538)
			elif r6 > 0:
				self.label("EfUpSub", u"<font=2><color=%s>for a 6</color></font>" % GREY, x, 538)
		if self.pend is not None:
			c = self.pend
			self.label("EfUpAsk", u"<font=3><color=%s>Upgrade %s?</color></font>" % (WHITE, cardText(c)), x, 566)
			self.label("EfUpWhat", u"<font=2><color=%s>%s</color></font>" % (GREY, self.upgradeText(c)), x, 590)
			self.button("EfUpYes", u"<font=3><color=130,255,130,255>CONFIRM</color></font>", x, 616, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
			self.button("EfUpNo", u"<font=3>CANCEL</font>", x + 110, 616, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
		elif self.upMode:
			self.label("EfUpAsk", u"<font=2><color=%s>Click a plain card to upgrade it.</color></font>" % WHITE, x, 566)
			self.button("EfUpNo", u"<font=3>CANCEL</font>", x, 594, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
		elif r7 + r6 > 0:
			self.button("EfUpgrade", u"<font=4><color=130,255,130,255>UPGRADE</color></font>", x, 566)
		else:
			self.label("EfUpOff", u"<font=4><color=100,100,100,255>UPGRADE</color></font>", x, 566, font=FontTypes.TITLE_FONT)
		if self.deckNote:
			ncol = u"240,150,130,255"
			if self.deckNote[-9:] == u"upgraded." or self.deckNote == u"Deck saved.":
				ncol = u"130,230,130,255"
			self.label("EfDeckNote", u"<font=2><color=%s>%s</color></font>" % (ncol, self.deckNote), x, 656)
		# SAVE sits in the bottom bar, beside EXIT
		if n == EF.DECK:
			self.button("EfDeckSave", u"<font=4><color=130,255,130,255>SAVE</color></font>", self.X_EXIT - 84, self.Y_EXIT, CvUtil.FONT_RIGHT_JUSTIFY)
		else:
			self.label("EfDeckSaveOff", u"<font=4><color=100,100,100,255>SAVE</color></font>", self.X_EXIT - 84, self.Y_EXIT, CvUtil.FONT_RIGHT_JUSTIFY, FontTypes.TITLE_FONT)

	def upgradeText(self, c):
		"What an upgrade does to a card."
		v = c[1]
		ss = EF.card_suits(c)
		if v == 6:
			ss = [c[0], (c[0] + 1) % 6]
		if v == 8:
			return u"Counts as two %s cards." % EF.SUITS[c[0]]
		names = []
		for x in ss:
			names.append(EF.SUITS[x])
		return u"Counts for %s." % u", ".join(names)

	# ------------------------------------------------------------ the log
	def say(self, text, kind=0):
		"One line of the turn log: kind 0 normal, 1 header, 2 detail, 3 good result, 4 bad result."
		self.cur.append((kind, text))

	def newTurnLog(self, k):
		"A new turn: what was the current turn becomes the previous one."
		self.prev = self.cur
		self.cur = []
		if k == 0:
			self.say(u"Your turn", 1)
		else:
			self.say(u"Their turn", 1)

	def who(self, k):
		if k == 0:
			return u"You"
		return self.opName

	def breakdown(self, cards, mods=None):
		"One line per card: the card, its multiplier and its points."
		mults = EF.card_mults(cards, mods)
		lines = []
		for i in range(len(cards)):
			c = cards[i]
			if mults[i] > 1:
				lines.append(u"%s x%d = %d" % (cardText(c), mults[i], EF.card_points(c, mults[i])))
			else:
				lines.append(u"%s = %d" % (cardText(c), EF.card_points(c, 1)))
		return lines

	def suitText(self, cards, mods=None):
		ms = EF.multi_suits(cards, mods)
		out = []
		for (s, m) in ms:
			out.append(u"%s x%d" % (EF.SUITS[s], m))
		return u", ".join(out)

	def record(self, k, cards, kind, pts):
		"Remember how a turn ended (bank, burn or forced bank), for the turn log and for the pot left on the table."
		G = self.G
		mods = G.mods[k]
		rec = {'cards': list(cards), 'kind': kind, 'pts': pts, 'heat': G.heat[k], 'limit': G.limit[k],
		       'mults': EF.card_mults(cards, mods), 'suits': self.suitText(cards, mods)}
		self.last[k] = rec
		if kind == "burn":
			if EF.pot_score(cards, mods) >= 40:
				self.snd("DEATH")
			else:
				self.snd("BURN")
		elif pts >= 40:
			self.snd("APPLAUSE")
		else:
			self.snd("BANK")
		if kind == "burn":
			self.say(u"Burned at Heat %d/%d" % (G.heat[k], G.limit[k]), 4)
			lost = EF.pot_score(cards, mods)
			if lost == 1:
				self.say(u"1 point was lost", 2)
			else:
				self.say(u"%d points was lost" % lost, 2)
		else:
			if pts == 1:
				self.say(u"Banked 1 point", 3)
			else:
				self.say(u"Banked %d points" % pts, 3)
			self.say(u"At Heat %d/%d" % (G.heat[k], G.limit[k]), 2)
			if rec['suits']:
				self.say(rec['suits'], 2)
			for ln in self.breakdown(cards, mods):
				self.say(ln, 2)

	# ------------------------------------------------------------ playing
	def startGame(self):
		iPlayer = gc.getGame().getActivePlayer()
		rows = self.info['rows']
		if self.sel < 0 or self.sel >= len(rows):
			return
		r = rows[self.sel]
		if r['war']:
			return
		deck = FfhLite.emberDeck(iPlayer)
		if not EF.valid_deck(deck, self.info.get('card', 0) > 0):
			self.note = u"Build a 45-card deck first."
			return
		setup = FfhLite.emberSetup(iPlayer, r['id'])
		rng = random.Random(setup['seed'])
		humanFirst = rng.random() < 0.5
		self.G = EF.Game(deck, setup['deck'], rng, setup['target'], humanFirst, setup['styleNum'], setup['mods'], setup['aiMods'])
		self.snd("SHUFFLE")
		self.opId = r['id']
		self.opName = uni(r['name'])
		self.opStyle = r['style']
		self.opStyleNum = setup['styleNum']
		self.gameWager = self.wager
		if self.gameWager > r['maxWager']:
			self.gameWager = r['maxWager']
		self.cur = []
		self.prev = []
		self.last = {0: None, 1: None}
		self.settled = False
		self.resultText = u""
		self.note = u""
		self.G.phase = "new"
		self.next = 0.0
		self.mode = "table"
		self.tick(True)
		self.redraw()

	def concede(self):
		if self.G is None or self.G.over:
			return
		self.endGame(True)

	def endGame(self, conceded=False):
		"The game is over: move the crowns and show the result page."
		G = self.G
		G.over = True
		G.phase = "over"
		if not self.settled:
			self.settled = True
			winner = G.winner()
			if conceded:
				winner = 1
			if conceded or winner == -1:
				self.snd("FOOL")
			elif winner == 0:
				self.snd("WIN")
			else:
				self.snd("LOSE")
			try:
				# 9.7: the crowns move in every player's game; the result line comes back through FfhLite.netApply
				self.resultText = u""
				FfhLite.netSend(FfhLite.NET_EMBER_SETTLE, self.opId, self.gameWager, winner + 1)
			except:
				self.resultText = u""
				try:
					FfhLite.logError("emberSettle")
				except:
					pass
		self.mode = "over"

	def finishTurn(self, k):
		"After a bank or burn: a pause (long after the computer's turn, so you can look at its pot), then the other side's turn."
		if k == 1:
			self.next = self.clk + T_AI_END
		else:
			self.next = self.clk + T_HUMAN_END
		self.G.phase = "between"

	def tick(self, force=False):
		"Move the game along: limit cards one at a time, the computer's moves, the pause between turns."
		G = self.G
		if G is None or G.over or self.mode != "table":
			return
		now = self.clk
		if not force and now < self.next:
			return
		self.stepGap = now - self.lastStepAt
		self.lastStepAt = now
		changed = False
		phase = G.phase
		if phase == "new" or phase == "between":
			k = G.turn
			if phase == "between":
				k = 1 - G.turn
			if not G.begin_turn(k):
				self.endGame()
				self.redraw()
				return
			self.newTurnLog(k)
			if k == 1:
				self.last[1] = None
			else:
				self.last[0] = None
			self.next = now + T_BEGIN
			changed = True
		elif phase == "limit":
			k = G.turn
			c = G.draw_limit_card()
			if c is not None:
				self.snd("DRAW")
			self.next = now + T_LIMIT
			changed = True
			if G.phase == "play":
				if k == 1:
					self.say(u"Limit: %d" % G.limit[1], 2)
				if len(G.deck[k]) == 0:
					self.say(u"No cards left to draw", 4)
					self.finishTurn(k)
				elif k == 1:
					self.next = now + T_AI_THINK
		elif phase == "play" and G.turn == 1:
			k = 1
			potBefore = list(G.pot[k])
			if G.ai_wants_to_bank():
				pts = G.do_bank(k)
				self.record(k, potBefore, "bank", pts)
				self.finishTurn(k)
			else:
				card = G.deck[k][0]
				bankBefore = G.bank[k]
				r = G.draw(k)
				self.snd("DRAW")
				self.say(u"%s (Heat %d)" % (cardText(card), G.heat[k]))
				if r == "burn":
					self.record(k, potBefore + [card], "burn", 0)
					self.finishTurn(k)
				elif r == "forced":
					self.say(u"Deck empty, so they bank", 2)
					self.record(k, potBefore + [card], "bank", G.bank[k] - bankBefore)
					self.finishTurn(k)
				else:
					self.next = now + T_AI_DRAW
			changed = True
		if changed:
			self.redraw()

	def humanDraw(self):
		G = self.G
		if G is None or not G.can_draw(0):
			return
		potBefore = list(G.pot[0])
		bankBefore = G.bank[0]
		card = G.deck[0][0]
		r = G.draw(0)
		self.snd("DRAW")
		self.say(u"%s (Heat %d)" % (cardText(card), G.heat[0]))
		if r == "burn":
			self.record(0, potBefore + [card], "burn", 0)
			self.finishTurn(0)
		elif r == "forced":
			self.say(u"Deck empty, so you bank", 2)
			self.record(0, potBefore + [card], "bank", G.bank[0] - bankBefore)
			self.finishTurn(0)
		self.redraw()

	def humanBank(self):
		G = self.G
		if G is None or not G.can_bank(0):
			return
		potBefore = list(G.pot[0])
		pts = G.do_bank(0)
		self.record(0, potBefore, "bank", pts)
		self.finishTurn(0)
		self.redraw()

	# ------------------------------------------------------------ the table
	def drawPotCards(self, prefix, cards, x, y, cw, ch, width, mods=None):
		"Cards in a row (overlapping when there are many). A card that is being multiplied gets a bar under it and its multiplier, both in the colour of the suit that multiplies it."
		n = len(cards)
		boosts = EF.card_boosts(cards, mods)
		step = cw + 4
		if n > 1 and (n - 1) * step + cw > width:
			step = (width - cw) // (n - 1)
		for i in range(n):
			c = cards[i]
			cx = x + i * step
			(tag, art) = card_variant(c, mods, False)
			self.pic("%sPot%s%d" % (prefix, tag, c[0] * 10 + c[1] - 1), art, cx, y, cw, ch)
			(m, su) = boosts[i]
			if m > 1:
				bw = cw
				if i < n - 1 and step < cw:
					bw = step - 2
				self.rect("%sBar%d_%d" % (prefix, i, su), "suit%d" % su, cx, y + ch + 2, bw, 4)
				self.label("%sMult%d" % (prefix, i), u"<font=3b><color=%s>x%d</color></font>" % (suitColor(su), m), cx + cw // 2, y + ch + 8, CvUtil.FONT_CENTER_JUSTIFY)
		# which suits are being multiplied, in their own colours
		ms = EF.multi_suits(cards, mods)
		if ms:
			parts = []
			for (su, m) in ms:
				parts.append(u"<color=%s>%s x%d</color>" % (suitColor(su), EF.SUITS[su], m))
			self.label(prefix + "Legend", u"<font=3b>%s</font>" % u"   ".join(parts), 776, y + 8, CvUtil.FONT_RIGHT_JUSTIFY)

	def drawGauge(self, prefix, k, x, y, W, known):
		"The Heat bar. It runs from 0 to 40, or, when the limit is known (the computer's), from 0 to that limit."
		G = self.G
		n = len(G.limitCards[k])
		scale = 40
		if known and n > 0 and G.phase != "limit" and G.limit[k] > 0:
			scale = G.limit[k]
		per = W / float(scale)
		safeMin = EF.BASE + n
		heat = G.heat[k]
		if heat > scale:
			heat = scale
		self.rect(prefix + "Bg", "dark", x, y, W, 14)
		whiteTo = heat
		if whiteTo > safeMin:
			whiteTo = safeMin
		self.rect(prefix + "White", "white", x, y, int(whiteTo * per), 14)
		if heat > safeMin:
			self.rect(prefix + "Hot", "orange", x + int(safeMin * per), y, int((heat - safeMin) * per), 14)
		showTick = n > 0 and G.phase != "limit" and (known or G.revealed[k])
		if showTick and G.limit[k] <= scale:
			self.rect(prefix + "Tick", "gold", x + int(G.limit[k] * per) - 1, y - 5, 3, 24)
		step = 10
		if scale <= 20:
			step = 5
		marks = []
		for v in range(0, scale + 1, step):
			if scale - v >= 3 or v == scale:
				marks.append(v)
		if scale not in marks:
			marks.append(scale)
		for v in marks:
			self.label("%sRuler%d" % (prefix, v), u"<font=1><color=%s>%d</color></font>" % (GREY, v), x + int(v * per), y + 17, CvUtil.FONT_CENTER_JUSTIFY)

	def drawTable(self):
		G = self.G
		self.title(u"EMBERFALL")
		t = G.turn
		PW = 62
		PH = 95
		XR = 776
		GW = 560
		# ---- opponent
		self.label("EfOppName", u"<font=3b><color=%s>%s</color></font>" % (GOLD, self.opName), 42, 68, font=FontTypes.TITLE_FONT)
		self.label("EfOppStyle", u"<font=2><color=%s>Playing style: %s</color></font>" % (GREY, self.opStyle), 42, 90)
		self.label("EfOppBank", u"<font=4b><color=%s>Bank %d</color></font>" % (WHITE, G.bank[1]), XR, 68, CvUtil.FONT_RIGHT_JUSTIFY, FontTypes.TITLE_FONT)
		oppLive = (t == 1 and G.phase != "new")
		if oppLive and G.phase != "between":
			pot = G.pot[1]
			if pot:
				self.drawPotCards("EfOpp", pot, 42, 112, PW, PH, 730, G.mods[1])
			else:
				self.label("EfOppEmpty", u"<font=2><color=%s>Pot is empty</color></font>" % GREY, 42, 140)
		elif self.last[1] is not None:
			rec = self.last[1]
			self.drawPotCards("EfOpp", rec['cards'], 42, 112, PW, PH, 730, G.mods[1])
		else:
			self.label("EfOppEmpty", u"<font=2><color=%s>Pot is empty</color></font>" % GREY, 42, 140)
		if self.last[1] is not None and not (oppLive and G.phase == "play"):
			rec = self.last[1]
			if rec['kind'] == "burn":
				self.label("EfOppRecap", u"<font=3b><color=%s>Burned at Heat %d/%d</color></font>" % (RED, rec['heat'], rec['limit']), XR, 96, CvUtil.FONT_RIGHT_JUSTIFY)
			else:
				if rec['pts'] == 1:
					txt = u"Banked 1 point"
				else:
					txt = u"Banked %d points" % rec['pts']
				self.label("EfOppRecap", u"<font=3b><color=%s>%s</color></font>" % (GREEN, txt), XR, 96, CvUtil.FONT_RIGHT_JUSTIFY)
		if oppLive:
			self.drawGauge("EfOppG", 1, 42, 238, GW, True)
			if G.phase == "limit" or not G.limitCards[1]:
				txt = u"Drawing limit cards..."
			else:
				txt = u"Heat %d of %d" % (G.heat[1], G.limit[1])
			self.label("EfOppHeat", u"<font=3>%s</font>" % txt, 42 + GW + 18, 232)
		# ---- middle: what the pot is worth right now, and the piles
		worth = 0
		if not G.over and G.phase != "new" and G.phase != "between":
			worth = EF.pot_score(G.pot[t], G.mods[t])
		if t == 0:
			self.label("EfBankNow", u"<font=3b><color=130,230,130,255>Bank now</color></font>", 42, 282, font=FontTypes.TITLE_FONT)
		else:
			self.label("EfBankNow", u"<font=3b><color=130,230,130,255>Their pot</color></font>", 42, 282, font=FontTypes.TITLE_FONT)
		BW = 520
		self.rect("EfBankBg", "dark", 170, 286, BW, 16)
		fillw = worth
		if fillw > 60:
			fillw = 60
		self.rect("EfBankFill", "green", 170, 286, int(fillw * BW / 60.0), 16)
		for v in range(0, 61, 10):
			self.label("EfBankRuler%d" % v, u"<font=1><color=%s>%d</color></font>" % (GREY, v), 170 + int(v * BW / 60.0), 304, CvUtil.FONT_CENTER_JUSTIFY)
		self.label("EfBankNum", u"<font=4b><color=130,230,130,255>%d</color></font>" % worth, XR, 278, CvUtil.FONT_RIGHT_JUSTIFY, FontTypes.TITLE_FONT)
		# piles and limit cards
		cw = 54
		ch = 82
		yc = 330
		xYou = 250
		xOpp = 690
		self.pic("EfPileYou", ART_BACK, xYou, yc, cw, ch)
		self.label("EfPileYouN", u"<font=3><color=%s>Your deck: %d</color></font>" % (WHITE, len(G.deck[0])), xYou + cw // 2, yc + ch + 6, CvUtil.FONT_CENTER_JUSTIFY)
		self.pic("EfPileOpp", ART_BACK, xOpp, yc, cw, ch)
		self.label("EfPileOppN", u"<font=3><color=%s>Their deck: %d</color></font>" % (WHITE, len(G.deck[1])), xOpp + cw // 2, yc + ch + 6, CvUtil.FONT_CENTER_JUSTIFY)
		# the cards that set the computer's limit come off your deck (face up); the cards that set yours come off its deck
		if t == 1 and G.phase != "new" and G.phase != "between":
			x1 = xYou + cw + 50
			for i in range(len(G.limitCards[1])):
				c = G.limitCards[1][i]
				(tag, art) = card_variant(c, G.mods[0], False)
				self.pic("EfLimOpp%s%d" % (tag, c[0] * 10 + c[1] - 1), art, x1 + i * (cw + 6), yc, cw, ch)
			if G.phase != "limit":
				self.label("EfLimOppCap", u"<font=3><color=%s>Their limit: %d</color></font>" % (WHITE, G.limit[1]), x1 + (3 * cw + 12) // 2, yc + ch + 6, CvUtil.FONT_CENTER_JUSTIFY)
		elif t == 0 and G.phase != "new" and G.phase != "between":
			x2 = xOpp - 26 - cw - 2 * (cw + 6)
			for i in range(len(G.limitCards[0])):
				c = G.limitCards[0][i]
				if G.revealed[0]:
					(tag, art) = card_variant(c, G.mods[1], False)
					self.pic("EfLimYou%s%d" % (tag, c[0] * 10 + c[1] - 1), art, x2 + i * (cw + 6), yc, cw, ch)
				else:
					self.pic("EfLimYouBack%d" % i, ART_BACK, x2 + i * (cw + 6), yc, cw, ch)
			if G.revealed[0]:
				self.label("EfLimYouCap", u"<font=3><color=%s>Your limit: %d</color></font>" % (WHITE, G.limit[0]), x2 + (3 * cw + 12) // 2, yc + ch + 6, CvUtil.FONT_CENTER_JUSTIFY)
			elif G.limitCards[0]:
				self.label("EfLimYouCap", u"<font=2><color=%s>Your limit cards</color></font>" % GREY, x2 + (3 * cw + 12) // 2, yc + ch + 6, CvUtil.FONT_CENTER_JUSTIFY)
		# ---- you
		self.label("EfYouName", u"<font=3b><color=%s>You</color></font>" % GOLD, 42, 456, font=FontTypes.TITLE_FONT)
		self.label("EfYouBank", u"<font=4b><color=%s>Bank %d</color></font>" % (WHITE, G.bank[0]), XR, 456, CvUtil.FONT_RIGHT_JUSTIFY, FontTypes.TITLE_FONT)
		pot = G.pot[0]
		if pot:
			self.drawPotCards("EfYou", pot, 42, 486, PW, PH, 730, G.mods[0])
		else:
			self.label("EfYouEmpty", u"<font=2><color=%s>Pot is empty</color></font>" % GREY, 42, 514)
		self.drawGauge("EfYouG", 0, 42, 612, GW, False)
		if t == 0 and G.phase != "new" and G.phase != "between":
			n = len(G.limitCards[0])
			if n == 0 or G.phase == "limit":
				txt = u"Drawing limit cards..."
			else:
				txt = u"Heat %d (limit %d-%d)" % (G.heat[0], EF.BASE + n, EF.BASE + 10 * n)
			self.label("EfYouHeat", u"<font=3>%s</font>" % txt, 42 + GW + 18, 606)
		elif t == 0 and G.revealed[0]:
			self.label("EfYouHeat", u"<font=3>Heat %d of %d</font>" % (G.heat[0], G.limit[0]), 42 + GW + 18, 606)
		# ---- buttons
		myTurn = (G.turn == 0 and G.phase == "play")
		if myTurn and len(G.deck[0]) > 0:
			self.button("EfDraw", u"<font=4><color=130,255,130,255>DRAW</color></font>", 42, 652)
		else:
			self.label("EfDrawOff", u"<font=4><color=100,100,100,255>DRAW</color></font>", 42, 652, font=FontTypes.TITLE_FONT)
		if myTurn and G.pot[0]:
			self.button("EfBank", u"<font=4><color=240,200,120,255>BANK</color></font>", 170, 652)
		else:
			self.label("EfBankOff", u"<font=4><color=100,100,100,255>BANK</color></font>", 170, 652, font=FontTypes.TITLE_FONT)
		self.button("EfConcede", u"<font=2><color=%s>CONCEDE</color></font>" % GREY, 430, 659, CvUtil.FONT_LEFT_JUSTIFY, 1, 0, FontTypes.GAME_FONT)
		self.drawTurnLog()

	# ------------------------------------------------------------ the turn log (right-hand column)
	TURN_LINES = 34

	def drawTurnLog(self):
		"The whole of this turn, one line for each thing that happened, with the turn before it dimmed above."
		cur = list(self.cur)
		prev = list(self.prev)
		room = self.TURN_LINES - len(cur) - 1
		if room < 0:
			cur = cur[-self.TURN_LINES:]
			prev = []
		else:
			if len(prev) > room:
				prev = prev[len(prev) - room:]
		lines = []
		for (kind, text) in prev:
			lines.append((5, text))
		if prev and cur:
			lines.append((6, u""))
		for ln in cur:
			lines.append(ln)
		y = 72
		i = 0
		for (kind, text) in lines:
			i = i + 1
			if kind == 1:
				col = GOLD
				fnt = u"3b"
			elif kind == 2:
				col = GREY
				fnt = u"2"
			elif kind == 3:
				col = GREEN
				fnt = u"3b"
			elif kind == 4:
				col = RED
				fnt = u"3b"
			elif kind == 5:
				col = u"110,110,110,255"
				fnt = u"2"
			elif kind == 6:
				y = y + 8
				continue
			else:
				col = WHITE
				fnt = u"2"
			self.label("EfTL%d" % i, u"<font=%s><color=%s>%s</color></font>" % (fnt, col, text), 818, y)
			y = y + 18

	# ------------------------------------------------------------ the result
	def drawOver(self):
		G = self.G
		self.title(u"EMBERFALL")
		self.label("EfOverTitle", u"<font=4b><color=%s>Game over</color></font>" % GOLD, self.X_CENTER, 214, CvUtil.FONT_CENTER_JUSTIFY, FontTypes.TITLE_FONT)
		self.label("EfOverScore", u"<font=4>Final score: You %d, %s %d</font>" % (G.bank[0], self.opName, G.bank[1]), self.X_CENTER, 270, CvUtil.FONT_CENTER_JUSTIFY, FontTypes.TITLE_FONT)
		yAgain = 400
		if self.resultText and len(self.resultText) > 80:
			# the Master's words are long: they wrap in a box
			self.mtext("EfOverLong", u"<font=3>%s</font>" % self.resultText, 262, 304, 500, 150)
			yAgain = 462
		elif self.resultText:
			self.label("EfOverText", u"<font=3>%s</font>" % self.resultText, self.X_CENTER, 322, CvUtil.FONT_CENTER_JUSTIFY)
		self.button("EfAgain", u"<font=4><color=130,255,130,255>RETURN TO LOBBY</color></font>", self.X_CENTER, yAgain, CvUtil.FONT_CENTER_JUSTIFY)
		self.drawTurnLog()

	# ------------------------------------------------------------ input
	def setWager(self, w):
		m = self.maxWager()
		if w > m:
			w = m
		if w < 0:
			w = 0
		self.wager = w

	def handleInput(self, inputClass):
		self.dbgI = self.dbgI + 1
		try:
			self.tick()
		except:
			try:
				FfhLite.logError("emberfall tick")
			except:
				pass
		if inputClass.getNotifyCode() != NotifyCode.NOTIFY_CLICKED:
			return 0
		szName = inputClass.getFunctionName()
		(base, num) = split_name(szName, inputClass.getID())
		try:
			return self.click(base, num)
		except:
			try:
				FfhLite.logError("emberfall click " + szName)
			except:
				pass
			return 1

	def click(self, name, ident):
		if name == self.EXIT_NAME:
			self.snd("CLICK")
			if self.mode == "deck":
				# back to the lobby without keeping the unsaved deck (upgrades already confirmed are kept)
				self.work = []
				self.deckNote = u""
				self.upMode = False
				self.pend = None
				self.mode = "lobby"
				self.load()
				self.redraw()
				return 1
			if self.mode == "over":
				self.G = None
				self.mode = "lobby"
			self.getScreen().hideScreen()
			return 1
		if name != "" and name[0:2] == "Ef":
			self.snd("CLICK")
		if self.mode == "lobby":
			return self.clickLobby(name, ident)
		if self.mode == "deck":
			return self.clickDeck(name, ident)
		if self.mode == "table":
			if name == "EfDraw":
				self.humanDraw()
			elif name == "EfBank":
				self.humanBank()
			elif name == "EfConcede":
				self.concede()
				self.redraw()
			return 1
		if self.mode == "over":
			if name == "EfAgain":
				self.G = None
				self.mode = "lobby"
				self.note = u""
				self.load()
				self.redraw()
			return 1
		return 0

	def clickLobby(self, name, ident):
		rows = self.info['rows']
		if name == "EfRow":
			i = self.page * self.ROWS_PER_PAGE + ident
			if i >= 0 and i < len(rows):
				self.sel = i
				self.note = u""
				self.clampWager(True)
				self.redraw()
			return 1
		if name == "EfPagePrev":
			if self.page > 0:
				self.page = self.page - 1
			self.redraw()
			return 1
		if name == "EfPageNext":
			self.page = self.page + 1
			self.redraw()
			return 1
		if name == "EfSlide":
			m = self.maxWager()
			if m > 0 and ident >= 0:
				self.setWager(((ident + 1) * m + 19) // 20)
			self.redraw()
			return 1
		if name == "EfWMinus":
			self.setWager(self.wager - ident)
			self.redraw()
			return 1
		if name == "EfWPlus":
			self.setWager(self.wager + ident)
			self.redraw()
			return 1
		if name == "EfWFun":
			self.wager = 0
			self.redraw()
			return 1
		if name == "EfWMax":
			self.wager = self.maxWager()
			self.redraw()
			return 1
		if name == "EfBuild":
			self.work = list(FfhLite.emberDeck(gc.getGame().getActivePlayer()))
			self.deckNote = u""
			self.upMode = False
			self.pend = None
			self.loadUpgrades()
			self.mode = "deck"
			self.redraw()
			return 1
		if name == "EfStart":
			self.startGame()
			self.redraw()
			return 1
		return 0

	def randomDeck(self):
		"A new random deck every call (never the same as the one on screen)."
		prev = {}
		for c in self.work:
			prev[c] = 1
		deck = EF.random_deck(_deckRng)
		for i in range(5):
			same = True
			for c in deck:
				if c not in prev:
					same = False
					break
			if not same:
				break
			deck = EF.random_deck(_deckRng)
		return list(deck)

	def pickUpgrade(self, c):
		"In upgrade mode, a click on a card chooses it for the upgrade (to be confirmed)."
		v = c[1]
		if v < 6:
			self.deckNote = u"Only a 6 to 10 can be upgraded."
			return
		if v == 6:
			if c in self.upg['up6']:
				self.deckNote = u"That card is already upgraded."
			elif self.upg['ready6'] <= 0:
				self.deckNote = u"A 6 needs an upgrade from a wonder."
			else:
				self.pend = c
				self.deckNote = u""
		else:
			if c in self.upg['up7']:
				self.deckNote = u"That card is already upgraded."
			elif self.upg['ready7'] <= 0:
				self.deckNote = u"A 7 to 10 needs an upgrade from a village or building."
			else:
				self.pend = c
				self.deckNote = u""

	def clickDeck(self, name, ident):
		if name in ("EfCardMe", "EfCardMd"):
			mc = EF.MASTER_CARD
			if self.upMode:
				self.deckNote = u"The Master's Ember cannot be upgraded."
			elif self.info.get('card', 0) > 0:
				if mc in self.work:
					self.work.remove(mc)
				else:
					self.work.append(mc)
				self.deckNote = u""
			self.redraw()
			return 1
		if name in ("EfCardOn", "EfCardOff", "EfCardPl", "EfCardPd", "EfCardLk", "EfCardLd"):
			s = ident // 10
			v = ident % 10 + 1
			c = (s, v)
			if self.upMode and s >= 0 and s < 6:
				self.pickUpgrade(c)
				self.redraw()
				return 1
			if s >= 0 and s < 6:
				if c in self.work:
					self.work.remove(c)
					self.deckNote = u""
				else:
					self.work.append(c)
					self.deckNote = u""
			self.redraw()
			return 1
		if name == "EfDeckDefault":
			self.work = list(EF.default_deck())
			self.deckNote = u""
			self.redraw()
			return 1
		if name == "EfDeckRandom":
			self.work = self.randomDeck()
			self.deckNote = u""
			self.redraw()
			return 1
		if name == "EfDeckClear":
			self.work = []
			self.deckNote = u""
			self.redraw()
			return 1
		if name == "EfUpgrade":
			self.upMode = True
			self.pend = None
			self.deckNote = u""
			self.redraw()
			return 1
		if name == "EfUpNo":
			self.upMode = False
			self.pend = None
			self.redraw()
			return 1
		if name == "EfUpYes":
			c = self.pend
			self.pend = None
			self.upMode = False
			if c is not None:
				# 9.7: sent to every player's game; the note comes back through FfhLite.netApply
				FfhLite.netSend(FfhLite.NET_EMBER_UPGRADE, int(c[0]) * 32 + int(c[1]))
			else:
				self.deckNote = u"That upgrade could not be used."
				self.redraw()
			return 1
		if name == "EfDeckSave":
			if len(self.work) != EF.DECK:
				self.deckNote = u"A deck needs exactly 45 cards (%d now)." % len(self.work)
				self.redraw()
				return 1
			FfhLite.netSendDeck(self.work)    # 9.7: sent to every player's game; "Deck saved." comes back through FfhLite.netApply
			return 1
		return 0

	def update(self, fDelta):
		self.dbgU = self.dbgU + 1
		try:
			self.advanceClock(fDelta)
		except:
			pass
		try:
			self.tick()
		except:
			try:
				FfhLite.logError("emberfall update")
			except:
				pass
		return
