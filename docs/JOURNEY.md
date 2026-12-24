# The flight that took thirty lawns

I reckon I mowed about thirty lawns to buy Strike Commander as a kid. All those years later, I still had the floppy copy. It turned out to be the most useful thing on the desk.

I’d taken the CD game up for a spin and watched one Sidewinder after another sail past. Now, I was quite prepared to accept I’d forgotten how to fly the thing. What I wanted to know was whether the pilot on the other end was playing by the same rules I remembered.

## What the community worked out

Turns out [RangerKarl](https://www.gog.com/forum/strike_commander/missile_gullibility/post1) had asked much the same question on GOG back in May 2013. [Strijkbout](https://www.gog.com/forum/strike_commander/missile_gullibility/post2) reckoned you had to get awfully close to hit anything with an AIM-9J.

[Shadow86](https://www.gog.com/forum/strike_commander/missile_gullibility/post3) suggested slowing DOSBox down. The following year, [argus11111](https://www.gog.com/forum/strike_commander/missile_gullibility/post5) gave it a crack at 10,000 cycles. Sure enough, the Sidewinders started hitting MiGs again. The catch was you had to put up with a very choppy flight.

[SilentHunterUK](https://www.gog.com/forum/strike_commander/missile_gullibility/post6) made a fair point about how easily those early missiles could be fooled. Then in 2016, [Dregosz](https://www.gog.com/forum/strike_commander/missile_gullibility/post7) dug out his old floppies. He could wind DOSBox up to 75,000 cycles and the missiles still worked. He even tried both editions on a Pentium III running MS-DOS and saw the same difference.

In February 2017, [Harr-Nuta](https://www.gog.com/forum/strike_commander/missile_gullibility/post10) posted a one-byte change to STRIKE.EXE. That was the bit that got me interested. If we could change how the CD game handled missiles, could we get it to play the way I remembered?

## Flying the same twelve shots

I’m rather glad I hung onto those eight disks. [Fabien Sanglard’s reverse engineering notes](https://www.fabiensanglard.net/reverse_engineering_strike_commander/index.php) and his [interview with Frank Savage](https://www.fabiensanglard.net/sc_podcast/index.html) helped us make sense of what we were looking at.

We flew the same intercept against a Veteran F/A-18 in both editions, right down to the keystrokes and when we fired. Out of twelve shots, the CD game gave us one kill. The floppy game gave us seven.

The [GOG discussion](https://www.gog.com/forum/strike_commander/missile_gullibility/page1) had given us a fair warning about making every missile more effective. From the cockpit I couldn’t tell whether the other pilot had dodged my Sidewinder or the seeker had never got a lock. So we logged both, along with when he dropped a flare, how close the missile got and, if it hit, which bit of the aeroplane copped it.

In the CD game the pilot knew about all twelve launches the instant we fired. On the floppy he had to look for them every four seconds and he spotted three. We put that check back into the CD game and he spotted three as well.

I was pretty pleased with that until I checked which three. On the floppy he’d spotted shots **3, 5 and 7**. With our first go at the fix he’d spotted **1, 11 and 12**. That’s why the test sheets have so many columns.

Later, on the opening escort, we got the MiGs to turn more like they did on the floppy. Trouble was, in seventeen shots we went from six kills to one. That’s why **Experimental manoeuvres** is off by default.

## The white stripe across the countryside

I thought we could see a bit further by changing the width of the terrain grid from 15 to 17. We could, too. The snag was that DOSBox spent so much time drawing the extra ground that it changed the timing of the dogfight.

We put the grid back to 15. Now we take a copy of each finished view and let the PC draw the rest of the landscape outside DOSBox, while the game clock stands still.

First time I banked, I got a lovely white stripe right across the countryside. The game had stopped drawing a bit short of where we’d started. We let the two bits of scenery overlap and the stripe disappeared. Then we put the original textures back on the ground and filled in the hills, the hangars and the city by the water.

By then I wanted to know what had happened to my Sidewinder. If I fired it again with all that extra scenery, would it hit the same aeroplane at the same time?

We tried 147 shots with both views. Every hit matched, right down to the timing, and every miss stayed a miss.

— GraveGambit
