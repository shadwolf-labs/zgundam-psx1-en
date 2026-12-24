-- run from power-on: mash START, picture every 120 frames, memory dumps at given frames (YM_DUMPS="600,1200")
local t = {}
local last = tonumber(os.getenv("YM_LAST") or "6000")
for f = tonumber(os.getenv("YM_SHOTFROM") or "300"), last, tonumber(os.getenv("YM_EVERY") or "200") do t[#t+1] = {frame=f, shot=string.format("f%06d", f)} end
for s in (os.getenv("YM_KEYS") or ""):gmatch("[^,]+") do local f,k,h = s:match("(%d+):(%w+):?(%d*)"); t[#t+1] = {frame=tonumber(f), press=k, hold=tonumber(h) or 6} end
for s in (os.getenv("YM_DUMPS") or ""):gmatch("[^,]+") do t[#t+1] = {frame=tonumber(s), dump="d"..s} end
for s in (os.getenv("YM_STATES") or ""):gmatch("[^,]+") do t[#t+1] = {frame=tonumber(s), state="s"..s} end
-- YM_POKE="frame:file:address": put a file into memory
for f,n,a in (os.getenv("YM_POKE") or ""):gmatch("(%d+):([^:,]+):(0x%x+)") do t[#t+1] = {frame=tonumber(f), load=n, addr=tonumber(a)} end
if os.getenv("YM_PAT") then t[#t+1] = {frame=tonumber(os.getenv("YM_PAT")), load="work/pattern.bin", addr=0x801A0000} end
t[#t+1] = {frame=last+5, quit=true}
return t
