# The flight that took thirty lawns

I reckon I mowed about thirty lawns to buy Strike Commander as a kid. All those years later, I still had the floppy copy. It turned out to be the most useful thing on the desk.

I’d taken the CD game up for a spin and watched one Sidewinder after another sail past. Now, I was quite prepared to accept I’d forgotten how to fly the thing. What I wanted to know was whether the pilot on the other end was playing by the same rules I remembered.

## Start with the other pilot

Harr-Nuta got the conversation going. The [GOG missile discussion](https://www.gog.com/forum/strike_commander/missile_gullibility/page1) gave us a place to start, including what could go wrong when a change made every missile more effective. [Fabien Sanglard’s reverse engineering](https://www.fabiensanglard.net/reverse_engineering_strike_commander/index.php) and his [conversation with Frank Savage](https://www.fabiensanglard.net/sc_podcast/index.html) are wonderful companions if you want to know how much was going on inside the original game.

We could put the floppy and CD editions in the same situation, press the same keys and follow a shot. Did the missile acquire the same aircraft? When did that pilot notice it? Did a flare go out? How close did the missile get, and which system took the hit?

Two misses could look identical from the cockpit. In one run a pilot could dodge a missile. In another, the seeker never got a lock in the first place. That’s why the test sheets have so many columns.

The opening escort gave us a particularly good lesson. An experimental change to enemy turns got some angles closer to the floppy version. It also took us from six kills to one in seventeen shots. We left that switch off. You can still try the experiment on a practice flight and decide what you think.

## Then we tried to see a little farther

The tempting thing was to change a 15 to a 17. It worked. We got more ground. We also got a different fight. Extra drawing took time away from a simulation that cared very much about time.

So we let the game fly the aircraft and kept a copy of the view it had just finished. The computer outside DOSBox could do the extra drawing while the simulated machine’s clock stood still.

The first banked turn showed us a lovely white stripe right across the countryside. That was the gap between where the game had actually stopped drawing and where we’d assumed it would stop. Letting the two areas overlap fixed it. Then the original ground textures came back, along with the outlines of hills, hangars and the city by the water.

The test I like best is still the simplest. Fly the shot again. There’s more country out there now. Does the missile hit the same aeroplane at the same time?

For the 147 test cases we ran with the new renderer, the answer was yes. That includes every miss.

— GraveGambit, with OpenAI Codex
