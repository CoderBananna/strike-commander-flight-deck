# The flight that took thirty lawns

I reckon I mowed about thirty lawns to buy Strike Commander as a kid. All those years later, I still had the floppy copy. It turned out to be the most useful thing on the desk.

I’d taken the CD game up for a spin and watched one Sidewinder after another sail past. Now, I was quite prepared to accept I’d forgotten how to fly the thing. What I wanted to know was whether the pilot on the other end was playing by the same rules I remembered.

## What the other pilot saw

Back in May 2013, [RangerKarl](https://www.gog.com/forum/strike_commander/missile_gullibility/post1) had asked much the same question on GOG. [Shadow86](https://www.gog.com/forum/strike_commander/missile_gullibility/post3) suggested slowing DOSBox down. Then [Dregosz](https://www.gog.com/forum/strike_commander/missile_gullibility/post7) dug out his old floppies and found he could turn the speed right back up. That was the comparison I wanted to try.

In February 2017, [Harr-Nuta](https://www.gog.com/forum/strike_commander/missile_gullibility/post10) showed that changing a single byte in the CD game could make a difference. The [rest of the discussion](https://www.gog.com/forum/strike_commander/missile_gullibility/page1) gave us a fair idea of what else we’d need to test. [Fabien Sanglard’s reverse engineering](https://www.fabiensanglard.net/reverse_engineering_strike_commander/index.php) and his [conversation with Frank Savage](https://www.fabiensanglard.net/sc_podcast/index.html) explain how the original game worked.

We flew the same intercept in both editions, right down to the keystrokes. For each shot we logged which aircraft the seeker picked up, when the pilot spotted the missile and whether he dropped a flare. We also recorded the closest approach and, for a hit, which system copped it.

From the cockpit I couldn’t tell whether the other pilot had dodged my Sidewinder or the seeker had never got a lock. That’s why the test sheets have so many columns.

On the opening escort we got some of the enemy turns closer to what we’d seen on the floppy. Trouble was, in seventeen shots we went from six kills to one. We left that switch off. You can give it a go on a practice flight.

## The white stripe across the countryside

I thought we could see a bit further by changing the width of the terrain grid from 15 to 17. We could, too. The snag was that DOSBox spent so much time drawing the extra ground that it changed the timing of the dogfight.

We put the grid back to 15. Now we take a copy of each finished view and let the PC draw the rest of the landscape outside DOSBox, while the game clock stands still.

First time I banked, I got a lovely white stripe right across the countryside. The game had stopped drawing a bit short of where we’d started. We let the two bits of scenery overlap and the stripe disappeared. Then we put the original textures back on the ground and filled in the hills, the hangars and the city by the water.

By then I wanted to know what had happened to my Sidewinder. If I fired it again with all that extra scenery, would it hit the same aeroplane at the same time?

We tried 147 shots with both views. Every hit matched, right down to the timing, and every miss stayed a miss.

— GraveGambit
