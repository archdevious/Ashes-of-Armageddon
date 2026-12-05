## Ashes of Armageddon - makes sure the game sends its events to the mod, and shows on screen what it finds.
## (Written for Python 2.4, the version Civ IV uses.)
## The check runs the first time the main screen draws, after the game has finished loading its scripts
## (run any earlier it sees a half-loaded CvEventInterface).
import sys
from CvPythonExtensions import *
import CvUtil

VERSION = "10.20"
SHOW = False  # True: status lines on the main screen for the first turns, and for as long as something looks wrong

_info = {'checked': 0, 'lines': [], 'events': 0, 'last': '', 'error': '', 'frame': ''}
_names = ["AoaGuard0", "AoaGuard1", "AoaGuard2", "AoaGuard3", "AoaGuard4", "AoaGuard5", "AoaGuard6", "AoaGuard7", "AoaGuard8", "AoaGuard9"]

def tail(s, n=60):
	s = str(s)
	if len(s) > n:
		return "..." + s[-n:]
	return s

def lastTb():
	"(the exception line, the innermost 'File ... line N' line) of the exception being handled"
	try:
		import traceback
		rows = traceback.format_exc().strip().split("\n")
		exc = rows[-1]
		frame = ""
		for r in rows:
			if r.strip().startswith("File"):
				frame = r.strip()
		return (exc[:100], frame[-80:])
	except:
		return ("error", "")

def noteError(where):
	(exc, frame) = lastTb()
	_info['error'] = where + ": " + exc
	_info['frame'] = frame

def countEvent(argsList):
	_info['events'] = _info['events'] + 1
	try:
		_info['last'] = str(argsList[0])
	except:
		pass

def install(mod, mine):
	"Point the game's event entry points at the mod's event manager (and count the events as they pass)."
	def getEventManager():
		return mine
	def onEvent(argsList):
		countEvent(argsList)
		try:
			return mine.handleEvent(argsList)
		except:
			noteError("event")
			raise
	def applyEvent(argsList):
		try:
			return mine.applyEvent(argsList)
		except:
			noteError("applyEvent")
			raise
	def beginEvent(context, argsList=-1):
		try:
			return mine.beginEvent(context, argsList)
		except:
			noteError("beginEvent")
			raise
	mod.getEventManager = getEventManager
	mod.onEvent = onEvent
	mod.applyEvent = applyEvent
	mod.beginEvent = beginEvent

def check():
	"Find out where the game's events go and, if not to the mod, switch them. Runs once."
	if _info['checked']:
		return
	_info['checked'] = 1
	lines = []
	_info['lines'] = lines
	try:
		import CvEventInterface
	except:
		noteError("import CvEventInterface")
		lines.append("The game's event script failed to import.")
		return
	lines.append("Event script: " + tail(getattr(CvEventInterface, '__file__', '?')))
	mgr = None
	if hasattr(CvEventInterface, 'getEventManager'):
		try:
			mgr = CvEventInterface.getEventManager()
			cls = mgr.__class__
			lines.append("Event manager was: %s.%s" % (cls.__module__, cls.__name__))
		except:
			noteError("getEventManager")
	else:
		lines.append("That script has no getEventManager.")
	try:
		import FfhLite
	except:
		noteError("import FfhLite")
		lines.append("The mod's code (FfhLite) failed to import.")
		return
	lines.append("Mod code: " + tail(getattr(FfhLite, '__file__', '?')))
	try:
		if mgr is not None and isinstance(mgr, FfhLite.FfhLiteEventManager):
			mine = mgr
			lines.append("Events already went to the mod.")
		else:
			mine = FfhLite.FfhLiteEventManager()
			lines.append("Events were NOT going to the mod: switched them.")
		install(CvEventInterface, mine)
	except:
		noteError("switch events")
		lines.append("Could not switch the events.")
		return
	try:
		if FfhLite.peekState() is None and CyGame().getGameTurn() <= 1:
			FfhLite.getState()
			FfhLite.fiveWellsStartSwap()
			FfhLite.updateHud()
			lines.append("Ran the mod's game-start steps (the start event was missed).")
	except:
		noteError("game-start steps")
	try:
		import BugInit
		lines.append("BUG: present")
	except:
		lines.append("BUG: not found")

def toUni(text):
	try:
		return unicode(text, 'utf-8', 'replace')
	except TypeError:
		return unicode(text)

def draw(screen):
	"Show the status lines on the main screen (called whenever the main screen redraws)."
	try:
		import FfhLite
		FfhLite.introTick()
	except:
		noteError("intro")
	if not SHOW:
		return
	if not _info['checked']:
		check()
	lines = list(_info['lines'])
	healthy = False
	mod = sys.modules.get('FfhLite')
	seen = "Mod code is not loaded."
	if mod is not None:
		try:
			turn = mod._turnOf[0]
			st = mod.peekState()
			nodes = 0
			if st is not None:
				nodes = len(st['nodes'])
			if st is None:
				word = "no"
			else:
				word = "yes"
			seen = "Mod saw a turn of player %d; saved state: %s; mana sources: %d." % (turn, word, nodes)
			healthy = (turn != -1 and st is not None)
		except:
			seen = "Mod status unreadable."
	lines.append("Events passed to the game's script: %d, last: %s" % (_info['events'], _info['last']))
	lines.append(seen)
	if _info['error']:
		lines.append("ERROR " + _info['error'])
		if _info['frame']:
			lines.append("AT " + _info['frame'])
	try:
		turnNo = CyGame().getGameTurn()
	except:
		turnNo = 0
	hide = healthy and not _info['error'] and turnNo > 5
	y = 150
	for i in range(len(_names)):
		if (not hide) and i < len(lines):
			text = u"<font=2>AoA %s: %s</font>" % (VERSION, toUni(lines[i]))
			screen.setText(_names[i], "Background", text, CvUtil.FONT_LEFT_JUSTIFY, 15, y, -0.3, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.show(_names[i])
			y = y + 15
		else:
			screen.hide(_names[i])
