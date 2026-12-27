-- Runs in Mesen (started by test/mesen_save.py). STEP=1: a new game reaches the first checkpoint, which saves.
-- STEP=2: the same home folder, a new start: does the title offer CONTINUE, and does it go on there?
local out, step = os.getenv("OUT"), os.getenv("STEP")
local ram = emu.memType.nesInternalRam
local f = io.open(out .. "/save" .. step .. ".txt", "w")
local n, playing, done, seen = 0, 0, false, false
local function r(a) return emu.read(a, ram) end
local function w(a, v) emu.write(a, v, ram) end
local function pad()
  if step == "1" then
    if n > 300 and n <= 304 then return 0x10 end             -- 1 PLAYER
    if n > 420 and n <= 424 then return 0x80 end             -- file 1
  else
    if n > 300 and n <= 304 or n > 312 and n <= 316 then return 0x20 end     -- down to CONTINUE
    if n > 330 and n <= 334 then return 0x10 end
  end
  return 0
end
emu.addMemoryCallback(function() n = n + 1 end, emu.callbackType.exec, 0xC0F0, 0xC0F0, emu.cpuType.nes)
emu.addMemoryCallback(function() local b = pad(); w(0x42, b); w(0x43, b) end, emu.callbackType.exec, 0xC229, 0xC229, emu.cpuType.nes)
local function finish()
  f:write(string.format("continue %02X section %02X running %02X round %02X weapon %02X lives %02X score %d%d%d%d%d%d play %02X\n",
    r(0xBB), r(0xAC), r(0xC2), r(0xAA), r(0xC5), r(0x715), r(0x4E0), r(0x4E2), r(0x4E4), r(0x4E6), r(0x4E8), r(0x4EA), r(0xCD)))
  f:close(); done = true
  local fh = io.open(out .. "/save" .. step .. ".png", "wb"); fh:write(emu.takeScreenshot()); fh:close()
  emu.stop(0)
end
-- the start of a tick: nothing of the game is running
emu.addMemoryCallback(function()
  if done then return end
  if n >= 290 and not seen then seen = true; f:write(string.format("title: continue %02X\n", r(0xBB))) end
  if r(0xCD) == 3 and r(0x4F0) & 0x80 ~= 0 then playing = playing + 1 end
  if step == "1" and playing == 20 then
    w(0xC5, 0x41); w(0x53A, 0x41); w(0x715, 5)
    for i = 0, 5 do w(0x4E0 + 2 * i, i) end
    w(0x583, 7); w(0x5AF, 0xA0); w(0x65, 7); w(0x64, 0x20)   -- past the end of section 0
  end
  if playing == 60 then finish() end
end, emu.callbackType.exec, 0xC3A2, 0xC3A2, emu.cpuType.nes)
emu.addEventCallback(function() if not done and n > 4000 then finish() end end, emu.eventType.endFrame)
