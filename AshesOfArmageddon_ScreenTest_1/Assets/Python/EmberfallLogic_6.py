## EmberfallLogic_6.py - the rules of Emberfall, the card game of Ashes of Armageddon.
## Pure Python (no game imports) so it can be tested on its own. Python 2.4 compatible.
## 9.0: The Master's Ember (a card with no suit: 3 Heat, banks 10 points) and the Master of Embers (a strong opponent with his own way of playing).
##
## Cards: six era suits (Dawn, Banners, Blades, Sails, Forges, Ash), values 1 to 10, one copy of each card in the game.
## A deck is 45 different cards. At the start of your turn up to 3 cards come off the top of the OPPONENT's deck
## and set your Heat limit (10 + their values). Draw cards from your own deck into your pot; Heat is the sum of their values.
## Bank whenever you like; go over your limit and the pot burns. If your deck runs out while you are under the limit
## you must bank. The game ends at the start of a turn when the opponent's deck is empty. Higher bank wins.
## Playing styles of the computer civs: Ironclad, Locust, Hammer, Narrow, Wildcard.
## Suits: a 7 counts as 2 suits (its own and the next), an 8 counts as 2 cards of its own suit, a 9 as 3 suits, a 10 as 4.
## A suit with 2 cards in the pot doubles, 3 or more triples; each card scores its value times the best multiplier among its suits.
import random

SUITS = ["Dawn", "Banners", "Blades", "Sails", "Forges", "Ash"]
BASE = 10
FIRST_TURN_CARDS = 2
DECK = 45
HUMAN = 0
AI = 1

# The Master's Ember: one card outside the six suits. It counts 3 for Heat wherever Heat is counted (in a pot, and as a limit card),
# scores a flat 10 points when the pot is banked, and never doubles or triples anything. Card (6, 3): suit 6 means "no suit".
SPECIAL_SUIT = 6
MASTER_CARD = (SPECIAL_SUIT, 3)
MASTER_POINTS = 10

def is_special(card):
	return card[0] == SPECIAL_SUIT

# Upgrades. The computer civs always play the full rules. A human starts with every 7, 8, 9 and 10 "plain" (it counts once, for its
# own suit only) and every 6 plain too; upgrading a 7 to 10 gives it its full rule, upgrading a 6 makes it count for the next suit as well.
# mods is None (full rules) or {'plain': set of plain 7-10 cards, 'six': set of upgraded 6s}.
def is_plain(card, mods):
	return mods is not None and card[1] >= 7 and card in mods['plain']

def six_up(card, mods):
	return mods is not None and card[1] == 6 and card in mods['six']

def make_mods(up7, up6):
	"mods for a human who has upgraded the cards in up7 (any of the 7-10s) and up6 (some of the 6s)."
	plain = {}
	for c in all_cards():
		if c[1] >= 7 and c not in up7:
			plain[c] = 1
	six = {}
	for c in up6:
		if c[1] == 6:
			six[c] = 1
	return {'plain': plain, 'six': six}

def card_suits(card, mods=None):
	"The suits a card counts toward (a list of suit numbers)."
	(s, v) = card
	if s == SPECIAL_SUIT:
		return []
	if mods is not None:
		if v >= 7 and card in mods['plain']:
			return [s]
		if v == 6 and card in mods['six']:
			return [s, (s + 1) % 6]
	if v < 7:
		n = 1
	elif v == 7:
		n = 2
	elif v == 8:
		n = 1
	else:
		n = v - 6
	out = []
	for i in range(n):
		out.append((s + i) % 6)
	return out

def pot_score(pot, mods=None):
	cnt = suit_counts(pot, mods)
	total = 0
	for c in pot:
		if c[0] == SPECIAL_SUIT:
			total = total + MASTER_POINTS
			continue
		m = 1
		for x in card_suits(c, mods):
			k = 1
			if cnt[x] >= 3:
				k = 3
			elif cnt[x] == 2:
				k = 2
			if k > m:
				m = k
		total = total + c[1] * m
	return total

def all_cards():
	out = []
	for s in range(6):
		for v in range(1, 11):
			out.append((s, v))
	return out

def default_deck():
	"1 to 7 in every suit plus the 8 of Dawn, Banners and Blades (42 + 3 = 45)."
	out = []
	for s in range(6):
		for v in range(1, 8):
			out.append((s, v))
	for s in range(3):
		out.append((s, 8))
	return out

def random_deck(rng):
	"A random 45-card deck that favors middling values."
	pool = []
	for c in all_cards():
		v = c[1]
		w = 1
		if v >= 4 and v <= 7:
			w = 3
		elif v == 3 or v == 8:
			w = 2
		pool.append((w, c))
	out = []
	while len(out) < DECK:
		total = 0
		for (w, c) in pool:
			total = total + w
		r = rng.random() * total
		pick = 0
		for i in range(len(pool)):
			r = r - pool[i][0]
			if r <= 0:
				pick = i
				break
		out.append(pool[pick][1])
		del pool[pick]
	return out

def valid_deck(deck, special=False):
	"45 different cards. The Master's Ember is allowed only when special is True (the player has won it)."
	if len(deck) != DECK or len(set(deck)) != DECK:
		return False
	for (s, v) in deck:
		if (s, v) == MASTER_CARD:
			if not special:
				return False
			continue
		if s < 0 or s > 5 or v < 1 or v > 10:
			return False
	return True

def card_points(card, mult):
	"What a card scores in a banked pot with this multiplier."
	if card[0] == SPECIAL_SUIT:
		return MASTER_POINTS
	return card[1] * mult

def deck_summary(deck):
	"(average value, highest value)"
	if not deck:
		return (0.0, 0)
	t = 0
	hi = 0
	for (s, v) in deck:
		t = t + v
		if v > hi:
			hi = v
	return (t / float(len(deck)), hi)

# ---------------------------------------------------------------- computer opponents
# Every computer leader has one fixed playing style and one fixed deck for the whole game (and every game): the table below.
# Keys are the leader types (LEADER_...). Leaders that are not listed (another mod's) get a style worked out from the game seed.
# Each computer civ gets a playing style (a deck shape plus a way of banking), worked out once from a seed: no per-turn cost, nothing to save.
# Tested against each other (and against a good human deck) every style wins about half its games.
STYLES = ["Ironclad", "Locust", "Hammer", "Narrow", "Wildcard", "Master"]
STYLE_NOTES = ["Reliable. Banks around 16.",
               "Many small cards. Banks early, as soon as a suit triples.",
               "Big cards. Banks late and gambles when behind.",
               "Fewer suits, so suits double and triple sooner.",
               "Unpredictable.",
               "Plays the odds and keeps his nerve. Takes more risk when he is behind near the end."]
MASTER_STYLE = 5

# 0 Ironclad, 1 Locust, 2 Hammer, 3 Narrow, 4 Wildcard
_LS = [
 (2, ["LEADER_MONTEZUMA", "LEADER_HANNIBAL", "LEADER_BRENNUS", "LEADER_BOUDICA", "LEADER_QIN_SHI_HUANG", "LEADER_ALEXANDER",
      "LEADER_GENGHIS_KHAN", "LEADER_STALIN", "LEADER_SHAKA", "LEADER_CHINESE_LEADER"]),
 (0, ["LEADER_WASHINGTON", "LEADER_LINCOLN", "LEADER_JUSTINIAN", "LEADER_ELIZABETH", "LEADER_VICTORIA", "LEADER_DE_GAULLE",
      "LEADER_FREDERICK", "LEADER_BISMARCK", "LEADER_CHARLEMAGNE", "LEADER_TOKUGAWA"]),
 (1, ["LEADER_HAMMURABI", "LEADER_HATSHEPSUT", "LEADER_ZARA_YAQOB", "LEADER_ASOKA", "LEADER_GANDHI", "LEADER_MANSA_MUSA",
      "LEADER_PACAL", "LEADER_KUBLAI_KHAN", "LEADER_WILLEM_VAN_ORANJE", "LEADER_JOAO"]),
 (3, ["LEADER_SALADIN", "LEADER_RAMESSES", "LEADER_HUAYNA_CAPAC", "LEADER_SURYAVARMAN", "LEADER_WANGKON", "LEADER_SITTING_BULL",
      "LEADER_MEHMED", "LEADER_CYRUS", "LEADER_DARIUS", "LEADER_PETER", "LEADER_GILGAMESH"]),
 (4, ["LEADER_FRANKLIN_ROOSEVELT", "LEADER_LOUIS_XIV", "LEADER_CHURCHILL", "LEADER_PERICLES", "LEADER_SULEIMAN", "LEADER_JULIUS_CAESAR",
      "LEADER_CATHERINE", "LEADER_NAPOLEON", "LEADER_RAGNAR", "LEADER_AUGUSTUS", "LEADER_ISABELLA"])]
LEADER_STYLES = {}
for (_st, _names) in _LS:
	for _n in _names:
		LEADER_STYLES[_n] = _st

def leader_style(leaderType):
	"The fixed style (0-4) of a leader, or -1 if the leader is not in the table."
	return LEADER_STYLES.get(leaderType, -1)

def leader_seed(leaderType):
	"A fixed number from the leader's name, so the same leader always gets the same deck and bank target."
	t = 1000
	for i in range(len(leaderType)):
		t = (t * 31 + ord(leaderType[i]) * (i + 3)) % 999983
	return t + 1000

def ai_deck(seed, style):
	"A valid 45-card deck for a computer civ. style 0..4."
	rng = random.Random(seed)
	allc = all_cards()
	deck = []
	if style == 0:
		# Ironclad: the default deck
		return default_deck()
	elif style == 1:
		# Locust: 1 to 6 in every suit, all the 7s, three 8s
		for s in range(6):
			for v in range(1, 7):
				deck.append((s, v))
		for s in range(6):
			deck.append((s, 7))
		eights = [(s, 8) for s in range(6)]
		rng.shuffle(eights)
		deck = deck + eights[0:3]
	elif style == 2:
		# Hammer: 1 to 4 and the 8 in every suit, all the 7s, nine of the 9s and 10s
		for s in range(6):
			for v in (1, 2, 3, 4, 8):
				deck.append((s, v))
		for s in range(6):
			deck.append((s, 7))
		big = []
		for s in range(6):
			big.append((s, 9))
			big.append((s, 10))
		rng.shuffle(big)
		deck = deck + big[0:9]
	elif style == 3:
		# Narrow: no Ash, and only the 1 to 5 of Sails
		for c in allc:
			if c[0] == 5:
				continue
			if c[0] == 3 and c[1] > 5:
				continue
			deck.append(c)
	else:
		# Wildcard: 1 to 4 in every suit and 21 cards picked at random
		have = {}
		for s in range(6):
			for v in range(1, 5):
				deck.append((s, v))
				have[(s, v)] = 1
		rest = []
		for c in allc:
			if c not in have:
				rest.append(c)
		rng.shuffle(rest)
		deck = deck + rest[0:DECK - len(deck)]
	return deck

def ai_bank_target(style, seed):
	"The Heat at which this computer civ starts to think about banking."
	base = [16.0, 16.0, 17.0, 17.0, 17.0][style % 5]
	rng = random.Random(seed + 77)
	return base + rng.random() * 2.0

# ---------------------------------------------------------------- the computers' upgrades
# A computer civ starts nearly stripped, like you, and earns upgrades as the game goes on. The 7-10s follow the era (the table below, counted
# over the 24 cards that can be upgraded); each wonder the civ builds upgrades one random 6 of its deck (at most 6, as for you).
# All of it is worked out when a game starts from the era, the civ's wonder count and the leader's seed: nothing is saved but the wonder count.
COMP_SCHEDULE = [3, 6, 9, 12, 15, 18, 20]
SIX_MAX = 6
UPGRADE_TOTAL = 30

def comp_up7_count(era, nHigh, seed):
	"How many of the 7-10s in a deck of nHigh such cards are upgraded in this era (0 to nHigh)."
	if era < 0:
		era = 0
	if era >= len(COMP_SCHEDULE):
		era = len(COMP_SCHEDULE) - 1
	n = (COMP_SCHEDULE[era] * nHigh + 12) // 24
	n = n + (seed % 3) - 1
	if n < 0:
		n = 0
	if n > nHigh:
		n = nHigh
	return n

def comp_up7_order(deck, style, seed):
	"The 7-10s of the deck, in the order a computer of this style upgrades them."
	rng = random.Random(seed + 505)
	hi = [c for c in deck if c[1] >= 7]
	hi.sort()
	rng.shuffle(hi)
	keyed = []
	for i in range(len(hi)):
		c = hi[i]
		if style == 2:
			key = (-c[1], i)
		elif style == 1:
			key = (c[1], i)
		elif style == 0:
			key = (i % 4, i)
		else:
			key = (i, 0)
		keyed.append((key, c))
	keyed.sort()
	return [c for (k, c) in keyed]

def comp_up6_order(deck, style, seed):
	"The 6s of the deck, in the order wonders upgrade them (a Narrow civ prefers a 6 whose next suit is also in its deck)."
	rng = random.Random(seed + 606)
	sixes = [c for c in deck if c[1] == 6]
	sixes.sort()
	rng.shuffle(sixes)
	if style == 3:
		have = {}
		for c in deck:
			have[c] = 1
		first = []
		rest = []
		for c in sixes:
			if (((c[0] + 1) % 6), 6) in have or (((c[0] + 1) % 6), 7) in have or (((c[0] + 1) % 6), 5) in have:
				first.append(c)
			else:
				rest.append(c)
		sixes = first + rest
	return sixes

def comp_mods(deck, style, seed, era, wonders):
	"The mods of a computer civ for one game. Returns (mods, number of upgrades in its deck)."
	order7 = comp_up7_order(deck, style, seed)
	n7 = comp_up7_count(era, len(order7), seed)
	up7 = {}
	for c in order7[0:n7]:
		up7[c] = 1
	order6 = comp_up6_order(deck, style, seed)
	n6 = wonders
	if n6 > SIX_MAX:
		n6 = SIX_MAX
	if n6 > len(order6):
		n6 = len(order6)
	up6 = order6[0:n6]
	return (make_mods(up7, up6), n7 + n6)

def count_upgrades(mods, deck):
	"How many cards of the deck are upgraded under these mods (a mods of None means the full rules: every 7-10 counts, no 6)."
	n = 0
	for c in deck:
		if c[1] >= 7:
			if mods is None or c not in mods['plain']:
				n = n + 1
		elif c[1] == 6 and mods is not None and c in mods['six']:
			n = n + 1
	return n

def suit_counts(pot, mods=None):
	"How many cards each suit has in the pot (an 8 counts twice for its own suit, a 7, 9 or 10 counts for several suits)."
	cnt = [0, 0, 0, 0, 0, 0]
	for c in pot:
		ss = card_suits(c, mods)
		for j in range(len(ss)):
			if c[1] == 8 and j == 0 and not is_plain(c, mods):
				cnt[ss[j]] = cnt[ss[j]] + 2
			else:
				cnt[ss[j]] = cnt[ss[j]] + 1
	return cnt

def mult_of(cnt, n):
	if n >= 3:
		return 3
	if n == 2:
		return 2
	return 1

def card_mults(pot, mods=None):
	"For each card in the pot, the multiplier it scores with."
	cnt = suit_counts(pot, mods)
	out = []
	for c in pot:
		m = 1
		for x in card_suits(c, mods):
			k = mult_of(cnt, cnt[x])
			if k > m:
				m = k
		out.append(m)
	return out

def card_boosts(pot, mods=None):
	"For each card: (multiplier, suit that gives it). A card of one suit that is not boosted gives (1, -1)."
	cnt = suit_counts(pot, mods)
	out = []
	for c in pot:
		best = 1
		bestSuit = -1
		for x in card_suits(c, mods):
			k = mult_of(cnt, cnt[x])
			if k > best:
				best = k
				bestSuit = x
		out.append((best, bestSuit))
	return out

def multi_suits(pot, mods=None):
	"[(suit, multiplier)] for every suit that is doubled or tripled, highest first."
	cnt = suit_counts(pot, mods)
	tmp = []
	for s in range(6):
		if cnt[s] >= 2:
			tmp.append((-mult_of(cnt, cnt[s]), s))
	tmp.sort()
	out = []
	for (m, s) in tmp:
		out.append((s, -m))
	return out


# ---------------------------------------------------------------- the Master of Embers
# A wandering master who challenges the player once a game (and waits in the lobby afterwards). He plays the full rules with a fixed
# deck that holds the Master's Ember. He plays fair: like everyone, he never sees the limit cards that set his own limit, only how many
# there are, and he does not know your deck. He banks at a Heat that depends on how many limit cards he has, and takes more risk when
# he is behind near the end.
# Tuned by simulation (700 to 1500 games each) against the default deck with 10 upgrades: he wins about 73% against a player who draws
# whenever the odds favour it, about 62% against a more careful player, and about 55% against a player who banks near Heat 16.
MASTER_DECK = [(s, v) for s in range(6) for v in range(1, 7)] + [(s, 7) for s in range(6)] + [(0, 8), (1, 8), MASTER_CARD]
MASTER_TARGET = 16.5     # the Heat he banks at with 3 limit cards (less with fewer, as the other rulers do)
MASTER_CHASE = 3.0       # how much higher he aims when he is behind near the end

def master_deck():
	"The Master's 45 cards (always the same): the 1 to 6 of every suit, every 7, the 8 of Dawn and Banners, and the Master's Ember."
	return list(MASTER_DECK)

def master_wants_to_bank(G, k):
	"The Master's decision for side k: True to bank now. Uses only what any player at the table can see."
	pot = G.pot[k]
	if not pot:
		return False
	if not G.deck[k]:
		return True
	o = 1 - k
	n = len(G.limitCards[k])
	t = MASTER_TARGET
	late = len(G.deck[o]) <= 9 or len(G.deck[k]) <= 9
	if late and G.bank[k] + pot_score(pot, G.mods[k]) < G.bank[o]:
		t = t + MASTER_CHASE
	return G.heat[k] >= t * (0.75 + 0.25 * (n / 3.0))

class Game:
	"One game of Emberfall between the human (side 0) and a computer civ (side 1)."

	def __init__(self, humanDeck, aiDeck, rng, aiTarget, humanFirst=True, aiStyle=0, humanMods=None, aiMods=None):
		self.rng = rng
		self.mods = [humanMods, aiMods]
		self.aiTarget = aiTarget
		self.aiStyle = aiStyle
		self.aiTurnTarget = aiTarget
		self.deck = [list(humanDeck), list(aiDeck)]
		rng.shuffle(self.deck[0])
		rng.shuffle(self.deck[1])
		self.bank = [0, 0]
		self.pot = [[], []]
		self.heat = [0, 0]
		self.limitCards = [[], []]
		self.limit = [BASE, BASE]
		self.revealed = [False, False]
		self.turn = 0
		if not humanFirst:
			self.turn = 1
		self.first = self.turn
		self.started = False      # the very first turn of the game gets fewer limit cards (see begin_turn)
		self.phase = "new"        # new, limit, play, between, over
		self.toDraw = 0           # limit cards still to come off the opponent's deck this turn
		self.over = False
		self.lastBurn = [False, False]
		self.lastNote = ""

	def opp(self, k):
		return 1 - k

	def begin_turn(self, k):
		"Start a turn. Returns False when the game ends instead (the opponent has no cards left)."
		o = 1 - k
		if len(self.deck[o]) == 0:
			self.phase = "over"
			self.over = True
			return False
		self.turn = k
		self.limitCards[k] = []
		self.limit[k] = BASE
		self.pot[k] = []
		self.heat[k] = 0
		self.revealed[k] = False
		self.lastBurn[k] = False
		# the player who goes first sees only 2 limit cards on the first turn of the game (the first move is worth about 8 points of win chance)
		n = 3
		if not self.started:
			n = FIRST_TURN_CARDS
			self.started = True
		self.toDraw = min(n, len(self.deck[o]))
		if k == AI:
			self.aiTurnTarget = self.aiTarget
			if self.aiStyle == 4:
				self.aiTurnTarget = self.aiTarget - 1.0 + self.rng.random() * 8.0 - 4.0
		self.phase = "limit"
		return True

	def draw_limit_card(self):
		"Take the next limit card from the opponent's deck. Returns the card (or None when none are left to draw)."
		k = self.turn
		o = 1 - k
		if self.toDraw <= 0 or len(self.deck[o]) == 0:
			self.toDraw = 0
			self.phase = "play"
			return None
		c = self.deck[o].pop(0)
		self.limitCards[k].append(c)
		self.limit[k] = self.limit[k] + c[1]
		self.toDraw = self.toDraw - 1
		if self.toDraw <= 0:
			self.phase = "play"
		return c

	def limit_ready(self):
		return self.phase == "play"

	def can_draw(self, k):
		return (not self.over) and self.turn == k and self.phase == "play" and len(self.deck[k]) > 0

	def can_bank(self, k):
		return (not self.over) and self.turn == k and self.phase == "play" and len(self.pot[k]) > 0

	def draw(self, k):
		"Draw one card into the pot. Returns 'ok', 'burn' or 'forced' (deck ran out under the limit, so the pot was banked)."
		c = self.deck[k].pop(0)
		self.pot[k].append(c)
		self.heat[k] = self.heat[k] + c[1]
		if self.heat[k] > self.limit[k]:
			self.revealed[k] = True
			self.lastBurn[k] = True
			self.pot[k] = []
			self.phase = "between"
			return "burn"
		if len(self.deck[k]) == 0:
			self.do_bank(k)
			return "forced"
		return "ok"

	def do_bank(self, k):
		"Bank the pot. Returns the points scored."
		pts = pot_score(self.pot[k], self.mods[k])
		self.bank[k] = self.bank[k] + pts
		self.revealed[k] = True
		self.pot[k] = []
		self.phase = "between"
		return pts

	def skip_empty(self, k):
		"A turn where the player has no cards to draw: nothing is banked."
		self.phase = "between"

	def ai_wants_to_bank(self):
		"The computer never sees its own limit; it banks around its target, a little lower with fewer limit cards."
		k = AI
		if self.aiStyle == MASTER_STYLE:
			return master_wants_to_bank(self, k)
		n = len(self.limitCards[k])
		pot = self.pot[k]
		if not pot:
			return False
		h = self.heat[k]
		style = self.aiStyle
		best = 1
		cnt = suit_counts(pot, self.mods[AI])
		for x in cnt:
			if x > best:
				best = x
		target = self.aiTurnTarget
		if style == 1 and best >= 3 and h >= 9:
			return True
		if style == 3 and best >= 3 and h >= 8:
			return True
		if style == 2 and len(self.deck[0]) <= 15 and self.bank[AI] < self.bank[HUMAN]:
			target = target + 4.0
		t = target * (0.75 + 0.25 * (n / 3.0)) + (self.rng.random() * 4.0 - 2.0)
		return h >= t

	def winner(self):
		"0 human, 1 computer, -1 a draw."
		if self.bank[0] > self.bank[1]:
			return 0
		if self.bank[1] > self.bank[0]:
			return 1
		return -1

# ---------------------------------------------------------------- wagers
# The most a player can win from one computer civ in one era (Dawn Age to Age of Starfire). Easy to change.
ERA_CAPS = [50, 100, 200, 350, 550, 800, 1200]

def era_cap(era):
	if era < 0:
		era = 0
	if era >= len(ERA_CAPS):
		era = len(ERA_CAPS) - 1
	return ERA_CAPS[era]

def wager_limits(humanGold, aiGold, room):
	"The most you can wager: half the poorer treasury, and no more than the room left under the era cap."
	poorer = humanGold
	if aiGold < poorer:
		poorer = aiGold
	if poorer < 0:
		poorer = 0
	m = poorer // 2
	if room < m:
		m = room
	if m < 0:
		m = 0
	return m
