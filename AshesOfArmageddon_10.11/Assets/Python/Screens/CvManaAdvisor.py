## CvManaAdvisor.py - the "Mana Advisor" screen for Ashes of Armageddon.
## Modeled on CvRitualAdvisor.py. Lists every source of mana the player has right
## now: one row per city, the mana nodes in the player's borders, and one-time sources.
from CvPythonExtensions import *
import CvUtil
import CvScreenEnums

# FfhLite is loaded lazily: importing it here would loop back into the game's
# startup imports and break the main screen.
class _LazyFfhLite:
	def __getattr__(self, name):
		import FfhLite as _m
		return getattr(_m, name)
FfhLite = _LazyFfhLite()

gc = CyGlobalContext()
ArtFileMgr = CyArtFileMgr()
localText = CyTranslator()

# Screen id used to route clicks back to this screen (see CvScreensInterface.py).
# The Ritual Advisor uses 30.
MANA_ADVISOR_ID = 31

class CvManaAdvisor:
	"Mana Advisor Screen"

	def __init__(self):
		self.SCREEN_NAME = "ManaAdvisor"
		self.EXIT_NAME = "ManaExitButton"
		self.RITUAL_LINK = "ManaToRitual"
		self.PROPHECY_LINK = "ManaToProphecy"
		self.PREV_NAME = "ManaPrev"
		self.NEXT_NAME = "ManaNext"

		self.W_SCREEN = 1024
		self.H_SCREEN = 768
		self.X_CENTER = 512
		self.Z_TEXT = -6.3

		self.X_EXIT = 994
		self.Y_EXIT = 726

		# city table: one row per city, columns are right-aligned numbers
		self.ROWS_PER_PAGE = 16
		self.Y_HEAD = 138
		self.Y_FIRST = 166
		self.DY = 24
		self.X_TABLE = 22
		self.W_TABLE = 724
		self.X_NAME = 34
		self.COLS = (("base", u"City", 310), ("pop", u"Pop", 380), ("buildings", u"Buildings", 480),
		             ("wonders", u"Wonders", 568), ("faith", u"Faith", 644), ("total", u"TOTAL", 736))

		# right-hand panel
		self.X_SIDE = 770
		self.NODE_LINES = 9

		self.page = 0

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, MANA_ADVISOR_ID)

	def label(self, name, text, x, y, just=None, font=2):
		screen = self.getScreen()
		if just is None:
			just = CvUtil.FONT_LEFT_JUSTIFY
		if text == u"":
			screen.setLabel(name, "Background", u"", just, x, y, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		else:
			screen.setLabel(name, "Background", u"<font=%d>%s</font>" % (font, text), just, x, y, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return

		screen.setRenderInterfaceOnly(True)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)

		screen.setDimensions(screen.centerX(0), screen.centerY(0), self.W_SCREEN, self.H_SCREEN)
		screen.addDDSGFC("ManaBackground", ArtFileMgr.getInterfaceArtInfo("MAINMENU_SLIDESHOW_LOAD").getPath(), 0, 0, self.W_SCREEN, self.H_SCREEN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.addPanel("ManaTopPanel", u"", u"", True, False, 0, 0, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_TOPBAR)
		screen.addPanel("ManaBottomPanel", u"", u"", True, False, 0, 713, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_BOTTOMBAR)
		screen.showWindowBackground(False)

		# frames for the city table and the side panel
		screen.addPanel("ManaTablePanel", u"", u"", False, False, self.X_TABLE, self.Y_HEAD - 8, self.W_TABLE, 8 + 26 + self.ROWS_PER_PAGE * self.DY + 12, PanelStyles.PANEL_STYLE_MAIN)
		screen.addPanel("ManaSidePanel", u"", u"", False, False, self.X_SIDE - 14, self.Y_HEAD - 8, 252, 8 + 26 + self.ROWS_PER_PAGE * self.DY + 12, PanelStyles.PANEL_STYLE_MAIN)

		self.page = 0
		self.drawContents()

	def drawContents(self):
		screen = self.getScreen()
		iPlayer = gc.getGame().getActivePlayer()
		info = FfhLite.manaInfo(iPlayer)

		# Title, link to the other advisor, summary
		screen.setLabel("ManaHeader", "Background", u"<font=4b>MANA ADVISOR</font>", CvUtil.FONT_CENTER_JUSTIFY, self.X_CENTER, 8, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.setText(self.RITUAL_LINK, "Background", u"<font=3><color=240,200,120,255>RITUAL ADVISOR</color></font>", CvUtil.FONT_LEFT_JUSTIFY, 22, 16, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)
		if FfhLite.hasProphecyAdvisor(iPlayer) or not FfhLite.isUnbowed():
			screen.setText(self.PROPHECY_LINK, "Background", u"<font=3><color=240,200,120,255>PROPHECY ADVISOR</color></font>", CvUtil.FONT_LEFT_JUSTIFY, 186, 16, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)
		szSummary = u"Banked mana: %d      Income: +%d per turn   (Cities +%d, Sources +%d)" % (info['mana'], info['income'], info['cityTotal'], info['nodeTotal'])
		self.label("ManaSummary", szSummary, self.X_CENTER, 78, CvUtil.FONT_CENTER_JUSTIFY, 3)
		self.label("ManaSub", u"Every source of mana you have right now. Mana is spent on rituals in the Ritual Advisor.", self.X_CENTER, 108, CvUtil.FONT_CENTER_JUSTIFY, 2)
		# 10.4: Ley Concord pays crowns at the start of your turn; show the total here while the civic is active
		szConcord = u""
		if FfhLite.hasCivic(iPlayer, FfhLite.DEVO_CONCORD):
			iWells = 0
			for n in info['nodes']:
				if n['well']:
					iWells = iWells + 1
			szConcord = u"Ley Concord: +%d crowns a turn (%d Ley Wells x %d)" % (iWells * FfhLite.CONCORD_CROWNS, iWells, FfhLite.CONCORD_CROWNS)
		self.label("ManaConcord", szConcord, self.X_CENTER, 124, CvUtil.FONT_CENTER_JUSTIFY, 2)

		# City table
		self.label("ManaHeadCity", u"CITY", self.X_NAME, self.Y_HEAD, None, 2)
		for (key, title, x) in self.COLS:
			self.label("ManaHead_" + key, u"<color=240,200,120,255>%s</color>" % title, x, self.Y_HEAD, CvUtil.FONT_RIGHT_JUSTIFY, 2)

		cities = info['cities']
		pages = max(1, (len(cities) + self.ROWS_PER_PAGE - 1) // self.ROWS_PER_PAGE)
		if self.page >= pages:
			self.page = pages - 1
		if self.page < 0:
			self.page = 0
		first = self.page * self.ROWS_PER_PAGE
		for r in range(self.ROWS_PER_PAGE):
			y = self.Y_FIRST + r * self.DY
			i = first + r
			if i < len(cities):
				c = cities[i]
				c['buildings'] = c['lore'] + c['college'] + c['tower'] + c['temples'] + c['altar'] + c['circle']
				name = c['name']
				if len(name) > 17:
					name = name[:16] + u"."
				self.label("ManaRowName%d" % r, u"%s (%d)" % (name, c['size']), self.X_NAME, y, None, 2)
				for (key, title, x) in self.COLS:
					v = c[key]
					if key == "base":
						txt = u"%d" % v
					elif v == 0:
						txt = u"<color=130,130,130,255>-</color>"
					elif key == "total":
						txt = u"<color=130,255,130,255>%d</color>" % v
					else:
						txt = u"%d" % v
					self.label("ManaRow%d_%s" % (r, key), txt, x, y, CvUtil.FONT_RIGHT_JUSTIFY, 2)
			else:
				self.label("ManaRowName%d" % r, u"", self.X_NAME, y, None, 2)
				for (key, title, x) in self.COLS:
					self.label("ManaRow%d_%s" % (r, key), u"", x, y, CvUtil.FONT_RIGHT_JUSTIFY, 2)
		if not cities:
			self.label("ManaRowName0", u"You have no cities yet.", self.X_NAME, self.Y_FIRST, None, 2)

		# Page links
		yPage = self.Y_FIRST + self.ROWS_PER_PAGE * self.DY + 2
		if pages > 1:
			if self.page > 0:
				screen.setText(self.PREV_NAME, "Background", u"<font=3><color=240,200,120,255>PREVIOUS</color></font>", CvUtil.FONT_LEFT_JUSTIFY, self.X_NAME, yPage, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)
			else:
				screen.setLabel(self.PREV_NAME, "Background", u"", CvUtil.FONT_LEFT_JUSTIFY, self.X_NAME, yPage, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
			self.label("ManaPageNo", u"Page %d of %d" % (self.page + 1, pages), 384, yPage, CvUtil.FONT_CENTER_JUSTIFY, 3)
			if self.page < pages - 1:
				screen.setText(self.NEXT_NAME, "Background", u"<font=3><color=240,200,120,255>NEXT</color></font>", CvUtil.FONT_RIGHT_JUSTIFY, self.X_TABLE + self.W_TABLE - 16, yPage, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)
			else:
				screen.setLabel(self.NEXT_NAME, "Background", u"", CvUtil.FONT_RIGHT_JUSTIFY, self.X_TABLE + self.W_TABLE - 16, yPage, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		else:
			self.label("ManaPageNo", u"", 384, yPage, CvUtil.FONT_CENTER_JUSTIFY, 3)
			screen.setLabel(self.PREV_NAME, "Background", u"", CvUtil.FONT_LEFT_JUSTIFY, self.X_NAME, yPage, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.setLabel(self.NEXT_NAME, "Background", u"", CvUtil.FONT_RIGHT_JUSTIFY, self.X_TABLE + self.W_TABLE - 16, yPage, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

		# Legend under the table
		self.label("ManaLegend1", u"The number after each city is its size.  City = 1 per city.  Pop = 1 per 4 citizens.  Buildings = +1 each from Lorehalls, Mage Colleges,", self.X_TABLE + 4, 598 + 40, None, 2)
		self.label("ManaLegend2", u"Starwatch Towers, Great Temples, Altars, Binding Circles (+2 per well).  Wonders = +2 each (Standing Oath 4).  Faith = +1 with a religion.", self.X_TABLE + 4, 598 + 58, None, 2)

		# Side panel: mana nodes
		x = self.X_SIDE
		self.label("ManaSideNodes", u"<color=240,200,120,255>MANA SOURCES</color>", x, self.Y_HEAD, None, 3)
		nodes = info['nodes']
		if nodes:
			self.label("ManaNodeCount", u"In your borders: %d  (+%d)" % (len(nodes), info['nodeTotal']), x, self.Y_HEAD + 28, None, 2)
		else:
			self.label("ManaNodeCount", u"None in your borders yet.", x, self.Y_HEAD + 28, None, 2)
		for i in range(self.NODE_LINES):
			y = self.Y_HEAD + 52 + i * 20
			if i < len(nodes):
				n = nodes[i]
				txt = u"%s (%d,%d)  +%d" % (n['name'], n['x'], n['y'], n['mana'])
				if i == self.NODE_LINES - 1 and len(nodes) > self.NODE_LINES:
					txt = u"...and %d more" % (len(nodes) - self.NODE_LINES + 1)
				self.label("ManaNode%d" % i, txt, x, y, None, 2)
			else:
				self.label("ManaNode%d" % i, u"", x, y, None, 2)
		self.label("ManaNodeOther", u"Found, but not yours: %d" % info['other'], x, self.Y_HEAD + 52 + self.NODE_LINES * 20 + 4, None, 2)
		# 10.11: which sources your casters can learn, and if not, why
		yJ = self.Y_HEAD + 52 + self.NODE_LINES * 20 + 34
		self.label("ManaJoinHead", u"<color=240,200,120,255>JOINED TO YOUR CAPITAL</color>", x, yJ, None, 3)
		try:
			rows = FfhLite.sourceStatus(iPlayer)
		except:
			rows = []
		for k in range(5):
			txt = u""
			if k < len(rows):
				(name, ok, why) = rows[k]
				short = name.split(" ")[0]
				if ok:
					txt = u"<color=130,255,130,255>%s: joined</color>" % short
				else:
					txt = u"%s: <color=200,200,200,255>%s</color>" % (short, why)
			self.label("ManaJoin%d" % k, txt, x, yJ + 26 + k * 18, None, 1)

		# Exit
		szExit = u"<font=4>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>"
		screen.setText(self.EXIT_NAME, "Background", szExit, CvUtil.FONT_RIGHT_JUSTIFY, self.X_EXIT, self.Y_EXIT, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)

	# Will handle the input for this screen...
	def handleInput(self, inputClass):
		if inputClass.getNotifyCode() != NotifyCode.NOTIFY_CLICKED:
			return 0

		szName = inputClass.getFunctionName()

		if szName == self.EXIT_NAME:
			self.getScreen().hideScreen()
			return 1

		if szName == self.PROPHECY_LINK:
			self.getScreen().hideScreen()
			try:
				import CvScreensInterface
				CvScreensInterface.showProphecyAdvisor()
			except:
				pass
			return 1

		if szName == self.RITUAL_LINK:
			self.getScreen().hideScreen()
			try:
				import CvScreensInterface
				CvScreensInterface.showRitualAdvisor()
			except:
				pass
			return 1

		if szName == self.PREV_NAME:
			self.page = self.page - 1
			self.drawContents()
			return 1

		if szName == self.NEXT_NAME:
			self.page = self.page + 1
			self.drawContents()
			return 1

		return 0

	def update(self, fDelta):
		return
