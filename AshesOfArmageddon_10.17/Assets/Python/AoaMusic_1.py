# Ashes of Armageddon 10.12: the music player (10.14: Unbowed plays a set order; 10.17: song lengths).
# The mod plays the soundtrack itself (the eras' own playlists are emptied in CIV4EraInfos.xml), one song at a time,
# so it always knows what is playing. A small panel on the main screen shows the song and how long it has played,
# with Skip, volume - and +, and a minimize button. Nothing here is saved or sent to other players: each computer
# plays its own music. Work is a clock check once a second while the main screen is drawn.
from CvPythonExtensions import *
import CvScreenEnums
import CvUtil
import time
import random
gc = CyGlobalContext()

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
MAX_SONG = 540     # 10.17: if a song's length can't be read, move on after 9 minutes at most
GRACE = 4.0        # seconds after a song starts before "not playing" is believed (it takes a moment to load)

_m = {'h': -1, 'i': -1, 'order': [], 'start': 0.0, 'vol': 0.8, 'min': 0, 'last': 0.0, 'built': 0, 'shown': None,
      'labels': {}, 'canStop': 1, 'canVol': 1, 'dead': 0, 'fresh': 1, 'fixed': 0, 'len': 0}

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

# 10.17: each song's length, read once from its file's header, so the next song starts when one ends even if the
# game keeps saying a finished song is still playing. Reads a few bytes when a song starts; nothing per turn.
SONG_FILES = {
	"AS2D_ANCIENT_SOUNDTRACK_1": "Sounds/Soundtrack/Classical/AncientSoundtrack1",
	"AS2D_ANCIENT_SOUNDTRACK_2": "Sounds/Soundtrack/Classical/AncientSoundtrack2",
	"AS2D_ANCIENT_SOUNDTRACK_3": "Sounds/Soundtrack/Classical/AncientSoundtrack3",
	"AS2D_ANCIENT_SOUNDTRACK_4": "Sounds/Soundtrack/Classical/AncientSoundtrack4",
	"AS2D_SONG_ALEXANDER": "Sounds/Soundtrack/Alexander",
	"AS2D_SONG_VIKING": "Sounds/Soundtrack/Viking",
	"AS2D_SONG_ROME": "Sounds/Soundtrack/Rome",
	"AS2D_SONG_PELOPONNESIAN": "Sounds/Soundtrack/Peloponnesian",
	"AS2D_SONG_CIV_III_MID_ROME": "Sounds/Soundtrack/CivIIIMidRome",
	"AS2D_SONG_CIV_III_ANC_EUROPE": "Sounds/Soundtrack/CivIIIAncEurope",
	"AS2D_SONG_CIV_III_ANC_ROME": "Sounds/Soundtrack/CivIIIAncRome",
	"AS2D_SONG_CIV_III_MID_EUROPE": "Sounds/Soundtrack/CivIIIMidEurope",
	"AS2D_SONG_CIV_III_MOD_CELTIC": "Sounds/Soundtrack/CivIIIModCeltic",
	"AS2D_SONG_CONQUESTS_FANTASY1": "Sounds/Soundtrack/ConquestsFantasy1",
	"AS2D_SONG_CONQUESTS_FANTASY2": "Sounds/Soundtrack/ConquestsFantasy2",
	"AS2D_SONG_CONQUESTS_ROMAN": "Sounds/Soundtrack/ConquestsRoman",
	"AS2D_SONG_DIP_EC_EARLY_PEACE": "Sounds/Soundtrack/DipECEarlyPeace",
	"AS2D_SONG_DIP_EC_EARLY_WAR": "Sounds/Soundtrack/DipECEarlyWar",
	"AS2D_SONG_DIP_EU_LATE_PEACE": "Sounds/Soundtrack/DipEuLatePeace",
	"AS2D_SONG_DIP_EU_LATE_WAR": "Sounds/Soundtrack/DipEuLateWar",
	"AS2D_SONG_DIP_GR_EARLY_PEACE": "Sounds/Soundtrack/DipGREarlyPeace",
	"AS2D_SONG_BARBARIAN": "Sounds/Soundtrack/Barbarian",
	"AS2D_SONG_DIP_GR_EARLY_WAR": "Sounds/Soundtrack/DipGREarlyWar",
	"AS2D_ALLEGRI_MISERERE": "Sounds/Soundtrack/Medieval/AllegriMiserere",
	"AS2D_ANONYMOUS_AY_SANTA_MARIA": "Sounds/Soundtrack/Medieval/AnonymousAySantaMaria",
	"AS2D_ANONYMOUS_LA_GAMBA": "Sounds/Soundtrack/Medieval/AnonymousLaGamba",
	"AS2D_BRUMEL_GLORIA": "Sounds/Soundtrack/Medieval/BrumelGloria",
	"AS2D_CHANT_DEUS": "Sounds/Soundtrack/Medieval/ChantDeus",
	"AS2D_CHANT_LAUDATE": "Sounds/Soundtrack/Medieval/ChantLaudate",
	"AS2D_CHANT_REGEN": "Sounds/Soundtrack/Medieval/ChantRegen",
	"AS2D_DE_LA_TORRE_ALTA": "Sounds/Soundtrack/Medieval/DeLaTorreAlta",
	"AS2D_DESPREZ_EL_GRILLO": "Sounds/Soundtrack/Medieval/DesprezElGrillo",
	"AS2D_DESPREZ_LAMENT": "Sounds/Soundtrack/Medieval/DesprezLament",
	"AS2D_LASSUS_ALMA_REDEMPTORIS": "Sounds/Soundtrack/Medieval/LassusAlmaRedemptorisMater",
	"AS2D_OCKEGHEM_INTEMERATA": "Sounds/Soundtrack/Medieval/OckeghemIntemerata",
	"AS2D_OCKEGHEM_KYRIE": "Sounds/Soundtrack/Medieval/OckeghemKyrie",
	"AS2D_ORTIZ_RECERCADA": "Sounds/Soundtrack/Medieval/OrtizRecercada",
	"AS2D_PALESTRINA_CREDO": "Sounds/Soundtrack/Medieval/PalestrinaCredo",
	"AS2D_PALESTRINA_GLORIA": "Sounds/Soundtrack/Medieval/PalestrinaGloria",
	"AS2D_PRAETORIUS_BALLET": "Sounds/Soundtrack/Medieval/PraetoriusBallet",
	"AS2D_PRAETORIUS_BRANSLE": "Sounds/Soundtrack/Medieval/PraetoriusBransle",
	"AS2D_PRAETORIUS_VOLTE": "Sounds/Soundtrack/Medieval/PraetoriusVolte",
	"AS2D_SHEPPARD_MEDIA_VITA": "Sounds/Soundtrack/Medieval/SheppardMediaVita",
	"AS2D_BACH_ALLEGRO": "Sounds/Soundtrack/Renaissance/BachAllegroAssai",
	"AS2D_BACH_ALLEGRO_ASSAI": "Sounds/Soundtrack/Renaissance/BachAllegro",
	"AS2D_BACH_ALLEMANDE": "Sounds/Soundtrack/Renaissance/BachAllemande",
	"AS2D_BACH_BOUREE": "Sounds/Soundtrack/Renaissance/BachBouree",
	"AS2D_BACH_BRANDENBURG_2_3": "Sounds/Soundtrack/Renaissance/BachBrandenburg2 3",
	"AS2D_BACH_BRANDENBURG_3_1": "Sounds/Soundtrack/Renaissance/BachBrandenburg3 1",
	"AS2D_BACH_BRANDENBURG_4_1": "Sounds/Soundtrack/Renaissance/BachBrandenburg4 1",
	"AS2D_BACH_BRANDENBURG_6_1": "Sounds/Soundtrack/Renaissance/BachBrandenburg6 1",
	"AS2D_BACH_BRANDENBURG_6_3": "Sounds/Soundtrack/Renaissance/BachBrandenburg6 3",
	"AS2D_BACH_GIGUE": "Sounds/Soundtrack/Renaissance/BachGigue",
	"AS2D_BACH_LARGO": "Sounds/Soundtrack/Renaissance/BachLargo",
	"AS2D_BACH_MENUET": "Sounds/Soundtrack/Renaissance/BachMenuet",
	"AS2D_BACH_SARABANDE": "Sounds/Soundtrack/Renaissance/BachSarabande",
	"AS2D_BEETHOVEN_ALLEGRETTO": "Sounds/Soundtrack/Renaissance/BeethovenAllegretto",
	"AS2D_BEETHOVEN_ANDANTE": "Sounds/Soundtrack/Renaissance/BeethovenAndante",
	"AS2D_BEETHOVEN_ROMANCE_1": "Sounds/Soundtrack/Renaissance/BeethovenRomance1",
	"AS2D_MOZART_ADAGIO": "Sounds/Soundtrack/Renaissance/MozartAdagio",
	"AS2D_MOZART_ANDANTE": "Sounds/Soundtrack/Renaissance/MozartAndante",
	"AS2D_MOZART_ROMANCE": "Sounds/Soundtrack/Renaissance/MozartRomance",
}
_len = {}
_roots = []

def _findRoots():
	import os
	try:
		here = os.getcwd()
	except:
		here = "."
	cands = []
	try:
		mods = os.path.join(here, "Mods")
		for d in os.listdir(mods):
			cands.append(os.path.join(mods, d, "Assets"))
	except:
		pass
	for r in (os.path.join(here, "Assets"), os.path.join(here, "..", "Warlords", "Assets"), os.path.join(here, "..", "Assets")):
		cands.append(r)
	for r in cands:
		if os.path.isdir(os.path.join(r, "Sounds")):
			_roots.append(r)

_BR = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0)
_BR2 = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0)
_SR = ((11025, 12000, 8000), (0, 0, 0), (22050, 24000, 16000), (44100, 48000, 32000))

def _mp3Length(f, size):
	data = f.read(65536)
	pos = 0
	if data[:3] == "ID3":
		tag = 10 + ((ord(data[6]) & 127) << 21) + ((ord(data[7]) & 127) << 14) + ((ord(data[8]) & 127) << 7) + (ord(data[9]) & 127)
		f.seek(tag)
		data = f.read(65536)
		size = size - tag
	while pos < len(data) - 4:
		if ord(data[pos]) == 255 and (ord(data[pos + 1]) & 224) == 224:
			b1 = ord(data[pos + 1])
			b2 = ord(data[pos + 2])
			ver = (b1 >> 3) & 3
			sr = _SR[ver][(b2 >> 2) & 3]
			if ver == 3:
				br = _BR[b2 >> 4]
				spf = 1152
			else:
				br = _BR2[b2 >> 4]
				spf = 576
			if br and sr:
				mono = ((ord(data[pos + 3]) >> 6) == 3)
				# a VBR file says its frame count in a Xing/Info or VBRI header
				for key in ("Xing", "Info"):
					k = data.find(key, pos, pos + 200)
					if k >= 0 and (ord(data[k + 7]) & 1):
						frames = (ord(data[k + 8]) << 24) + (ord(data[k + 9]) << 16) + (ord(data[k + 10]) << 8) + ord(data[k + 11])
						return frames * spf / float(sr)
				k = data.find("VBRI", pos, pos + 200)
				if k >= 0:
					frames = (ord(data[k + 14]) << 24) + (ord(data[k + 15]) << 16) + (ord(data[k + 16]) << 8) + ord(data[k + 17])
					return frames * spf / float(sr)
				return (size - pos) * 8.0 / (br * 1000)
		pos = pos + 1
	return 0

def _songLength(sid):
	"Seconds the song lasts, or 0 if its file could not be read."
	if sid in _len:
		return _len[sid]
	n = 0
	try:
		import os
		if not _roots:
			_findRoots()
		rel = SONG_FILES.get(sid, "")
		for r in _roots:
			for ext in (".mp3", ".MP3", ".wav", ".WAV"):
				path = os.path.join(r, rel.replace("/", os.sep) + ext)
				if rel and os.path.isfile(path):
					size = os.path.getsize(path)
					f = open(path, "rb")
					try:
						if ext.lower() == ".wav":
							head = f.read(44)
							rate = ord(head[28]) + (ord(head[29]) << 8) + (ord(head[30]) << 16) + (ord(head[31]) << 24)
							if rate:
								n = (size - 44) / float(rate)
						else:
							n = _mp3Length(f, size)
					finally:
						f.close()
					break
			if n:
				break
	except:
		n = 0
	_len[sid] = n
	return n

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

# 10.17: outside Unbowed the playlist follows your era: each era adds its songs to the earlier ones.
SONG_ERA_CLASSICAL = ("AS2D_SONG_ALEXANDER", "AS2D_SONG_ROME", "AS2D_SONG_PELOPONNESIAN", "AS2D_SONG_CIV_III_MID_ROME",
	"AS2D_SONG_CONQUESTS_ROMAN", "AS2D_SONG_DIP_GR_EARLY_PEACE", "AS2D_SONG_DIP_GR_EARLY_WAR",
	"AS2D_SONG_DIP_EC_EARLY_PEACE", "AS2D_SONG_DIP_EC_EARLY_WAR")
SONG_ERA_MEDIEVAL = ("AS2D_SONG_CIV_III_MID_EUROPE", "AS2D_SONG_DIP_EU_LATE_PEACE", "AS2D_SONG_DIP_EU_LATE_WAR",
	"AS2D_ALLEGRI_MISERERE", "AS2D_ANONYMOUS_AY_SANTA_MARIA", "AS2D_ANONYMOUS_LA_GAMBA", "AS2D_BRUMEL_GLORIA",
	"AS2D_DE_LA_TORRE_ALTA", "AS2D_DESPREZ_EL_GRILLO", "AS2D_DESPREZ_LAMENT", "AS2D_LASSUS_ALMA_REDEMPTORIS",
	"AS2D_OCKEGHEM_INTEMERATA", "AS2D_OCKEGHEM_KYRIE", "AS2D_ORTIZ_RECERCADA", "AS2D_PALESTRINA_CREDO",
	"AS2D_PALESTRINA_GLORIA", "AS2D_PRAETORIUS_BALLET", "AS2D_PRAETORIUS_BRANSLE", "AS2D_PRAETORIUS_VOLTE",
	"AS2D_SHEPPARD_MEDIA_VITA")

def songEra(sid):
	"The era a song joins the playlist: 0 Ancient, 1 Classical, 2 Medieval, 3 Renaissance (Bach, Beethoven, Mozart)."
	if sid in SONG_ERA_CLASSICAL:
		return 1
	if sid in SONG_ERA_MEDIEVAL:
		return 2
	if sid[:9] in ("AS2D_BACH", "AS2D_BEET", "AS2D_MOZA"):
		return 3
	return 0

def _era():
	try:
		return gc.getPlayer(gc.getGame().getActivePlayer()).getCurrentEra()
	except:
		return 9

def _next():
	"Stop the current song and start the next one (the playlist is played in a shuffled order, then shuffled again)."
	_stop()
	era = _era()
	if not _m['fixed'] and era != _m.get('era'):
		_m['era'] = era
		_m['order'] = []        # 10.17: a new era opens new songs; shuffle again with them
	if not _m['order']:
		if _m['fixed']:
			_m['order'] = _fixedOrder()
		else:
			_m['order'] = [k for k in range(len(PLAYLIST)) if songEra(PLAYLIST[k][0]) <= era]
			if not _m['order']:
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
	_m['len'] = _songLength(PLAYLIST[_m['i']][0])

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
		if _m['h'] < 0 or (now - _m['start'] > GRACE and (not _playing() or now - _m['start'] > (_m['len'] or MAX_SONG) + 2)):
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
	t = u"%d:%02d" % (secs // 60, secs % 60)
	if _m['len']:
		tot = int(_m['len'])
		secs = min(secs, tot)
		t = u"%d:%02d / %d:%02d" % (secs // 60, secs % 60, tot // 60, tot % 60)
	_label("AoaMusicTime", t, x + 10, y + 28, 1)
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
