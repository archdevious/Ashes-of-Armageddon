## CvRitualAdvisor.py - the "Ritual Advisor" screen for Ashes of Armageddon.
## Modeled on the stock advisor screens (see CvCorporationScreen.py).
## Lists every ritual with its price, what it needs and what it does, in two
## columns, and lets the player buy one with banked mana.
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

# globals
gc = CyGlobalContext()
ArtFileMgr = CyArtFileMgr()
localText = CyTranslator()

# Screen id used to route clicks back to this screen (see CvScreensInterface.py).
# The stock screens use 0-29, the main interface 99, pedia pages 200+.
RITUAL_ADVISOR_ID = 30

class CvRitualAdvisor:
	"Ritual Advisor Screen"

	def __init__(self):
		self.SCREEN_NAME = "RitualAdvisor"
		self.EXIT_NAME = "RitualExitButton"
		self.BUY_NAME = "RitualBuy"
		self.MANA_LINK = "RitualToMana"
		self.PROPHECY_LINK = "RitualToProphecy"

		self.W_SCREEN = 1024
		self.H_SCREEN = 768
		self.X_CENTER = 512
		self.Z_TEXT = -6.3

		self.X_EXIT = 994
		self.Y_EXIT = 726

		# two columns of rows
		self.PER_COLUMN = 6
		self.X_COL = (22, 524)
		self.W_ROW = 478
		self.H_ROW = 78
		self.Y_ROW_START = 134
		self.DY_ROW = 82
		self.DESC_CHARS = 62

		self.szStatus = u""

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, RITUAL_ADVISOR_ID)

	def rowPos(self, i):
		"Top-left corner of ritual number i."
		col = i // self.PER_COLUMN
		row = i % self.PER_COLUMN
		return (self.X_COL[col], self.Y_ROW_START + row * self.DY_ROW)

	def wrap(self, text):
		"Split a description into at most two lines."
		n = self.DESC_CHARS
		if len(text) <= n:
			return [text, u""]
		words = text.split(" ")
		a = u""
		i = 0
		while i < len(words) and len(a) + len(words[i]) + 1 <= n:
			if a == u"":
				a = words[i]
			else:
				a = a + u" " + words[i]
			i = i + 1
		b = u" ".join(words[i:])
		return [a, b]

	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return

		screen.setRenderInterfaceOnly(True)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)

		# Background, top and bottom bars (same look as the other advisors)
		screen.setDimensions(screen.centerX(0), screen.centerY(0), self.W_SCREEN, self.H_SCREEN)
		screen.addDDSGFC("RitualBackground", ArtFileMgr.getInterfaceArtInfo("MAINMENU_SLIDESHOW_LOAD").getPath(), 0, 0, self.W_SCREEN, self.H_SCREEN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.addPanel("RitualTopPanel", u"", u"", True, False, 0, 0, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_TOPBAR)
		screen.addPanel("RitualBottomPanel", u"", u"", True, False, 0, 713, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_BOTTOMBAR)
		screen.showWindowBackground(False)

		# One framed row per ritual
		for i in range(len(FfhLite.RITUALS)):
			(x, y) = self.rowPos(i)
			screen.addPanel("RitualRowPanel%d" % i, u"", u"", False, False, x, y, self.W_ROW, self.H_ROW, PanelStyles.PANEL_STYLE_MAIN)

		self.szStatus = u""
		self.drawContents()

	def drawContents(self):
		screen = self.getScreen()
		iPlayer = gc.getGame().getActivePlayer()
		info = FfhLite.ritualInfo(iPlayer)

		# Title
		screen.setLabel("RitualHeader", "Background", u"<font=4b>RITUAL ADVISOR</font>", CvUtil.FONT_CENTER_JUSTIFY, self.X_CENTER, 8, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

		# Link across to the Mana Advisor
		screen.setText(self.MANA_LINK, "Background", u"<font=3><color=240,200,120,255>MANA ADVISOR</color></font>", CvUtil.FONT_LEFT_JUSTIFY, 22, 16, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)
		screen.setText(self.PROPHECY_LINK, "Background", u"<font=3><color=240,200,120,255>PROPHECY ADVISOR</color></font>", CvUtil.FONT_LEFT_JUSTIFY, 172, 16, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)

		# Summary line
		szSummary = u"<font=3>Mana: %d (+%d per turn)      Rituals cast: %d (every cast adds %d to every price)      Armageddon counter: %d</font>" % (info['mana'], info['income'], info['cast'], info['step'], info['arm'])
		screen.setLabel("RitualSummary", "Background", szSummary, CvUtil.FONT_CENTER_JUSTIFY, self.X_CENTER, 78, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

		# Result of the last purchase
		szStatus = self.szStatus
		if not szStatus:
			szStatus = u"Choose a ritual to spend your mana on."
		screen.setLabel("RitualStatus", "Background", u"<font=3>" + szStatus + u"</font>", CvUtil.FONT_CENTER_JUSTIFY, self.X_CENTER, 112, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

		# Ritual rows
		for i in range(len(info['rows'])):
			r = info['rows'][i]
			(x, y) = self.rowPos(i)
			lines = self.wrap(r['desc'])

			screen.setLabel("RitualName%d" % i, "Background", u"<font=4>" + r['name'] + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, x + 16, y + 4, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.setLabel("RitualCost%d" % i, "Background", u"<font=3>Price: %d mana</font>" % r['cost'], CvUtil.FONT_RIGHT_JUSTIFY, x + self.W_ROW - 16, y + 6, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.setLabel("RitualDesc%d" % i, "Background", u"<font=2>" + lines[0] + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, x + 16, y + 27, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.setLabel("RitualDescB%d" % i, "Background", u"<font=2>" + lines[1] + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, x + 16, y + 42, self.Z_TEXT, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

			if r['state'] == 'ok':
				szBuy = u"<font=4><color=130,255,130,255>BUY</color></font>"
			elif r['state'] == 'poor':
				szBuy = u"<font=3><color=170,170,170,255>Not enough mana</color></font>"
			elif r['state'] == 'unmet':
				szBuy = u"<font=3><color=170,170,170,255>" + r['unmet'] + u"</color></font>"
			elif r['state'] == 'wait':
				szBuy = u"<font=3><color=240,200,120,255>Ready in %d turns</color></font>" % r['wait']
			else:
				szBuy = u"<font=3><color=200,130,130,255>Requires: %s</color></font>" % r['tech']
			screen.setText(self.BUY_NAME + str(i), "Background", szBuy, CvUtil.FONT_RIGHT_JUSTIFY, x + self.W_ROW - 16, y + 54, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, i, -1)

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

		if szName == self.MANA_LINK:
			self.getScreen().hideScreen()
			try:
				import CvScreensInterface
				CvScreensInterface.showManaAdvisor()
			except:
				pass
			return 1

		if szName == self.PROPHECY_LINK:
			self.getScreen().hideScreen()
			try:
				import CvScreensInterface
				CvScreensInterface.showProphecyAdvisor()
			except:
				pass
			return 1

		if szName == self.BUY_NAME:
			i = inputClass.getID()
			if i >= 0 and i < len(FfhLite.RITUALS):
				# 9.7: sent to every player's game; the result line comes back through FfhLite.netApply
				FfhLite.netSend(FfhLite.NET_RITUAL, i)
			return 1

		return 0

	def update(self, fDelta):
		return
