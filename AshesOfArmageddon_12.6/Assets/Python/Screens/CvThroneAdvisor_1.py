## CvThroneAdvisor_1.py - the "Throne Room" screen for Ashes of Armageddon.
## A cosmetic hall made of layered pictures: walls, rug, columns, throne, decorations, pilgrims once it is complete, the Emberfall trophy (9.0), plus the chronicler at
## his desk, your first hero, and a brazier for each kind of mana source you have raised a Ley Well on.
## Same look as the other advisor screens. Python 2.4 compatible.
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

# Screen id used to route clicks back to this screen (Ritual 30, Mana 31, Prophecy 32, Chronicle 33).
THRONE_ADVISOR_ID = 34

ART_DIR = "Art/Interface/ThroneRoom/Throne_%s_1.dds"

# (layer name, x, y, width, height) inside the 800 x 560 hall, in the order they are drawn
LAYERS = [
	("walls0", 0, 0, 800, 560),
	("walls1", 0, 0, 800, 560),
	("walls2", 0, 0, 800, 560),
	("walls3", 0, 0, 800, 560),
	("walls4", 0, 0, 800, 560),
	("rug1", 320, 348, 164, 212),
	("rug2", 276, 344, 248, 216),
	("rug3", 248, 344, 308, 216),
	("rug4", 0, 384, 800, 176),
	("skybeam1", 320, 348, 164, 212),
	("skybeam2", 276, 344, 248, 216),
	("skybeam3", 248, 344, 308, 216),
	("columns1", 28, 8, 744, 540),
	("columns2", 20, 8, 760, 540),
	("columns3", 20, 8, 760, 540),
	("throne0", 352, 288, 100, 60),
	("throne1", 360, 232, 80, 112),
	("throne2", 328, 204, 144, 152),
	("throne3", 180, 24, 444, 432),
	("decor1", 0, 68, 800, 208),
	("decor2", 0, 68, 800, 492),
	("decor3", 0, 0, 800, 560),
	("decor4", 0, 0, 800, 560),
	("pilg02", 284, 327, 52, 77),
	("pilg03", 415, 329, 52, 78),
	("pilg06", 328, 331, 54, 80),
	("pilg07", 492, 335, 56, 85),
	("pilg10", 254, 335, 56, 85),
	("pilg14", 305, 340, 60, 89),
	("pilg11", 424, 341, 60, 89),
	("pilg15", 428, 349, 66, 98),
	("pilg18", 291, 353, 68, 102),
	("scribe1", 172, 340, 116, 112),
	("scribe2", 172, 344, 116, 108),
	("hero1", 476, 196, 180, 260),
	("hero2", 496, 272, 88, 188),
	("pilg19", 444, 362, 74, 110),
	("pilg22", 315, 362, 74, 110),
	("pilg23", 584, 367, 76, 114),
	("pilg26", 304, 373, 80, 120),
	("pilg27", 428, 373, 80, 121),
	("pilg31", 502, 376, 82, 123),
	("pilg30", 236, 378, 84, 125),
	("pilg35", 617, 379, 84, 126),
	("trophy", 600, 400, 90, 110),
	("braz2", 192, 420, 44, 84),
	("braz3", 192, 420, 44, 84),
	("braz4", 192, 420, 44, 84),
	("pilg34", 118, 381, 86, 129),
	("pilg39", 441, 381, 86, 129),
	("pilg38", 285, 388, 90, 134),
	("pilg36", 227, 389, 90, 135),
	("pilg37", 426, 391, 92, 138),
	("pilg32", 138, 395, 94, 141),
	("pilg28", 265, 397, 96, 144),
	("pilg33", 482, 398, 96, 145),
	("pilg29", 610, 400, 98, 147),
	("pilg24", 155, 404, 100, 151),
	("pilg20", 285, 405, 100, 152),
	("pilg25", 455, 408, 102, 152),
	("pilg16", 217, 411, 104, 149),
	("pilg21", 544, 411, 104, 149),
	("pilg12", 145, 412, 106, 148),
	("pilg17", 607, 412, 106, 148),
	("pilg13", 427, 418, 110, 142),
	("pilg08", 20, 420, 110, 140),
	("pilg09", 500, 420, 110, 140),
	("pilg00", 274, 421, 110, 139),
	("pilg01", 597, 421, 110, 139),
	("pilg04", 141, 421, 110, 139),
	("pilg05", 695, 421, 105, 139),
	("well0", 180, 80, 164, 160),
	("well1", 472, 60, 176, 176),
	("well2", 120, 40, 200, 196),
	("well3", 496, 24, 212, 208),
	("well4", 60, 4, 232, 228),
	("vignette", 0, 0, 800, 560),
]

def uni(text):
	if isinstance(text, str) and hasattr(text, "decode"):
		return text.decode("utf-8", "replace")
	return text

class CvThroneAdvisor:
	"Throne Room Screen"

	def __init__(self):
		self.SCREEN_NAME = "ThroneAdvisor"
		self.EXIT_NAME = "ThroneExitButton"
		self.IMPROVE_NAME = "ThroneImprove"

		self.W_SCREEN = 1024
		self.H_SCREEN = 768
		self.X_CENTER = 512
		self.Z_TEXT = -6.3
		self.X_EXIT = 994
		self.Y_EXIT = 726
		# the hall fills the width of the screen (800 x 560 pictures drawn 1.28 times as big)
		self.SCALE = 1.28
		self.X_HALL = 0
		self.Y_HALL = 25

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, THRONE_ADVISOR_ID)

	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return
		screen.setRenderInterfaceOnly(True)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)

		screen.setDimensions(screen.centerX(0), screen.centerY(0), self.W_SCREEN, self.H_SCREEN)
		screen.addDDSGFC("ThroneBackground", ArtFileMgr.getInterfaceArtInfo("MAINMENU_SLIDESHOW_LOAD").getPath(), 0, 0, self.W_SCREEN, self.H_SCREEN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		# only the layers this hall is made of are added, in drawing order (the hall cannot change while the screen is open)
		try:
			want = self.wanted(FfhLite.throneInfo(gc.getGame().getActivePlayer()))
		except:
			want = ["walls0", "throne0", "vignette"]
		for (name, x, y, w, h) in LAYERS:
			if name not in want:
				continue
			try:
				screen.addDDSGFC("ThroneLayer_" + name, ART_DIR % name, self.X_HALL + int(x * self.SCALE), self.Y_HALL + int(y * self.SCALE), int(w * self.SCALE) + 1, int(h * self.SCALE) + 1, WidgetTypes.WIDGET_GENERAL, -1, -1)
			except:
				pass
		screen.addPanel("ThroneTopPanel", u"", u"", True, False, 0, 0, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_TOPBAR)
		screen.addPanel("ThroneBottomPanel", u"", u"", True, False, 0, 713, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_BOTTOMBAR)
		screen.showWindowBackground(False)
		self.redraw()

	def label(self, name, text, x, y, justify=CvUtil.FONT_LEFT_JUSTIFY, font=FontTypes.GAME_FONT):
		self.getScreen().setLabel(name, "Background", uni(text), justify, x, y, self.Z_TEXT, font, WidgetTypes.WIDGET_GENERAL, -1, -1)

	def wanted(self, info):
		"The names of the layers this player's hall is made of."
		lv = info['lv']
		want = ["walls%d" % lv[2], "throne%d" % lv[0], "vignette"]
		if lv[1] > 0:
			want.append("rug%d" % min(lv[1], 3))
			if lv[1] >= 4:
				want.append("rug4")
			if lv[2] >= 4:
				want.append("skybeam%d" % min(lv[1], 3))
		if lv[3] > 0:
			want.append("columns%d" % lv[3])
		if lv[4] > 0:
			want.append("decor%d" % lv[4])
			if lv[4] >= 2:
				want.append("braz%d" % lv[4])
		if info['scribe'] > 0:
			want.append("scribe%d" % info['scribe'])
		if info['hero'] > 0:
			want.append("hero%d" % info['hero'])
		if info.get('trophy'):
			want.append("trophy")
		for k in info['wells']:
			want.append("well%d" % k)
		# pilgrims fill the room once it is complete (each picture is one pilgrim)
		for k in range(info.get('pil', 0)):
			want.append("pilg%02d" % k)
		return want

	def drawContents(self, info):
		gold = u"240,200,120,255"
		self.label("ThroneHeader", u"<font=4b><color=240,200,120,255>THE THRONE ROOM</color></font>", self.X_CENTER, 8, CvUtil.FONT_CENTER_JUSTIFY, FontTypes.TITLE_FONT)
		self.label("ThroneJoy", u"<font=2><color=150,150,150,255>Cities celebrating now: %d. Celebrations counted: %d. Next upgrade from celebrations at %d.</color></font>" % (info.get('celebNow', 0), info.get('joyTotal', 0), info.get('joyNext', 0)), 30, 692)
		screen = self.getScreen()
		# IMPROVE only shows while an upgrade is ready; it opens the same choice window that appears at the start of a turn
		if info['queue'] > 0 and info['wait'] == 0:
			szImprove = u"<font=4><color=%s>IMPROVE</color></font>" % gold
		else:
			szImprove = u"<font=4> </font>"
		screen.setText(self.IMPROVE_NAME, "Background", szImprove, CvUtil.FONT_LEFT_JUSTIFY, 30, 726, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)
		szExit = u"<font=4>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>"
		screen.setText(self.EXIT_NAME, "Background", szExit, CvUtil.FONT_RIGHT_JUSTIFY, self.X_EXIT, self.Y_EXIT, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)

	def handleInput(self, inputClass):
		if inputClass.getNotifyCode() != NotifyCode.NOTIFY_CLICKED:
			return 0
		szName = inputClass.getFunctionName()
		if szName == self.EXIT_NAME:
			self.getScreen().hideScreen()
			return 1
		if szName == self.IMPROVE_NAME:
			try:
				info = FfhLite.throneInfo(gc.getGame().getActivePlayer())
			except:
				return 1
			if info['queue'] > 0 and info['wait'] == 0:
				self.getScreen().hideScreen()
				FfhLite.netSend(FfhLite.NET_THRONE)    # 9.7: sent to every player's game
			return 1
		return 0

	def redraw(self):
		try:
			info = FfhLite.throneInfo(gc.getGame().getActivePlayer())
			self.drawContents(info)
		except:
			pass

	def update(self, fDelta):
		return
