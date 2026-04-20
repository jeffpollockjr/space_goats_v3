# SPACE GOATS: Technical Rule & Logic Sheet

### 1. Game State & Setup Variables
* **Deck:** 104 Cards (shuffled).
* **Players:** 2 to 5 players.
* **Starting State:** * Each player starts with exactly 0 cards in hand.
    * Each player's board starts completely empty.
* **Player Board Structure (Dictionaries/Arrays):**
    * `Hand`: Unrevealed cards held by the player. No maximum hand size.
    * `Farm_Slots`: 4 distinct categories (`Goat`, `Play Pen`, `Grass`, `Milking Machine`). Can hold unlimited cards of their respective types.
    * `Ship_Slots`: Exactly 2 designated slots (unless altered by "Duct-Tape Expansion"). Slots can be `Empty`, `Occupied_Laser_Staged`, `Occupied_Laser_Active`, or `Occupied_Shield`.

### 2. Turn Sequence Logic (The Game Loop)
The game operates in a strict clockwise loop. A player’s turn consists of these sequential phases:

* **Phase 1: Start of Turn Check**
    * *Laser Activation:* Any Laser card in a `Ship_Slot` that was placed *before* this turn changes state from `Staged` (cannot fire) to `Active` (ready to fire).
    * *Goat Action (Optional):* The active player may discard 1 `Goat` card from their `Goat Farm_Slot` to the discard pile to immediately draw 1 card from the deck. (Limit: Once per turn).
* **Phase 2: Draw Phase**
    * The active player draws exactly 1 card from the top of the draw pile and adds it to their `Hand`.
* **Phase 3: Main Action Phase**
    * The active player may choose to play **one** standard card from their `Hand` (Farm Amenity, Goat, Laser, or Shield). *Note: Specials do not count toward this limit and can be played at any time.*
    * If a Farm Card/Goat is played -> Move to respective `Farm_Slot`.
    * If a Laser/Shield is played -> Move to an empty `Ship_Slot`. (If no slots are empty, it cannot be played).
* **Phase 4: Combat Phase (Optional)**
    * The active player may fire any/all `Active` Lasers in their `Ship_Slots`. (See Combat Logic below).
* **Phase 5: End of Turn Phase**
    * Check Win Conditions (though win states are also evaluated dynamically after any board change). Pass turn to the next player.

### 3. Combat & Targeting Logic (Lasers vs. Shields)
* **Firing a Laser:**
    1.  Attacker declares target opponent.
    2.  Target opponent has a "Reaction Window" to discard a staged `Shield` card OR play a defensive Special (e.g., "Surprise Sneeze") from their hand.
    3.  **If Blocked:** Both the Attacker's Laser and the Defender's Shield/Special are moved to the discard pile. No effect occurs.
    4.  **If Unblocked:** The Attacker's Laser is discarded. The Attacker takes exactly one card from the Defender's `Farm_Slot` and moves it to their own corresponding `Farm_Slot`.
* **Targeting Constraints:** A Laser can steal *any* Farm card (Goat, Play Pen, Grass, or Milking Machine).

### 4. "Instant" Logic (The Interaction Stack)
* **Special Cards** are marked as *Instants*. They ignore the Phase restrictions and can be played during *any* player's turn. 
* **Resolution Order (LIFO - Last In, First Out):** When a card is played, opponents have a chance to respond before the card's effect happens. 
    * *Example:* Player A fires a Laser. Player B plays "Nah, I'm Eating That" (Counterspell). Player A plays their own "Nah, I'm Eating That" to counter Player B's counter.
    * *Result:* Player A's counter resolves first (destroying Player B's counter). Player B's counter is destroyed and fails. Player A's Laser resolves and hits. 

### 5. Trading Logic
* **Who & When:** Two players can trade at any point, as long as it is currently the turn of one of the players involved in the trade.
* **What:** Players may trade any card in their `Hand`, `Farm_Slots`, or `Ship_Slots`. 
* **Mechanic:** Trades are blind or open negotiation. If a trade is executed, the cards immediately swap locations (e.g., a card traded from a hand goes directly into the other player's hand; a card traded from a Farm Slot goes directly into the other player's Farm Slot). If a player’s ship slots are all full and they are receiving a ship card from a trade, then they can put it in their hand.

### 6. Win Condition Logic (End Game Triggers)
* **Primary Trigger:** The game instantly halts the moment *any* player has a minimum of `Count >= 1` in all four of their `Farm_Slots` simultaneously:
    * 1+ Goat AND
    * 1+ Play Pen AND
    * 1+ Grass AND
    * 1+ Milking Machine.
* **Tie-Breaker Logic:** Because "Instants" or simultaneous board wipes could theoretically cause a tie, the system checks for tie-breakers in this order:
    1.  The tied player with the highest quantity of `Goat` cards in their Farm Slot wins.
    2.  If Goat counts are exactly equal, the tied players share the victory.
