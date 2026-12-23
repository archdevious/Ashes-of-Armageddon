## Fall from Heaven Lite - event entry point (Civilization IV: Beyond the Sword)
## Replaces the stock entry point so the game uses our event manager,
## which extends the stock one (all normal game behavior is kept).
from CvPythonExtensions import *
import CvEventManager
import FfhLite

normalEventManager = FfhLite.FfhLiteEventManager()

def getEventManager():
	return normalEventManager

def onEvent(argsList):
	'Called when a game event is fired'
	return getEventManager().handleEvent(argsList)

def applyEvent(argsList):
	context, playerID, netUserData, popupReturn = argsList
	return getEventManager().applyEvent(argsList)

def beginEvent(context, argsList=-1):
	return getEventManager().beginEvent(context, argsList)
