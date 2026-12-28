## CvChronicleAdvisor_1.py - the "Chronicle" screen for Ashes of Armageddon.
## Shows the journal kept by the Chronographer (the Chronicle of the Realm) or the bribed
## Propagandist (the Chronicle of Glory), newest entry first, a few entries to a page.
## Same look as the Ritual, Mana and Prophecy Advisors.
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

# Screen id used to route clicks back to this screen (Ritual Advisor 30, Mana 31, Prophecy 32).
CHRONICLE_ADVISOR_ID = 33

def uni(text):
	if isinstance(text, str) and hasattr(text, "decode"):
		return text.decode("utf-8", "replace")
	return text

class CvChronicleAdvisor:
	"Chronicle Advisor Screen"

	def __init__(self):
		self.SCREEN_NAME = "ChronicleAdvisor"
		self.EXIT_NAME = "ChronicleExitButton"
		self.NEWER_NAME = "ChronicleNewer"
		self.OLDER_NAME = "ChronicleOlder"

		self.W_SCREEN = 1024
		self.H_SCREEN = 768
		self.X_CENTER = 512
		self.Z_TEXT = -6.3
		self.X_EXIT = 994
		self.Y_EXIT = 726

		self.X_TEXT = 44
		self.Y_TEXT = 128
		self.LINE_H = 20
		self.MAX_LINES = 28
		self.WRAP_CHARS = 104
		self.pages = []
		self.page = 0

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, CHRONICLE_ADVISOR_ID)

	def wrap(self, text):
		"Split a text into lines of at most WRAP_CHARS characters."
		out = []
		cur = u""
		for w in text.split(u" "):
			if cur == u"":
				cur = w
			elif len(cur) + 1 + len(w) <= self.WRAP_CHARS:
				cur = cur + u" " + w
			else:
				out.append(cur)
				cur = w
		if cur != u"":
			out.append(cur)
		return out

	def buildPages(self, info):
		"Pack the entries (newest first) into pages of at most MAX_LINES lines."
		self.pages = []
		page = []
		used = 0
		for (turn, head, body) in info['entries']:
			lines = self.wrap(uni(body))
			need = 2 + len(lines)
			if page and used + need > self.MAX_LINES:
				self.pages.append(page)
				page = []
				used = 0
			page.append((turn, uni(head), lines))
			used = used + need
		if page:
			self.pages.append(page)

	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return
		screen.setRenderInterfaceOnly(True)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)

		screen.setDimensions(screen.centerX(0), screen.centerY(0), self.W_SCREEN, self.H_SCREEN)
		screen.addDDSGFC("ChronicleBackground", ArtFileMgr.getInterfaceArtInfo("MAINMENU_SLIDESHOW_LOAD").getPath(), 0, 0, self.W_SCREEN, self.H_SCREEN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.addPanel("ChronicleTopPanel", u"", u"", True, False, 0, 0, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_TOPBAR)
		screen.addPanel("ChronicleBottomPanel", u"", u"", True, False, 0, 713, self.W_SCREEN, 55, PanelStyles.PANEL_STYLE_BOTTOMBAR)
		screen.showWindowBackground(False)
		screen.addPanel("ChroniclePage", u"", u"", False, False, 22, 108, 980, 596, PanelStyles.PANEL_STYLE_MAIN)

		iPlayer = gc.getGame().getActivePlayer()
		info = FfhLite.chronicleInfo(iPlayer)
		self.buildPages(info)
		self.page = 0
		self.drawContents(info)

	def label(self, name, text, x, y, justify=CvUtil.FONT_LEFT_JUSTIFY, font=FontTypes.GAME_FONT):
		self.getScreen().setLabel(name, "Background", uni(text), justify, x, y, self.Z_TEXT, font, WidgetTypes.WIDGET_GENERAL, -1, -1)

	def drawPage(self):
		"Draw the lines of the current page (every line label is rewritten, unused ones blanked)."
		gold = u"240,200,120,255"
		light = u"232,222,200,255"
		items = []
		if self.pages:
			for (turn, head, lines) in self.pages[self.page]:
				items.append(u"<font=3><color=%s>Turn %d</color>   <color=255,255,255,255>%s</color></font>" % (gold, turn, head))
				for l in lines:
					items.append(u"<font=3><color=%s>%s</color></font>" % (light, l))
				items.append(u" ")
		else:
			items.append(u"<font=3><color=%s>Nothing worth recording has happened yet.</color></font>" % light)
		n = 0
		while n < self.MAX_LINES + 2:
			if n < len(items):
				t = items[n]
			else:
				t = u" "
			self.label("ChronLine%d" % n, t, self.X_TEXT, self.Y_TEXT + n * self.LINE_H)
			n = n + 1

	def drawContents(self, info):
		screen = self.getScreen()
		if info['mode'] == 2:
			title = u"THE CHRONICLE OF GLORY"
			color = u"240,200,120"
		else:
			title = u"THE CHRONICLE OF THE REALM"
			color = u"215,225,240"
		self.label("ChronicleHeader", u"<font=4b><color=%s,255>%s</color></font>" % (color, title), self.X_CENTER, 8, CvUtil.FONT_CENTER_JUSTIFY, FontTypes.TITLE_FONT)
		self.label("ChronicleSub", u"<font=3><color=200,190,170,255>%s</color></font>" % uni(info['sub']), self.X_CENTER, 78, CvUtil.FONT_CENTER_JUSTIFY)

		self.drawPage()
		nPages = len(self.pages)
		if nPages < 1:
			nPages = 1
		self.label("ChronicleCount", u"<font=3>Page %d of %d      (%d entries)</font>" % (self.page + 1, nPages, len(info['entries'])), self.X_CENTER, 730, CvUtil.FONT_CENTER_JUSTIFY)

		if self.page > 0:
			szNewer = u"<font=4><color=240,200,120,255>NEWER</color></font>"
		else:
			szNewer = u"<font=4><color=110,110,110,255>NEWER</color></font>"
		if self.page < nPages - 1:
			szOlder = u"<font=4><color=240,200,120,255>OLDER</color></font>"
		else:
			szOlder = u"<font=4><color=110,110,110,255>OLDER</color></font>"
		screen.setText(self.NEWER_NAME, "Background", szNewer, CvUtil.FONT_LEFT_JUSTIFY, 30, 726, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)
		screen.setText(self.OLDER_NAME, "Background", szOlder, CvUtil.FONT_LEFT_JUSTIFY, 190, 726, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)

		szExit = u"<font=4>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>"
		screen.setText(self.EXIT_NAME, "Background", szExit, CvUtil.FONT_RIGHT_JUSTIFY, self.X_EXIT, self.Y_EXIT, self.Z_TEXT, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)

	def handleInput(self, inputClass):
		if inputClass.getNotifyCode() != NotifyCode.NOTIFY_CLICKED:
			return 0
		szName = inputClass.getFunctionName()
		if szName == self.EXIT_NAME:
			self.getScreen().hideScreen()
			return 1
		if szName == self.NEWER_NAME:
			if self.page > 0:
				self.page = self.page - 1
				self.redraw()
			return 1
		if szName == self.OLDER_NAME:
			if self.page < len(self.pages) - 1:
				self.page = self.page + 1
				self.redraw()
			return 1
		return 0

	def redraw(self):
		try:
			info = FfhLite.chronicleInfo(gc.getGame().getActivePlayer())
			self.drawContents(info)
		except:
			pass

	def update(self, fDelta):
		return
