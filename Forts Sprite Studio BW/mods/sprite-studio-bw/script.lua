dofile("scripts/forts.lua")

local bgMode = "black"
local bgEffectId = nil
local hudHidden = false
local nodeEffects = {}

local function GetFocus2D()
	local p = GetCameraFocus()
	if p then
		return Vec3(p.x, p.y)
	end
	return Vec3(0, 0)
end

local function ClearNodeMarkers()
	for nid, eid in pairs(nodeEffects) do
		CancelEffect(eid)
		nodeEffects[nid] = nil
	end
end

local function SyncNodeMarkers()
	local teams = { 0, 1, 2 }
	if GetLocalTeamId then
		table.insert(teams, GetLocalTeamId())
	end

	local seenTeams = {}
	local activeNodes = {}
	for _, team in ipairs(teams) do
		if team and not seenTeams[team] then
			seenTeams[team] = true
			local count = NodeCount(team) or 0
			for i = 0, count - 1 do
				local nid = GetNodeId(team, i)
				if nid and not activeNodes[nid] then
					local pos = NodePosition(nid)
					if pos then
						activeNodes[nid] = Vec3(pos.x, pos.y)
					end
				end
			end
		end
	end

	for nid, eid in pairs(nodeEffects) do
		if not activeNodes[nid] then
			CancelEffect(eid)
			nodeEffects[nid] = nil
		end
	end

	for nid, pos in pairs(activeNodes) do
		local eid = nodeEffects[nid]
		if not eid or not SetEffectPosition(eid, pos) then
			nodeEffects[nid] = SpawnEffect("mods/sprite-studio-bw/effects/node_marker.lua", pos)
		end
	end
end

local function ApplyBackdrop()
	if bgEffectId then
		CancelEffect(bgEffectId)
		bgEffectId = nil
	end
	if bgMode == "black" then
		ClearNodeMarkers()
		bgEffectId = SpawnEffect("mods/sprite-studio-bw/effects/bg_black.lua", GetFocus2D())
	elseif bgMode == "white" then
		ClearNodeMarkers()
		bgEffectId = SpawnEffect("mods/sprite-studio-bw/effects/bg_white.lua", GetFocus2D())
	else
		SyncNodeMarkers()
	end
end

function Load(gameStart)
	Notice("Sprite Studio BW: [K] Black/White | [J] Toggle Backdrop & Nodes | [L] Toggle HUD | [G] Toggle Grid")
	ScheduleCall(0.1, ApplyBackdrop)
end

function OnDraw()
	if bgMode ~= "off" then
		if not bgEffectId or not SetEffectPosition(bgEffectId, GetFocus2D()) then
			ApplyBackdrop()
		end
	else
		SyncNodeMarkers()
	end
end

function OnKey(key, down)
	if not down then return end
	if key == "k" then
		if bgMode == "black" then
			bgMode = "white"
		else
			bgMode = "black"
		end
		ApplyBackdrop()
	elseif key == "j" then
		if bgMode == "off" then
			bgMode = "black"
		else
			bgMode = "off"
		end
		ApplyBackdrop()
	elseif key == "l" then
		hudHidden = not hudHidden
		ShowHUD(not hudHidden, false)
	end
end
