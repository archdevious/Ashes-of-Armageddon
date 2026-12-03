# Ashes of Armageddon 10.12: the music player (10.14: Unbowed plays a set order).
# The mod plays the soundtrack itself (the eras' own playlists are emptied in CIV4EraInfos.xml), one song at a time,
# so it always knows what is playing. A small panel on the main screen shows the song and how long it has played,
# with Skip, volume - and +, and a minimize button. Nothing here is saved or sent to other players: each computer
# plays its own music. Work is a clock check once a second while the main screen is drawn.
from CvPythonExtensions import *
import CvScreenEnums
import CvUtil
import time
import random

# Songs that fit the mod: the ancient, classical, medieval and renaissance soundtracks. The industrial and modern
# pieces (Brahms, Dvorak, John Adams and so on) are left out.
PLAYLIST = [
	("AS2D_ANCIENT_SOUNDTRACK_1", u"Ancient Theme I"), ("AS2D_ANCIENT_SOUNDTRACK_2", u"Ancient Theme II"),
	("AS2D_ANCIENT_SOUNDTRACK_3", u"Ancient Theme III"), ("AS2D_ANCIENT_SOUNDTRACK_4", u"Ancient Theme IV"),
	("AS2D_SONG_ALEXANDER", u"Alexander"), ("AS2D_SONG_VIKING", u"Northmen"), ("AS2D_SONG_ROME", u"Legions"),
	("AS2D_SONG_PELOPONNESIAN", u"Peloponnesian"), ("AS2D_SONG_CIV_III_MID_ROME", u"Old Empire"),
	("AS2D_SONG_CIV_III_ANC_EUROPE", u"Ancient Forests"), ("AS2D_SONG_CIV_III_ANC_ROME", u"Ancient Marble"),
	("AS2D_SONG_CIV_III_MID_EUROPE", u"Middle Kingdoms"), ("AS2D_SONG_CIV_III_MOD_CELTIC", u"Celtic Hills"),
	("AS2D_SONG_CONQUESTS_FANTASY1", u"Fantasy I"), ("AS2D_SONG_CONQUESTS_FANTASY2", u"Fantasy II"),
	("AS2D_SONG_CONQUESTS_ROMAN", u"Conquest"), ("AS2D_SONG_DIP_EC_EARLY_PEACE", u"Eastern Peace"),
	("AS2D_SONG_DIP_EC_EARLY_WAR", u"Eastern War"), ("AS2D_SONG_DIP_EU_LATE_PEACE", u"Western Peace"),
	("AS2D_SONG_DIP_EU_LATE_WAR", u"Western War"), ("AS2D_SONG_DIP_GR_EARLY_PEACE", u"Southern Peace"),
	("AS2D_SONG_BARBARIAN", u"Barbarian"), ("AS2D_SONG_DIP_GR_EARLY_WAR", u"Southern War"),
	("AS2D_ALLEGRI_MISERERE", u"Allegri: Miserere"), ("AS2D_ANONYMOUS_AY_SANTA_MARIA", u"Ay Santa Maria"),
	("AS2D_ANONYMOUS_LA_GAMBA", u"La Gamba"), ("AS2D_BRUMEL_GLORIA", u"Brumel: Gloria"),
	("AS2D_CHANT_DEUS", u"Chant: Deus"), ("AS2D_CHANT_LAUDATE", u"Chant: Laudate"), ("AS2D_CHANT_REGEN", u"Chant: Regina"),
	("AS2D_DE_LA_TORRE_ALTA", u"De la Torre: Alta"), ("AS2D_DESPREZ_EL_GRILLO", u"Desprez: El Grillo"),
	("AS2D_DESPREZ_LAMENT", u"Desprez: Lament"), ("AS2D_LASSUS_ALMA_REDEMPTORIS", u"Lassus: Alma Redemptoris"),
	("AS2D_OCKEGHEM_INTEMERATA", u"Ockeghem: Intemerata"), ("AS2D_OCKEGHEM_KYRIE", u"Ockeghem: Kyrie"),
	("AS2D_ORTIZ_RECERCADA", u"Ortiz: Recercada"), ("AS2D_PALESTRINA_CREDO", u"Palestrina: Credo"),
	("AS2D_PALESTRINA_GLORIA", u"Palestrina: Gloria"), ("AS2D_PRAETORIUS_BALLET", u"Praetorius: Ballet"),
	("AS2D_PRAETORIUS_BRANSLE", u"Praetorius: Bransle"), ("AS2D_PRAETORIUS_VOLTE", u"Praetorius: Volte"),
	("AS2D_SHEPPARD_MEDIA_VITA", u"Sheppard: Media Vita"),
	("AS2D_BACH_ALLEGRO", u"Bach: Allegro"), ("AS2D_BACH_ALLEGRO_ASSAI", u"Bach: Allegro Assai"),
	("AS2D_BACH_ALLEMANDE", u"Bach: Allemande"), ("AS2D_BACH_BOUREE", u"Bach: Bouree"),
	("AS2D_BACH_BRANDENBURG_2_3", u"Bach: Brandenburg 2"), ("AS2D_BACH_BRANDENBURG_3_1", u"Bach: Brandenburg 3"),
	("AS2D_BACH_BRANDENBURG_4_1", u"Bach: Brandenburg 4"), ("AS2D_BACH_BRANDENBURG_6_1", u"Bach: Brandenburg 6"),
	("AS2D_BACH_BRANDENBURG_6_3", u"Bach: Brandenburg 6, III"), ("AS2D_BACH_GIGUE", u"Bach: Gigue"),
	("AS2D_BACH_LARGO", u"Bach: Largo"), ("AS2D_BACH_MENUET", u"Bach: Menuet"), ("AS2D_BACH_SARABANDE", u"Bach: Sarabande"),
	("AS2D_BEETHOVEN_ALLEGRETTO", u"Beethoven: Allegretto"), ("AS2D_BEETHOVEN_ANDANTE", u"Beethoven: Andante"),
	("AS2D_BEETHOVEN_ROMANCE_1", u"Beethoven: Romance"), ("AS2D_MOZART_ADAGIO", u"Mozart: Adagio"),
	("AS2D_MOZART_ANDANTE", u"Mozart: Andante"), ("AS2D_MOZART_ROMANCE", u"Mozart: Romance")]

X_RIGHT = 262      # the panel's distance from the right edge of the screen
Y_TOP = 64
W = 250
H = 50
GRACE = 4.0        # seconds after a song starts before "not playing" is believed (it takes a moment to load)

_m = {'h': -1, 'i': -1, 'order': [], 'start': 0.0, 'vol': 0.8, 'min': 0, 'last': 0.0, 'built': 0, 'shown': None,
      'labels': {}, 'canStop': 1, 'canVol': 1, 'dead': 0, 'fresh': 1, 'fixed': 0}

# Unbowed plays this set order (Northmen, Miserere, Media Vita first), then starts over. Songs not named here follow.
SCENARIO_ORDER = ("AS2D_SONG_VIKING", "AS2D_ALLEGRI_MISERERE", "AS2D_SHEPPARD_MEDIA_VITA",
	"AS2D_SONG_CIV_III_MOD_CELTIC", "AS2D_ANCIENT_SOUNDTRACK_1", "AS2D_SONG_BARBARIAN", "AS2D_SONG_CIV_III_ANC_EUROPE",
	"AS2D_CHANT_DEUS", "AS2D_SONG_CONQUESTS_FANTASY1", "AS2D_SONG_DIP_EU_LATE_WAR", "AS2D_ANCIENT_SOUNDTRACK_2",
	"AS2D_OCKEGHEM_KYRIE", "AS2D_SONG_CIV_III_MID_EUROPE", "AS2D_SONG_DIP_GR_EARLY_WAR", "AS2D_DESPREZ_LAMENT",
	"AS2D_SONG_CONQUESTS_FANTASY2", "AS2D_ANCIENT_SOUNDTRACK_3", "AS2D_SONG_ALEXANDER", "AS2D_CHANT_LAUDATE",
	"AS2D_SONG_DIP_EU_LATE_PEACE", "AS2D_SONG_ROME", "AS2D_PALESTRINA_CREDO", "AS2D_ANCIENT_SOUNDTRACK_4",
	"AS2D_SONG_DIP_EC_EARLY_WAR", "AS2D_LASSUS_ALMA_REDEMPTORIS", "AS2D_SONG_PELOPONNESIAN", "AS2D_CHANT_REGEN",
	"AS2D_SONG_CONQUESTS_ROMAN", "AS2D_OCKEGHEM_INTEMERATA", "AS2D_SONG_CIV_III_ANC_ROME", "AS2D_SONG_DIP_GR_EARLY_PEACE",
	"AS2D_BRUMEL_GLORIA", "AS2D_SONG_CIV_III_MID_ROME", "AS2D_SONG_DIP_EC_EARLY_PEACE", "AS2D_PALESTRINA_GLORIA")

def _audio():
	return CyAudioGame()

def _screen():
	return CyGInterfaceScreen("MainInterface", CvScreenEnums.MAIN_INTERFACE)

def reset():
	"The main screen was rebuilt (a game was started or loaded): its widgets are gone, draw them again."
	_m['built'] = 0
	_m['labels'] = {}
	_m['shown'] = None
	_m['fresh'] = 1

def _isUnbowed():
	try:
		return CyMap().plot(0, 0).getScriptData() == "AOA_UNBOWED"
	except:
		return False

def _fixedOrder():
	ids = [PLAYLIST[i][0] for i in range(len(PLAYLIST))]
	first = [ids.index(n) for n in SCENARIO_ORDER if n in ids]
	return first + [i for i in range(len(PLAYLIST)) if i not in first]

def _stop():
	if _m['h'] >= 0:
		try:
			_audio().Destroy2DSound(_m['h'])
		except:
			_m['canStop'] = 0
	_m['h'] = -1

def _next():
	"Stop the current song and start the next one (the playlist is played in a shuffled order, then shuffled again)."
	_stop()
	if not _m['order']:
		if _m['fixed']:
			_m['order'] = _fixedOrder()
		else:
			_m['order'] = list(range(len(PLAYLIST)))
			random.shuffle(_m['order'])
	_m['i'] = _m['order'].pop(0)
	try:
		_m['h'] = _audio().Play2DSound(PLAYLIST[_m['i']][0])
	except:
		_m['h'] = -1
		_m['dead'] = _m['dead'] + 1
		return
	_setVolume()
	_m['start'] = time.time()

def _setVolume():
	if _m['h'] < 0:
		return
	try:
		_audio().Set2DSoundVolume(_m['h'], _m['vol'])
	except:
		_m['canVol'] = 0

def _playing():
	try:
		return _audio().Is2DSoundPlaying(_m['h'])
	except:
		return True

def _visible():
	try:
		if CyInterface().isCityScreenUp():
			return False
		return CyInterface().getShowInterface() == InterfaceVisibility.INTERFACE_SHOW
	except:
		return True

def tick():
	"Called while the main screen is drawn. At most once a second: start the next song when one ends, refresh the panel."
	now = time.time()
	if now - _m['last'] < 1.0:
		return
	_m['last'] = now
	if _m['dead'] > 3:
		return      # the game would not play our songs: leave the music alone
	if _m['fresh']:
		# a game was started or loaded: Unbowed plays its set order; other games shuffle
		_m['fresh'] = 0
		unb = _isUnbowed()
		if unb or _m['fixed']:
			_m['fixed'] = unb
			_m['order'] = []
			_stop()
	try:
		if _m['h'] < 0 or (now - _m['start'] > GRACE and not _playing()):
			_next()
		draw()
	except:
		pass

def _label(name, text, x, y, font=2):
	if _m['labels'].get(name) == text:
		return
	_m['labels'][name] = text
	_screen().setLabel(name, "Background", u"<font=%d>%s</font>" % (font, text), CvUtil.FONT_LEFT_JUSTIFY, x, y, -0.3, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

def _button(name, text, x, y):
	_screen().setText(name, "Background", u"<font=3><color=255,215,120,255>%s</color></font>" % text, CvUtil.FONT_LEFT_JUSTIFY, x, y, -0.3, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)

FULL = ("AoaMusicPanel", "AoaMusicTitle", "AoaMusicTime", "AoaMusicSkip", "AoaMusicDown", "AoaMusicVol", "AoaMusicUp", "AoaMusicMin")
SMALL = ("AoaMusicMax",)

def draw():
	screen = _screen()
	x = screen.getXResolution() - X_RIGHT
	y = Y_TOP
	want = 'hidden'
	if _visible():
		want = 'small'
		if not _m['min']:
			want = 'full'
	if not _m['built']:
		_m['built'] = 1
		screen.addPanel("AoaMusicPanel", u"", u"", True, False, x, y, W, H, PanelStyles.PANEL_STYLE_MAIN)
		if _m['canStop']:
			_button("AoaMusicSkip", u">>", x + 150, y + 26)
		if _m['canVol']:
			_button("AoaMusicDown", u"-", x + 184, y + 26)
			_button("AoaMusicUp", u"+", x + 226, y + 26)
		_button("AoaMusicMin", u"_", x + 228, y + 2)
		_button("AoaMusicMax", u"Music", x + 190, y + 2)
		_m['shown'] = None
	if want != _m['shown']:
		_m['shown'] = want
		for n in FULL + SMALL:
			screen.hide(n)
		_m['labels'] = {}
		if want == 'full':
			for n in FULL:
				if (n == "AoaMusicSkip" and not _m['canStop']) or (n in ("AoaMusicDown", "AoaMusicUp", "AoaMusicVol") and not _m['canVol']):
					continue
				screen.show(n)
		elif want == 'small':
			screen.show("AoaMusicMax")
	if want != 'full':
		return
	title = u""
	if _m['i'] >= 0:
		title = PLAYLIST[_m['i']][1]
	secs = int(time.time() - _m['start'])
	_label("AoaMusicTitle", u"<color=255,215,120,255>%s</color>" % title, x + 10, y + 6, 2)
	_label("AoaMusicTime", u"%d:%02d" % (secs // 60, secs % 60), x + 10, y + 28, 1)
	if _m['canVol']:
		_label("AoaMusicVol", u"%d" % int(round(_m['vol'] * 10)), x + 200, y + 28, 2)

def click(name):
	"A click on the panel. Returns True if it was ours."
	if name[:8] != "AoaMusic":
		return False
	if name == "AoaMusicSkip":
		_next()
		if not _m['canStop']:
			_m['built'] = 0
	elif name == "AoaMusicDown":
		_m['vol'] = max(0.0, round(_m['vol'] - 0.1, 1))
		_setVolume()
	elif name == "AoaMusicUp":
		_m['vol'] = min(1.0, round(_m['vol'] + 0.1, 1))
		_setVolume()
	elif name == "AoaMusicMin":
		_m['min'] = 1
	elif name == "AoaMusicMax":
		_m['min'] = 0
	_m['last'] = 0.0
	tick()
	return True
