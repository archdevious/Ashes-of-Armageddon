## Ashes of Armageddon: the intro movie screen (plays once at the start of a new game).
## A see-through button covers the whole screen, so a click anywhere skips (the movie itself takes no clicks); any key skips too.
## The screen closes itself when the movie has run its length (the game does not report the end of this movie).
from CvPythonExtensions import *
import CvUtil
import time

AOA_INTRO_ID = 36
MOVIE_DEF = "ART_DEF_MOVIE_AOA_INTRO"
MOVIE_FALLBACK = "Art/Movies/Intros/AoA_Intro.bik"
CLICK_ART = "Art/Interface/AoaIntro/AoaIntroClick_1.dds"
MOVIE_SECONDS = 67.5

class CvAoaIntroScreen:
	SCREEN_NAME = "AoaIntroScreen"
	CLICK_NAME = "AoaIntroClick"

	def __init__(self):
		self.open = 0
		self.t0 = 0.0
		self.played = 0.0

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, AOA_INTRO_ID)

	def moviePath(self):
		try:
			info = CyArtFileMgr().getMovieArtInfo(MOVIE_DEF)
			if info is not None:
				p = info.getPath()
				if p:
					return p
		except:
			pass
		return MOVIE_FALLBACK

	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return
		screen.setRenderInterfaceOnly(True)
		screen.showWindowBackground(False)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)
		w = screen.getXResolution()
		h = screen.getYResolution()
		screen.setDimensions(0, 0, w, h)
		self.open = 1
		self.t0 = time.clock()   # 11.0: time.time() only moves in 128-second steps in the game
		self.played = 0.0
		screen.playMovie(self.moviePath(), 0, 0, w, h, -2.3)
		# the see-through button over the whole screen: a click anywhere skips
		try:
			screen.setImageButton(self.CLICK_NAME, CLICK_ART, 0, 0, w, h, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.show(self.CLICK_NAME)
		except:
			pass

	def hideScreen(self):
		if self.open:
			self.open = 0
			try:
				self.getScreen().hideScreen()
			except:
				pass
			try:
				import FfhLite
				FfhLite.introMovieClosed()
			except:
				pass

	def handleInput(self, inputClass):
		code = inputClass.getNotifyCode()
		if code == NotifyCode.NOTIFY_CLICKED or code == NotifyCode.NOTIFY_CHARACTER:
			self.hideScreen()
			return 1
		return 0

	def update(self, fDelta):
		"Close when the movie has run its length (wall clock, or the frame time the game reports if the clock is stuck)."
		if not self.open:
			return
		try:
			d = float(fDelta)
			if d > 3.0:
				d = d / 1000.0
			if d > 0.0 and d < 1.0:
				self.played = self.played + d
		except:
			pass
		try:
			wall = time.clock() - self.t0
		except:
			wall = 0.0
		if wall >= MOVIE_SECONDS or self.played >= MOVIE_SECONDS:
			self.hideScreen()
