## CvProphecyAdvisor_1.py - the "Prophecy Advisor" screen for Ashes of Armageddon.
## Two columns, the Blessed Path and the Path of Armageddon, each listing the steps toward its
## victory, revealed one at a time. The Final Rite is cast from the bar at the bottom.
## Same look as the Ritual and Mana Advisors.
from CvPythonExtensions import *
import CvUtil
import CvScreenEnums

# FfhLite is loaded lazily: importing it here would loop back into the game's startup imports.
class _LazyFfhLite:
	def __getattr__(self, name):
		import FfhLite as _m
		return getattr(_m, name)
FfhLite = _LazyFfhLite()

gc = CyGlobalContext()
ArtFileMgr = CyArtFileMgr()
localText = CyTranslator()

# Screen id used to route clicks back to this screen (Ritual Advisor 30, Mana Advisor 31).
PROPHECY_ADVISOR_ID = 32

def uni(text):
	if isinstance(text, str) and hasattr(text, "decode"):
		return text.decode("utf-8", "replace")
	return text

class CvProphecyAdvisor:
	"Prophecy Advisor Screen"

	def __init__(self):
		self.SCREEN_NAME = "ProphecyAdvisor"
		self.EXIT_NAME = "ProphecyExitButton"
		self.CAST_NAME = "ProphecyCast"
		self.RITUAL_LINK = "ProphecyToRitual"
		self.MANA_LINK = "ProphecyToMana"

		self.W_SCREEN = 1024
		self.H_SCREEN = 768
		self.X_CENTER = 512
		self.Z_TEXT = -6.3
		self.X_EXIT = 994
		self.Y_EXIT = 726

		self.X_COL = {'good': 22, 'evil': 514}
		self.W_COL = 488
		self.Y_COL = 128
		self.H_COL = 500
		self.Y_STEPS = 200
		self.DY_STEP = 30
		self.NOTE_CHARS = 60

		self.szStatus = u""

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, PROPHECY_ADVISOR_ID)

	def wrap(self, text):
		"Split a note into at most two lines."
		n = self.NOTE_CHARS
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
		return [a, u" ".join(words[i:])]

	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return
		screen.setRenderInterfaceOnly(True)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)

		screen.setDimensions(screen.centerX(0), screen.centerY(0), self.W_SCREEN, self.H_SCREEN)
		screen.addDDSGFC("ProphecyBackground", ArtFileMgr.getInterfaceArtInfo("MAINMENU_SLIDESHOW_LOAD").getPath(), 0, 0, self.W_SCREEN, self.H_SCREEN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.addPanel("ProphecyTopPanel", u"", u"", True, False, 0, 0, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_TOPBAR)
		screen.addPanel("ProphecyBottomPanel", u"", u"", True, False, 0, 713, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_BOTTOMBAR)
		screen.showWindowBackground(False)

		for side in ('good', 'evil'):
			x = self.X_COL[side]
			screen.addPanel("ProphecyCol" + side, u"", u"", False, False, x, self.Y_COL, self.W_COL, self.H_COL, PanelStyles.PANEL_STYLE_MAIN)
			try:
				if side == 'good':
					art = gc.getUnitInfo(gc.getInfoTypeForString("UNIT_EMBER_PRELATE")).getButton()
				else:
					art = gc.getUnitInfo(gc.getInfoTypeForString("UNIT_DREAD_MARSHAL")).getButton()
				screen.addDDSGFC("ProphecyIcon" + side, art, x + 12, self.Y_COL + 10, 44, 44, WidgetTypes.WIDGET_GENERAL, -1, -1)
			except:
				pass
		screen.addPanel("ProphecyFinalPanel", u"", u"", False, False, 22, 640, 980, 64, PanelStyles.PANEL_STYLE_MAIN)

		self.szStatus = u""
		self.drawContents()

	def label(self, name, text, x, y, justify=CvUtil.FONT_LEFT_JUSTIFY, font=FontTypes.GAME_FONT):
		self.getScreen().setLabel(name, "Background", uni(text), justify, x, y, self.Z_TEXT, font, WidgetTypes.WIDGET_GENERAL, -1, -1)

	def drawColumn(self, side, path):
		x = self.X_COL[side]
		if side == 'good':
			color = u"215,225,240"
		else:
			color = u"235,120,100"
		self.label("ProphecyTitle" + side, u"<font=3b><color=%s,255>%s</color></font>" % (color, path['title']), x + 66, self.Y_COL + 12, font=FontTypes.TITLE_FONT)
		self.label("ProphecyHero" + side, u"<font=2><color=150,150,150,255>%s</color></font>" % path['hero'], x + 66, self.Y_COL + 34)

		y = self.Y_STEPS
		i = 0
		for (text, state, extra) in path['steps']:
			if state == 'done':
				num = u"<color=130,230,130,255>%d.</color>" % (i + 1)
				body = u"<color=170,170,170,255>%s</color>" % text
				ex = u"<color=130,230,130,255>%s</color>" % extra
			else:
				num = u"<color=240,200,120,255>%d.</color>" % (i + 1)
				body = u"<color=240,240,230,255>%s</color>" % text
				ex = u"<color=240,200,120,255>%s</color>" % extra
			self.label("ProphecyStep%s%d" % (side, i), u"<font=3>%s  %s</font>" % (num, body), x + 18, y)
			if extra:
				self.label("ProphecyStepX%s%d" % (side, i), u"<font=3>%s</font>" % ex, x + self.W_COL - 16, y, CvUtil.FONT_RIGHT_JUSTIFY)
			y = y + self.DY_STEP
			i = i + 1

		if path['wells']:
			grey = u"150,150,150,255"
			self.label("ProphecyWH1" + side, u"<font=2><color=%s>Source</color></font>" % grey, x + 38, y)
			self.label("ProphecyWH2" + side, u"<font=2><color=%s>Ley Well</color></font>" % grey, x + 280, y)
			self.label("ProphecyWH3" + side, u"<font=2><color=%s>Visited</color></font>" % grey, x + 390, y)
			y = y + 20
			j = 0
			for (name, well, visited) in path['wells']:
				if well == 'yours':
					w = u"<color=130,230,130,255>Yes</color>"
				elif well == 'another':
					w = u"<color=240,200,120,255>Another's</color>"
				else:
					w = u"<color=150,150,150,255>No</color>"
				if visited:
					v = u"<color=130,230,130,255>Yes</color>"
				else:
					v = u"<color=150,150,150,255>-</color>"
				self.label("ProphecyWN%s%d" % (side, j), u"<font=2>%s</font>" % name, x + 38, y)
				self.label("ProphecyWW%s%d" % (side, j), u"<font=2>%s</font>" % w, x + 280, y)
				self.label("ProphecyWV%s%d" % (side, j), u"<font=2>%s</font>" % v, x + 390, y)
				y = y + 22
				j = j + 1
			y = y + 6

		lines = self.wrap(path['note'])
		self.label("ProphecyNoteA" + side, u"<font=2><color=180,170,150,255>%s</color></font>" % lines[0], x + 38, y + 4)
		self.label("ProphecyNoteB" + side, u"<font=2><color=180,170,150,255>%s</color></font>" % lines[1], x + 38, y + 21)

	def drawContents(self):
		screen = self.getScreen()
		iPlayer = gc.getGame().getActivePlayer()
		info = FfhLite.prophecyInfo(iPlayer)

		self.label("ProphecyHeader", u"<font=4b>PROPHECY ADVISOR</font>", self.X_CENTER, 8, CvUtil.FONT_CENTER_JUSTIFY, FontTypes.TITLE_FONT)
		screen.setText(self.RITUAL_LINK, "Background", u"<font=3><color=240,200,120,255>RITUAL ADVISOR</color></font>", CvUtil.FONT_LEFT_JUSTIFY, 22, 16, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)
		screen.setText(self.MANA_LINK, "Background", u"<font=3><color=240,200,120,255>MANA ADVISOR</color></font>", CvUtil.FONT_LEFT_JUSTIFY, 186, 16, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)

		self.label("ProphecySummary", u"<font=3>Armageddon counter: %d      Mana: %d (+%d per turn)      Game speed: %s</font>" % (info['arm'], info['mana'], info['income'], info['speed']), self.X_CENTER, 78, CvUtil.FONT_CENTER_JUSTIFY)
		sub = self.szStatus
		if not sub:
			sub = u"Two paths lead to the end of the age. Follow one to its last step, then cast the Final Rite."
		self.label("ProphecySub", u"<font=3><color=200,190,170,255>%s</color></font>" % sub, self.X_CENTER, 104, CvUtil.FONT_CENTER_JUSTIFY)

		self.drawColumn('good', info['good'])
		self.drawColumn('evil', info['evil'])

		# The Final Rite
		f = info['final']
		self.label("ProphecyFinalTitle", u"<font=3b><color=240,200,120,255>THE FINAL RITE</color></font>", 40, 648, font=FontTypes.TITLE_FONT)
		self.label("ProphecyFinalDesc", u"<font=2>Completing either path lets your hero cast the Final Rite on The Wound, which ends the game in a Blessed or an Armageddon victory.</font>", 40, 676)
		self.label("ProphecyFinalPrice", u"<font=3>Price: %d mana</font>" % f['price'], 700, 650)
		if f['outcome'] == 'blessed':
			why = u"The Blessed Path is complete."
		elif f['outcome'] == 'armageddon':
			why = u"The Path of Armageddon is complete."
		else:
			why = u"Finish either path to cast it."
		if f['state'] == 'ok':
			szCast = u"<font=4><color=130,255,130,255>CAST</color></font>"
			szWhy = u"<font=3><color=130,230,130,255>%s</color></font>" % why
		elif f['state'] == 'away':
			szCast = u"<font=4><color=110,110,110,255>CAST</color></font>"
			hero = u"The Ember Prelate"
			if f['outcome'] == 'armageddon':
				hero = u"The Dread Marshal"
			szWhy = u"<font=3><color=240,200,120,255>%s %s must stand on The Wound.</color></font>" % (why, hero)
		elif f['state'] == 'poor':
			szCast = u"<font=4><color=110,110,110,255>CAST</color></font>"
			szWhy = u"<font=3><color=240,200,120,255>%s Not enough mana.</color></font>" % why
		else:
			szCast = u"<font=4><color=110,110,110,255>CAST</color></font>"
			szWhy = u"<font=3><color=150,150,150,255>%s</color></font>" % why
		screen.setText(self.CAST_NAME, "Background", szCast, CvUtil.FONT_RIGHT_JUSTIFY, 986, 646, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)
		self.label("ProphecyFinalWhy", szWhy, 986, 676, CvUtil.FONT_RIGHT_JUSTIFY)

		szExit = u"<font=4>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>"
		screen.setText(self.EXIT_NAME, "Background", szExit, CvUtil.FONT_RIGHT_JUSTIFY, self.X_EXIT, self.Y_EXIT, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)

	def handleInput(self, inputClass):
		if inputClass.getNotifyCode() != NotifyCode.NOTIFY_CLICKED:
			return 0
		szName = inputClass.getFunctionName()
		if szName == self.EXIT_NAME:
			self.getScreen().hideScreen()
			return 1
		if szName == self.RITUAL_LINK or szName == self.MANA_LINK:
			self.getScreen().hideScreen()
			try:
				import CvScreensInterface
				if szName == self.RITUAL_LINK:
					CvScreensInterface.showRitualAdvisor()
				else:
					CvScreensInterface.showManaAdvisor()
			except:
				pass
			return 1
		if szName == self.CAST_NAME:
			# 9.7: sent to every player's game; FfhLite.netApply closes this screen or shows why not
			FfhLite.netSend(FfhLite.NET_FINAL_RITE)
			return 1
		return 0

	def update(self, fDelta):
		return
