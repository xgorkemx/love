class_name Auth
## Account login for the game server, without ever sending the password.
##
## Creating an account: the server picks a random salt; the client derives
##   verifier = SHA-256 iterated ITER times over (salt : user : password)
## and sends only the verifier, which the server stores.
## Logging in: the server sends the salt and a fresh random nonce; the client
## derives the verifier again and answers HMAC-SHA256(verifier, nonce). The
## server checks it against its stored verifier. A captured login packet is
## useless for the next login (new nonce), and the password itself never
## leaves the player's PC. (The verifier is sent once, at account creation:
## anyone who records that packet could log in as that account, but could
## still not learn the password. ENet traffic is not encrypted.)

const ITER := 20000


static func random_hex(bytes: int) -> String:
	return Crypto.new().generate_random_bytes(bytes).hex_encode()


static func verifier(user: String, password: String, salt: String) -> String:
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(("jc-server:%s:%s:%s" % [salt, user, password]).to_utf8_buffer())
	var h := ctx.finish()
	var s := salt.to_utf8_buffer()
	for i in ITER:
		ctx.start(HashingContext.HASH_SHA256)
		ctx.update(h)
		ctx.update(s)
		h = ctx.finish()
	return h.hex_encode()


static func proof(verifier_hex: String, nonce_hex: String) -> String:
	return Crypto.new().hmac_digest(HashingContext.HASH_SHA256, verifier_hex.hex_decode(), nonce_hex.hex_decode()).hex_encode()


## Constant-time comparison of two hex strings.
static func same(a: String, b: String) -> bool:
	if a.length() != b.length():
		return false
	var d := 0
	for i in a.length():
		d |= a.unicode_at(i) ^ b.unicode_at(i)
	return d == 0
