@echo off
stick.com R
if errorlevel 1 goto fail
deck.com
if errorlevel 15 goto print7
if errorlevel 14 goto print6
if errorlevel 13 goto print5
if errorlevel 12 goto print4
if errorlevel 11 goto print3
if errorlevel 10 goto print2
if errorlevel 9 goto print1
if errorlevel 8 goto print0
if errorlevel 7 goto done
if errorlevel 6 goto ff
if errorlevel 5 goto fc
if errorlevel 4 goto af
if errorlevel 3 goto ac
if errorlevel 2 goto df
if errorlevel 1 goto dc
goto fail
:ff
imgmount d -t iso -fs iso C:\FLOPPY.ISO
goto full
:fc
imgmount d -t iso -fs iso C:\CD.ISO
:full
if not exist d:\bigtre.tre goto disc
stick.com A
if errorlevel 1 goto undo
goto run
:af
imgmount d -t iso -fs iso C:\FLOPPY.ISO
goto analogue
:ac
imgmount d -t iso -fs iso C:\CD.ISO
:analogue
if not exist d:\bigtre.tre goto disc
stick.com S
if errorlevel 1 goto undo
goto run
:df
imgmount d -t iso -fs iso C:\FLOPPY.ISO
goto digital
:dc
imgmount d -t iso -fs iso C:\CD.ISO
:digital
if not exist d:\bigtre.tre goto disc
stick.com D
if errorlevel 1 goto undo
:run
if not exist DRILL12\FD12.TAG goto undo
route.com
if errorlevel 7 goto undo
if errorlevel 6 goto totest
if errorlevel 5 goto tostd
if errorlevel 4 goto sctest
if errorlevel 3 goto scstd
if errorlevel 2 goto testgame
if errorlevel 1 goto game
goto undo
:game
sccd.exe
goto restore
:testgame
ai12.exe
goto restore
:totest
set LOADER=AI12
goto tocfg
:tostd
set LOADER=SORTIE
:tocfg
copy SCTO1.CFG DRILL12\SC.CFG > nul
goto practice
:sctest
set LOADER=AI12
goto sccfg
:scstd
set LOADER=SORTIE
:sccfg
copy SC.CFG DRILL12\SC.CFG > nul
:practice
cd DRILL12
copy ..\OPTIONS.CFG OPTIONS.CFG > nul
if exist ..\JOYA.DAT copy ..\JOYA.DAT JOYA.DAT > nul
if exist ..\JOYB.DAT copy ..\JOYB.DAT JOYB.DAT > nul
%LOADER%.EXE
cd ..
copy SC.CFG DRILL12\SC.CFG > nul
goto restore
:print0
echo print0>FDPRINT.REQ
goto done
:print1
echo print1>FDPRINT.REQ
goto done
:print2
echo print2>FDPRINT.REQ
goto done
:print3
echo print3>FDPRINT.REQ
goto done
:print4
echo print4>FDPRINT.REQ
goto done
:print7
echo print7>FDPRINT.REQ
goto done
:print6
echo print6>FDPRINT.REQ
goto done
:print5
echo print5>FDPRINT.REQ
goto done
:restore
stick.com R
if errorlevel 1 goto fail
goto done
:disc
echo Disc did not mount. Run flight.py verify.
pause
goto done
:undo
stick.com R
:fail
echo Cannot prepare controls. Check OPTIONS.CFG and keep FDJOY.BAK for recovery.
pause
:done
exit
