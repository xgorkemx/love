class_name NetProto
## The wire format shared by the game server and the client: every packet is
## a Dictionary {"t": type, ...} encoded with var_to_bytes (no objects), sent
## reliably on channel 0 (state changes) or unreliably on channel 1 (positions).

const PORT := 24600
const MAX_CLIENTS := 64
const VERSION := 1
const PARTY_MAX := 8
const SHARE_RANGE := 60.0           # party members closer than this share exp / loot
const PARTY_BONUS := 0.1            # +10 % exp per extra member in range
const TRADE_SLOTS := 8
const POS_RATE := 0.1               # seconds between position updates
const TIMEOUT_MIN := 60000          # ms: a client loading the world (no polling) stays connected
const TIMEOUT_MAX := 120000


static func encode(d: Dictionary) -> PackedByteArray:
	return var_to_bytes(d)


static func decode(b: PackedByteArray) -> Dictionary:
	if b.size() < 4:
		return {}
	var v = bytes_to_var(b)          # never with objects
	return v if v is Dictionary and v.has("t") else {}


## Exp each of `n` members in range gets from a kill worth `exp` to one player.
static func share_exp(exp: int, n: int) -> int:
	if n <= 1:
		return exp
	return int(ceil(exp * (1.0 + PARTY_BONUS * (n - 1)) / n))
