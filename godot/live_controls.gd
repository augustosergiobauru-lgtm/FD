extends RefCounted
var minute: int = 0
var paused: bool = true
var speed: int = 1
var starters: Array = []
var bench: Array = []
var used: Array = []
var substitutions: int = 0
var tactics: Dictionary = {}
var roles: Dictionary = {}
var events: Array = []
var finished: bool = false
var initialized: bool = false

func setup(sheet: Dictionary) -> bool:
	if initialized or sheet.get("starters",[]).size() != 11: return false
	starters = sheet.starters.duplicate(true)
	bench = sheet.get("bench",[]).duplicate(true)
	tactics = sheet.get("tactics",{}).duplicate(true)
	roles = sheet.get("roles",{}).duplicate(true)
	initialized = true
	return true

func set_speed(value: int) -> bool:
	if value not in [1,2,4,8]: return false
	speed = value
	return true

func set_paused(value: bool) -> void:
	paused = value or finished

# The match engine must call this once for each simulated minute.
func advance_minute() -> bool:
	if not initialized or paused or finished: return false
	minute += 1
	if minute >= 90:
		finished = true
		paused = true
	return true

func substitute(slot: int, owned_index: int) -> bool:
	if not initialized or not paused or finished or substitutions >= 5 or slot < 0 or slot >= 11: return false
	var candidate: Dictionary = {}
	for p in bench:
		if int(p.owned_index) == owned_index: candidate = p
	if candidate.is_empty() or used.has(owned_index): return false
	if (slot == 0) != (candidate.position == "GK"): return false
	for p in starters:
		if p.person_id == candidate.person_id: return false
	var outgoing: int = int(starters[slot].owned_index)
	starters[slot] = candidate.duplicate(true)
	used.append(owned_index)
	substitutions += 1
	for role in roles.keys():
		if int(roles[role]) == outgoing: roles.erase(role)
	events.append({"minute":minute,"event":"substitution","out":outgoing,"in":owned_index})
	return true

func change_tactics(changes: Dictionary) -> bool:
	if not initialized or not paused or finished: return false
	for key in changes:
		if key not in ["pressing","tempo","width","line","passing","mentality"]: return false
		var value = changes[key]
		if not (value is int or value is float) or value < 0 or value > 100: return false
	for key in changes: tactics[key] = int(changes[key])
	events.append({"minute":minute,"event":"tactics","values":tactics.duplicate(true)})
	return true

func snapshot() -> Dictionary:
	return {"minute":minute,"paused":paused,"speed":speed,"finished":finished,"starters":starters.duplicate(true),"bench":bench.duplicate(true),"substitutions":substitutions,"tactics":tactics.duplicate(true),"roles":roles.duplicate(true),"events":events.duplicate(true)}
