local mach=manager.machine
local mem=mach.devices[":maincpu"].spaces["program"]
local screen=mach.screens[":screen"]
local ports=mach.ioport.ports
local n=0
local case=os.getenv("TEST") or "two"
local file=io.open(case..".bin","wb")
local rgb=io.open(case..".rgb","wb")
local spin=io.open(case..".idle","wb")
local idle=nil
tap=mem:install_read_tap(0x600b,0x600b,"idle",function(a,d,m) if not idle then idle=mem:read_u8(0x600c) end end)
local function input(port,name,on)
 ports[port].fields[name]:set_value(on and 1 or 0)
end
local function dump(a,b) return mem:read_range(a,b,8) end
sub=emu.add_machine_frame_notifier(function()
 n=n+1
 local s=dump(0x6000,0x6aff)..dump(0x8000,0x83ff)..dump(0xa000,0xa07f)
 if n==1 then print(#s,screen.width,screen.height,#screen:pixels(),screen.frame_number) end
 file:write(s)
 spin:write(string.pack("<I2",idle or 256));idle=nil
 rgb:write((screen:pixels()))
if case~="demo" then
 input(":COIN","Coin 1",case=="five" and n>=220 and n<300 and n%20<5 or n>=300 and n<305 or case=="two" and n>=360 and n<365)
 input(":SW100","2 Players Start",case~="five" and n>=330 and n<335 or case=="two" and n>=400 and n<405)
 input(":SW100","1 Player Start",(case=="one" or case=="five") and n>=400 and n<405)
 input(":SW00","P1 Button 1",n>=500 and n<700 and n%12<5)
 input(":SW00","P1 Right",n>=520 and n<540)
end
 if n==(case=="two" and 4000 or 1600) then rgb:close(); spin:close();file:close();mach:exit() end
end)
