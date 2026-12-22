@echo off
stick.com R
if errorlevel 1 goto fail
if "%1"=="dc" goto dc
if "%1"=="df" goto df
if "%1"=="ac" goto ac
if "%1"=="af" goto af
if "%1"=="fc" goto fc
if "%1"=="ff" goto ff
deck.com
if errorlevel 38 goto sendff2
if errorlevel 37 goto sendfc2
if errorlevel 36 goto sendaf2
if errorlevel 35 goto sendac2
if errorlevel 34 goto senddf2
if errorlevel 33 goto senddc2
if errorlevel 22 goto sendff1
if errorlevel 21 goto sendfc1
if errorlevel 20 goto sendaf1
if errorlevel 19 goto sendac1
if errorlevel 18 goto senddf1
if errorlevel 17 goto senddc1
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

:senddc1
if not "%1"=="HOST" goto nohost
echo dc1>FDGO.REQ
goto done
:senddf1
if not "%1"=="HOST" goto nohost
echo df1>FDGO.REQ
goto done
:sendac1
if not "%1"=="HOST" goto nohost
echo ac1>FDGO.REQ
goto done
:sendaf1
if not "%1"=="HOST" goto nohost
echo af1>FDGO.REQ
goto done
:sendfc1
if not "%1"=="HOST" goto nohost
echo fc1>FDGO.REQ
goto done
:sendff1
if not "%1"=="HOST" goto nohost
echo ff1>FDGO.REQ
goto done
:senddc2
if not "%1"=="HOST" goto nohost
echo dc2>FDGO.REQ
goto done
:senddf2
if not "%1"=="HOST" goto nohost
echo df2>FDGO.REQ
goto done
:sendac2
if not "%1"=="HOST" goto nohost
echo ac2>FDGO.REQ
goto done
:sendaf2
if not "%1"=="HOST" goto nohost
echo af2>FDGO.REQ
goto done
:sendfc2
if not "%1"=="HOST" goto nohost
echo fc2>FDGO.REQ
goto done
:sendff2
if not "%1"=="HOST" goto nohost
echo ff2>FDGO.REQ
goto done
:nohost
echo Enhanced scenery requires the Flight Deck Steam launch option.
pause
goto done
