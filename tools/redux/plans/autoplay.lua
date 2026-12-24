-- plays the story by itself (test only): zdump.lua's pictures/keys/pokes, and every enemy's health is set to 0 in battle, in the emulator's memory
-- YM_EP = address of the episode number (logged when it changes)
local t = dofile("tools/redux/plans/zdump.lua")
local ffi = require("ffi")
local ep, pi = tonumber(os.getenv("YM_EP"))
local n, seen, was, up, last, still = 0, {}, -1
local lastpi
-- the fight display (green frames at the bottom left and right) is on the screen. Enemies may only be destroyed then: during the scene before
-- the fight the original game crashes too when an enemy is gone (02A, 04A, 10A, disc 2 5B: same address on the untouched disc)
local function hud()
    local s = PCSX.GPU.takeScreenShot()
    if tonumber(s.bpp) ~= 0 then return false end
    local d, w, h = tostring(s.data), s.width, s.height
    if #d < w * h * 2 then return false end
    local function green(a, b)
        local c = 0
        for y = 200, 227, 2 do for x = math.floor(a * w / 512), math.floor(b * w / 512) - 1, 2 do
            local i = (y * w + x) * 2 + 1; local v = d:byte(i) + d:byte(i + 1) * 256
            if bit.band(bit.rshift(v, 5), 31) > 11 and bit.band(v, 31) < 9 and bit.band(bit.rshift(v, 10), 31) < 12 then c = c + 1 end
        end end
        return c
    end
    return green(25, 180) > 150 * w / 512 and green(330, 485) > 150 * w / 512
end
ym_auto = PCSX.Events.createEventListener("GPU::Vsync", function()
    n = n + 1
    if n < 400 then return end
    local m = ffi.cast("int16_t*", PCSX.getMemPtr())
    local e = m[bit.band(ep, 0x1FFFFF) / 2]
    if e ~= was then was = e; print(string.format("F%d EPISODE %04x", n, bit.band(e, 0xFFFF))) end
    if up and n >= up then PCSX.SIO0.slots[1].pads[1].clearOverride(PCSX.CONSTS.PAD.BUTTON.CIRCLE); up = nil end
    if n % 300 == 0 then      -- a menu waits: the picture has not changed for 10 seconds
        local v = tostring(PCSX.GPU.takeScreenShot().data)
        still = v == last and (still or 0) + 1 or 0; last = v
        if still >= 2 then still = 0; up = n + 6; PCSX.SIO0.slots[1].pads[1].setOverride(PCSX.CONSTS.PAD.BUTTON.CIRCLE); print(string.format("F%d menu: CIRCLE", n)) end
    end
    if n % 30 ~= 0 then return end
    local function ok(i)      -- the shape of a mobile suit's record: health, full health, 4 sizes, ... gauge (20 = full), thruster
        return m[i + 13] >= 0 and m[i + 13] <= 20 and m[i + 1] >= 100 and m[i + 1] <= 5000 and m[i] > 0 and m[i] <= m[i + 1] and m[i + 2] > 0 and m[i + 2] < 500 and m[i + 3] < 0 and m[i + 3] > -500
            and m[i + 4] > 0 and m[i + 4] < 500 and m[i + 5] > 0 and m[i + 5] < 500 and m[i + 14] >= 0 and m[i + 14] <= 10000
    end
    if not (pi and ok(pi)) then
        lastpi = pi or lastpi; pi = nil; seen = {}
        local function other(i) local k = lastpi and (i - lastpi) / 0xb6; return k and k >= 1 and k <= 5 and k == math.floor(k) end      -- an enemy, not the player
        for i = 0x40000, 0xF0000 do if m[i + 13] == 20 and ok(i) and ok(i + 0xb6) and not other(i) then pi = i; break end end
        if pi then print(string.format("F%d battle record %08x", n, 0x80000000 + pi * 2)) end
        return
    end
    m[pi] = m[pi + 1]
    if not hud() then seen = {}; return end
    for k = 1, 5 do
        local i = pi + k * 0xb6
        seen[k] = ok(i) and m[i + 4] > 15 and (seen[k] or 0) + 1 or 0      -- (size 10 = a helper object, not an enemy)
        if seen[k] >= tonumber(os.getenv("YM_WAIT") or "14") then print(string.format("F%d enemy %d: %d hit", n, k, m[i])); m[i] = tonumber(os.getenv("YM_HP") or "0"); seen[k] = 0 end
    end
end)
return t
