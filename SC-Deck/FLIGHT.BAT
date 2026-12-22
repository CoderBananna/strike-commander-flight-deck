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
route.com
if errorlevel 14 goto route13
if errorlevel 13 goto route12
if errorlevel 12 goto route11
if errorlevel 11 goto route10
if errorlevel 10 goto route9
if errorlevel 9 goto route8
if errorlevel 8 goto route7
if errorlevel 7 goto route6
if errorlevel 6 goto route5
if errorlevel 5 goto route4
if errorlevel 4 goto route3
if errorlevel 3 goto route2
if errorlevel 2 goto route1
if errorlevel 1 goto route0
goto undo
:route0
sccd.exe
goto restore
:route1
set SORTIE=1A
set LOADER=SORTIE
goto practice
:route2
set SORTIE=1B
set LOADER=SORTIE
goto practice
:route3
set SORTIE=10C
set LOADER=SORTIE
goto practice
:route4
set SORTIE=12B
set LOADER=SORTIE
goto practice
:route5
set SORTIE=14B
set LOADER=SORTIE
goto practice
:route6
set SORTIE=15A
set LOADER=SORTIE
goto practice
:route7
ai12.exe
goto restore
:route8
set SORTIE=1A
set LOADER=AI12
goto practice
:route9
set SORTIE=1B
set LOADER=AI12
goto practice
:route10
set SORTIE=10C
set LOADER=AI12
goto practice
:route11
set SORTIE=12B
set LOADER=AI12
goto practice
:route12
set SORTIE=14B
set LOADER=AI12
goto practice
:route13
set SORTIE=15A
set LOADER=AI12
goto practice
:practice
cd DRILL12
if not exist FD12.TAG goto cancel
copy ..\OPTIONS.CFG OPTIONS.CFG > nul
if exist ..\JOYA.DAT copy ..\JOYA.DAT JOYA.DAT > nul
if exist ..\JOYB.DAT copy ..\JOYB.DAT JOYB.DAT > nul
copy %SORTIE%.INV OP2MISN.IFF > nul
%LOADER%.EXE
cd ..
goto restore
:cancel
cd ..
goto undo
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
