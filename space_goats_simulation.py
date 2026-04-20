import random
from collections import defaultdict, Counter

class Card:
    def __init__(self, card_type, name, effect):
        self.type = card_type  # 'Goat', 'Farm', 'Laser', 'Shield', 'Special'
        self.name = name
        self.effect = effect

    def __repr__(self):
        return f"{self.name} ({self.type})"

class Player:
    def __init__(self, bot_type):
        self.hand = []
        self.farm_slots = {
            'Goat': [],
            'Play Pen': [],
            'Grass': [],
            'Milking Machine': []
        }
        self.ship_slots = [{'state': 'Empty', 'card': None} for _ in range(2)]  # Can expand to 3
        self.bot_type = bot_type  # 'Aggro', 'Engine', 'Random'

    def has_win_condition(self):
        return all(len(slot) >= 1 for slot in self.farm_slots.values())

    def get_farm_count(self):
        return sum(len(slot) for slot in self.farm_slots.values())

    def get_goat_count(self):
        return len(self.farm_slots['Goat'])

    def can_play_ship_card(self):
        return any(slot['state'] == 'Empty' for slot in self.ship_slots)

    def get_available_ship_slot(self):
        for i, slot in enumerate(self.ship_slots):
            if slot['state'] == 'Empty':
                return i
        return None

    def add_ship_slot(self):
        self.ship_slots.append({'state': 'Empty', 'card': None})

class Game:
    def __init__(self, num_players):
        self.deck = self.create_deck()
        random.shuffle(self.deck)
        self.players = [Player(random.choice(['Aggro', 'Engine', 'Random'])) for _ in range(num_players)]
        self.current_player_index = 0
        self.turn_count = 0
        self.discard_pile = []
        self.interaction_stack = []  # For LIFO instants
        self.game_winner = None
        self.tie_breaker_triggered = False
        self.stolen_cards = []  # Track stolen card types
        
        # Deal 3 starting cards to each player
        for player in self.players:
            for _ in range(3):
                self.draw_card(player)

    def create_deck(self):
        deck = []
        # Goats
        goats = [
            ("Astro-Billy", "Fulfills 1/4 of the win condition. Can be spent/discarded at the start of your turn to draw 1 card."),
            ("Zero-G Nanny", "Fulfills 1/4 of the win condition. Can be spent/discarded at the start of your turn to draw 1 card."),
            ("Nebula Kid", "Fulfills 1/4 of the win condition. Can be spent/discarded at the start of your turn to draw 1 card."),
            ("Galactic Gruff", "Fulfills 1/4 of the win condition. Can be spent/discarded at the start of your turn to draw 1 card."),
            ("Lunar Leaper", "Fulfills 1/4 of the win condition. Can be spent/discarded at the start of your turn to draw 1 card.")
        ]
        for name, effect in goats:
            for _ in range(5):
                deck.append(Card('Goat', name, effect))

        # Farm Amenities
        farms = [
            ("Play Pen: Anti-Gravity Trampoline", "Fulfills 1/4 of the win condition. Placed in the respective Farm Slot."),
            ("Grass: Hydroponic Astro-Turf", "Fulfills 1/4 of the win condition. Placed in the respective Farm Slot."),
            ("Milking Machine: The Udder-Vac 9000", "Fulfills 1/4 of the win condition. Placed in the respective Farm Slot.")
        ]
        for name, effect in farms:
            for _ in range(10):
                if 'Play Pen' in name:
                    deck.append(Card('Farm', name, effect))
                elif 'Grass' in name:
                    deck.append(Card('Farm', name, effect))
                elif 'Milking Machine' in name:
                    deck.append(Card('Farm', name, effect))

        # Lasers
        lasers = [
            ("The Bleat-Blaster", "Stage in a Ship Slot. Wait 1 turn. Fire at an opponent to steal 1 Goat card."),
            ("Focused Headbutt Beam", "Stage in a Ship Slot. Wait 1 turn. Fire at an opponent to steal 1 Goat card."),
            ("Tin-Can Cannon", "Stage in a Ship Slot. Wait 1 turn. Fire at an opponent to steal 1 Goat card.")
        ]
        for name, effect in lasers:
            for _ in range(5):
                deck.append(Card('Laser', name, effect))

        # Shields
        shields = [
            ("Goat-Yoga Deflector", "Stage in a Ship Slot. Discard to completely block one incoming Laser."),
            ("Cardboard Forcefield", "Stage in a Ship Slot. Discard to completely block one incoming Laser."),
            ("Fainting Goat Matrix", "Stage in a Ship Slot. Discard to completely block one incoming Laser.")
        ]
        for name, effect in shields:
            for _ in range(5):
                deck.append(Card('Shield', name, effect))

        # Specials
        specials = [
            ("Telepathic Bleat", "Instants. Can be played at any time. Discard after use. Draw one random card from a chosen opponent's hand."),
            ("X-Ray Goggles", "Instants. Can be played at any time. Discard after use. Look at a chosen opponent's hand, then pick one card to keep."),
            ("Surprise Sneeze", "Instants. Can be played at any time. Discard after use. Instantly block a laser (played from the hand, does not require a ship slot)."),
            ("Duct-Tape Expansion", "Instants. Can be played at any time. Discard after use. Add a permanent 3rd Ship Slot to your staging area."),
            ("Chewed the Power Cord", "Instants. Can be played at any time. Discard after use. Destroy a card on a Ship Slot."),
            ("Hyper-Jump Reflex", "Instants. Can be played at any time. Discard after use. Immediately stage a Laser or Shield from your hand on an opponent's turn."),
            ("The Pied Piper of Pluto", "Instants. Can be played at any time. Discard after use. Steal half of a chosen opponent's Goats (rounded up)."),
            ("Nah, I'm Eating That", "Instants. Can be played at any time. Discard after use. Counterspell. Stop any opponent's card from being played (Laser, Special, or Farm Card placement) and discard it.")
        ]
        counts = [3, 3, 3, 2, 2, 2, 2, 2]  # Based on deck list
        for (name, effect), count in zip(specials, counts):
            for _ in range(count):
                deck.append(Card('Special', name, effect))

        return deck

    def draw_card(self, player):
        if not self.deck:
            # Reshuffle discard
            self.deck = self.discard_pile[:]
            random.shuffle(self.deck)
            self.discard_pile = []
        if self.deck:
            card = self.deck.pop()
            player.hand.append(card)
            return card
        return None

    def discard_card(self, card):
        self.discard_pile.append(card)

    def check_win(self):
        winners = [p for p in self.players if p.has_win_condition()]
        if len(winners) == 1:
            self.game_winner = winners[0]
            return True
        elif len(winners) > 1:
            # Tie-breaker: highest goats
            max_goats = max(p.get_goat_count() for p in winners)
            tied = [p for p in winners if p.get_goat_count() == max_goats]
            if len(tied) == 1:
                self.game_winner = tied[0]
            else:
                # Share victory, but for sim, pick random or something; rules say share, but for stats, perhaps count as tie
                self.game_winner = random.choice(tied)
            self.tie_breaker_triggered = True
            return True
        return False

    def play_turn(self):
        player = self.players[self.current_player_index]
        self.turn_count += 1

        # Phase 1: Start of Turn
        # Activate lasers
        for slot in player.ship_slots:
            if slot['state'] == 'Occupied_Laser_Staged':
                slot['state'] = 'Occupied_Laser_Active'

        # Optional goat discard
        if player.bot_type == 'Aggro':
            # Aggro: maybe not discard
            pass
        elif player.bot_type == 'Engine':
            # Engine: maybe discard if needed
            pass
        elif player.bot_type == 'Random':
            if random.random() < 0.5 and player.farm_slots['Goat']:
                goat = random.choice(player.farm_slots['Goat'])
                player.farm_slots['Goat'].remove(goat)
                self.discard_card(goat)
                self.draw_card(player)

        # Phase 2: Draw
        self.draw_card(player)

        # Phase 3: Main Action
        # Bot logic for playing card
        self.bot_main_action(player)

        # Phase 4: Combat
        self.bot_combat(player)

        # Phase 5: End
        if self.check_win():
            return

        # Trading every 3 turns
        if self.turn_count % 3 == 0:
            self.handle_trading()

        self.current_player_index = (self.current_player_index + 1) % len(self.players)

    def bot_main_action(self, player):
        if player.bot_type == 'Aggro':
            # Prioritize lasers
            lasers = [c for c in player.hand if c.type == 'Laser']
            if lasers and player.can_play_ship_card():
                card = random.choice(lasers)
                player.hand.remove(card)
                slot_idx = player.get_available_ship_slot()
                player.ship_slots[slot_idx] = {'state': 'Occupied_Laser_Staged', 'card': card}
                return
            # Then specials take-that
            specials = [c for c in player.hand if c.type == 'Special' and 'Counterspell' not in c.effect]
            if specials:
                # Play special
                self.play_special(player, random.choice(specials))
                return
            # Else random
            if player.hand:
                card = random.choice(player.hand)
                self.play_standard_card(player, card)

        elif player.bot_type == 'Engine':
            # Prioritize farms
            farms = [c for c in player.hand if c.type in ['Goat', 'Farm']]
            if farms:
                card = random.choice(farms)
                self.play_standard_card(player, card)
                return
            # Hold shields
            shields = [c for c in player.hand if c.type == 'Shield']
            if shields and player.can_play_ship_card():
                card = random.choice(shields)
                player.hand.remove(card)
                slot_idx = player.get_available_ship_slot()
                player.ship_slots[slot_idx] = {'state': 'Occupied_Shield', 'card': card}
                return
            # Else random
            if player.hand:
                card = random.choice(player.hand)
                self.play_standard_card(player, card)

        elif player.bot_type == 'Random':
            if player.hand:
                card = random.choice(player.hand)
                if card.type == 'Special':
                    self.play_special(player, card)
                else:
                    self.play_standard_card(player, card)

    def play_standard_card(self, player, card):
        player.hand.remove(card)
        if card.type == 'Goat':
            player.farm_slots['Goat'].append(card)
        elif 'Play Pen' in card.name:
            player.farm_slots['Play Pen'].append(card)
        elif 'Grass' in card.name:
            player.farm_slots['Grass'].append(card)
        elif 'Milking Machine' in card.name:
            player.farm_slots['Milking Machine'].append(card)
        elif card.type == 'Laser':
            if player.can_play_ship_card():
                slot_idx = player.get_available_ship_slot()
                player.ship_slots[slot_idx] = {'state': 'Occupied_Laser_Staged', 'card': card}
        elif card.type == 'Shield':
            if player.can_play_ship_card():
                slot_idx = player.get_available_ship_slot()
                player.ship_slots[slot_idx] = {'state': 'Occupied_Shield', 'card': card}
        self.check_win()

    def play_special(self, player, card):
        player.hand.remove(card)
        self.discard_card(card)
        # Implement effects
        if card.name == 'Telepathic Bleat':
            # Choose opponent
            opponents = [p for p in self.players if p != player]
            if opponents:
                target = random.choice(opponents)
                if target.hand:
                    stolen = random.choice(target.hand)
                    target.hand.remove(stolen)
                    player.hand.append(stolen)
        elif card.name == 'X-Ray Goggles':
            opponents = [p for p in self.players if p != player]
            if opponents:
                target = random.choice(opponents)
                if target.hand:
                    # Choose the card (for bot, random)
                    stolen = random.choice(target.hand)
                    target.hand.remove(stolen)
                    player.hand.append(stolen)
        elif card.name == 'Surprise Sneeze':
            # Block a laser - but need context, for now skip
            pass
        elif card.name == 'Duct-Tape Expansion':
            player.add_ship_slot()
        elif card.name == 'Chewed the Power Cord':
            # Destroy a ship card - choose random
            occupied = [i for i, s in enumerate(player.ship_slots) if s['state'] != 'Empty']
            if occupied:
                idx = random.choice(occupied)
                destroyed = player.ship_slots[idx]['card']
                self.discard_card(destroyed)
                player.ship_slots[idx] = {'state': 'Empty', 'card': None}
        elif card.name == 'Hyper-Jump Reflex':
            # Stage laser/shield instantly
            ship_cards = [c for c in player.hand if c.type in ['Laser', 'Shield']]
            if ship_cards and player.can_play_ship_card():
                card_to_stage = random.choice(ship_cards)
                player.hand.remove(card_to_stage)
                slot_idx = player.get_available_ship_slot()
                if card_to_stage.type == 'Laser':
                    player.ship_slots[slot_idx] = {'state': 'Occupied_Laser_Staged', 'card': card_to_stage}
                else:
                    player.ship_slots[slot_idx] = {'state': 'Occupied_Shield', 'card': card_to_stage}
        elif card.name == 'The Pied Piper of Pluto':
            opponents = [p for p in self.players if p != player]
            if opponents:
                target = random.choice(opponents)
                goats = target.farm_slots['Goat']
                if goats:
                    half = (len(goats) + 1) // 2
                    stolen = goats[:half]
                    target.farm_slots['Goat'] = goats[half:]
                    player.farm_slots['Goat'].extend(stolen)
        elif card.name == "Nah, I'm Eating That":
            # Counter - but need context
            pass
        self.check_win()

    def bot_combat(self, player):
        active_lasers = [i for i, s in enumerate(player.ship_slots) if s['state'] == 'Occupied_Laser_Active']
        if not active_lasers:
            return
        # Choose target: for aggro, player with most farms
        if player.bot_type == 'Aggro':
            targets = sorted(self.players, key=lambda p: p.get_farm_count(), reverse=True)
            target = targets[0] if targets[0] != player else targets[1] if len(targets) > 1 else None
        elif player.bot_type == 'Engine':
            # Fire only if needed for win
            missing = [k for k, v in player.farm_slots.items() if not v]
            if missing:
                # Find opponent with that type
                for opp in self.players:
                    if opp != player:
                        for m in missing:
                            if opp.farm_slots[m]:
                                target = opp
                                break
                else:
                    target = None
            else:
                target = None
        elif player.bot_type == 'Random':
            opponents = [p for p in self.players if p != player]
            target = random.choice(opponents) if opponents else None

        if target:
            # Fire all lasers at target
            for idx in active_lasers:
                self.fire_laser(player, idx, target)

    def fire_laser(self, player, slot_idx, target):
        # Push to stack
        self.interaction_stack.append({
            'type': 'laser_fire',
            'player': player,
            'slot': slot_idx,
            'target': target
        })
        self.resolve_stack()

    def resolve_stack(self):
        while self.interaction_stack:
            action = self.interaction_stack[-1]
            responded = False
            for responder in self.players:
                if responder == action['player']:
                    continue
                # Check responses
                shields = [i for i, s in enumerate(responder.ship_slots) if s['state'] == 'Occupied_Shield']
                sneeze = [c for c in responder.hand if c.name == 'Surprise Sneeze']
                counter = [c for c in responder.hand if c.name == "Nah, I'm Eating That"]
                options = []
                if shields:
                    options.append(('shield', random.choice(shields)))
                if sneeze:
                    options.append(('sneeze', random.choice(sneeze)))
                if counter:
                    options.append(('counter', random.choice(counter)))
                if options:
                    resp_type, card_or_idx = random.choice(options)
                    if resp_type == 'shield':
                        slot = responder.ship_slots[card_or_idx]
                        self.discard_card(slot['card'])
                        slot['state'] = 'Empty'
                        slot['card'] = None
                    else:
                        responder.hand.remove(card_or_idx)
                        self.discard_card(card_or_idx)
                    # Block
                    self.interaction_stack.pop()
                    responded = True
                    break
            if not responded:
                # Resolve
                action = self.interaction_stack.pop()
                if action['type'] == 'laser_fire':
                    self.resolve_laser_fire(action['player'], action['slot'], action['target'])

    def resolve_laser_fire(self, player, slot_idx, target):
        laser = player.ship_slots[slot_idx]['card']
        available_types = [k for k, v in target.farm_slots.items() if v]
        if available_types:
            steal_type = random.choice(available_types)
            stolen = target.farm_slots[steal_type].pop(0)
            player.farm_slots[steal_type].append(stolen)
            self.stolen_cards.append(steal_type)
            self.discard_card(laser)
            player.ship_slots[slot_idx] = {'state': 'Empty', 'card': None}
            self.check_win()

    def handle_trading(self):
        # Random player proposes trade
        proposer = random.choice(self.players)
        # Choose card from hand, farm, or ship
        all_cards = []
        for slot_name, cards in proposer.farm_slots.items():
            for card in cards:
                all_cards.append(('farm', slot_name, card))
        for i, slot in enumerate(proposer.ship_slots):
            if slot['state'] != 'Empty':
                all_cards.append(('ship', i, slot['card']))
        all_cards.extend([('hand', None, c) for c in proposer.hand])
        if not all_cards:
            return
        offer_type, idx, offer = random.choice(all_cards)
        
        # Random accepter
        accepters = [p for p in self.players if p != proposer]
        accepter = random.choice(accepters)
        # Accepter chooses
        acc_cards = []
        for slot_name, cards in accepter.farm_slots.items():
            for card in cards:
                acc_cards.append(('farm', slot_name, card))
        for i, slot in enumerate(accepter.ship_slots):
            if slot['state'] != 'Empty':
                acc_cards.append(('ship', i, slot['card']))
        acc_cards.extend([('hand', None, c) for c in accepter.hand])
        if not acc_cards:
            return
        acc_type, acc_idx, demand = random.choice(acc_cards)
        
        # Accept randomly
        if random.random() < 0.5:
            # Remove from proposer
            if offer_type == 'farm':
                proposer.farm_slots[idx].remove(offer)
            elif offer_type == 'ship':
                proposer.ship_slots[idx] = {'state': 'Empty', 'card': None}
            else:
                proposer.hand.remove(offer)
            
            # Remove from accepter
            if acc_type == 'farm':
                accepter.farm_slots[acc_idx].remove(demand)
            elif acc_type == 'ship':
                accepter.ship_slots[acc_idx] = {'state': 'Empty', 'card': None}
            else:
                accepter.hand.remove(demand)
            
            # Add to proposer
            if acc_type == 'farm':
                proposer.farm_slots[acc_idx].append(demand)
            elif acc_type == 'ship':
                if proposer.can_play_ship_card():
                    slot_idx = proposer.get_available_ship_slot()
                    if demand.type == 'Laser':
                        proposer.ship_slots[slot_idx] = {'state': 'Occupied_Laser_Staged', 'card': demand}
                    elif demand.type == 'Shield':
                        proposer.ship_slots[slot_idx] = {'state': 'Occupied_Shield', 'card': demand}
                    else:
                        proposer.hand.append(demand)
                else:
                    proposer.hand.append(demand)
            else:
                proposer.hand.append(demand)
            
            # Add to accepter
            if offer_type == 'farm':
                accepter.farm_slots[idx].append(offer)
            elif offer_type == 'ship':
                if accepter.can_play_ship_card():
                    slot_idx = accepter.get_available_ship_slot()
                    if offer.type == 'Laser':
                        accepter.ship_slots[slot_idx] = {'state': 'Occupied_Laser_Staged', 'card': offer}
                    elif offer.type == 'Shield':
                        accepter.ship_slots[slot_idx] = {'state': 'Occupied_Shield', 'card': offer}
                    else:
                        accepter.hand.append(offer)
                else:
                    accepter.hand.append(offer)
            else:
                accepter.hand.append(offer)

    def run_game(self):
        while not self.game_winner and self.turn_count < 1000:  # Prevent infinite
            self.play_turn()
        return self.game_winner, self.turn_count, self.tie_breaker_triggered, self.stolen_cards

def calculate_std_dev(values):
    """Calculate standard deviation."""
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    return variance ** 0.5

def print_statistics(results):
    """Print comprehensive statistics from simulation results."""
    num_sims = results['num_sims']
    num_players = results['num_players']
    wins_by_bot = results['wins_by_bot']
    game_lengths = results['game_lengths']
    tie_breakers = results['tie_breakers']
    stolen = results['stolen']
    elapsed = results['elapsed_time']
    
    print(f"\n{'='*80}")
    print(f"SPACE GOATS SIMULATION RESULTS")
    print(f"{'='*80}\n")
    
    # Overall stats
    print(f"Games Simulated: {num_sims}")
    print(f"Players per Game: {num_players}")
    print(f"Total Time: {elapsed:.2f} seconds")
    print(f"Average Time per Game: {(elapsed / num_sims):.3f} seconds\n")
    
    # Win rates by bot type
    print("─" * 80)
    print("WIN RATES BY BOT PERSONALITY")
    print("─" * 80)
    
    sorted_bots = sorted(wins_by_bot.items(), key=lambda x: x[1], reverse=True)
    for bot_type, wins in sorted_bots:
        win_pct = (wins / num_sims) * 100
        bar_length = int(win_pct / 2)
        bar = "█" * bar_length + "░" * (50 - bar_length)
        print(f"{bot_type:12} {wins:4d} wins ({win_pct:5.1f}%) {bar}")
    
    expected_pct = 100 / len(sorted_bots)
    print(f"\n(Expected for balanced game: {expected_pct:.1f}% each)")
    
    # Most stolen card type
    print(f"\n{'─' * 80}")
    print("CARD THEFT STATISTICS")
    print("─" * 80)
    
    if stolen:
        sorted_stolen = stolen.most_common()
        print(f"\nTotal lasers fired and connected: {sum(stolen.values())}")
        print("\nCards stolen by type:")
        for card_type, count in sorted_stolen:
            steal_pct = (count / sum(stolen.values())) * 100
            bar_length = int(steal_pct / 2)
            bar = "█" * bar_length + "░" * (50 - bar_length)
            print(f"  {card_type:18} {count:5d} steals ({steal_pct:5.1f}%) {bar}")
    
    # Game length statistics
    print(f"\n{'─' * 80}")
    print("GAME LENGTH STATISTICS (in turns)")
    print("─" * 80)
    
    avg_length = sum(game_lengths) / len(game_lengths)
    min_length = min(game_lengths)
    max_length = max(game_lengths)
    median_length = sorted(game_lengths)[len(game_lengths) // 2]
    sorted_lengths = sorted(game_lengths)
    q1 = sorted_lengths[len(sorted_lengths) // 4]
    q3 = sorted_lengths[3 * len(sorted_lengths) // 4]
    std_dev = calculate_std_dev(game_lengths)
    
    print(f"Average:          {avg_length:7.1f} turns")
    print(f"Median:           {median_length:7} turns")
    print(f"Min:              {min_length:7} turns")
    print(f"Max:              {max_length:7} turns")
    print(f"Q1 (25th %ile):   {q1:7} turns")
    print(f"Q3 (75th %ile):   {q3:7} turns")
    print(f"Std Dev:          {std_dev:7.1f} turns")
    
    # Distribution histogram
    print(f"\nGame Length Distribution (by 5-turn buckets):")
    buckets = defaultdict(int)
    for length in game_lengths:
        bucket = (length // 5) * 5
        buckets[bucket] += 1
    
    for bucket in sorted(buckets.keys()):
        count = buckets[bucket]
        pct = (count / num_sims) * 100
        bar_length = int(pct / 2)
        bar = "█" * bar_length + "░" * (50 - bar_length)
        print(f"  {bucket:3d}-{bucket+4:3d} turns: {count:4d} games ({pct:5.1f}%) {bar}")
    
    # Tie-breaker statistics
    print(f"\n{'─' * 80}")
    print("TIE-BREAKER STATISTICS")
    print("─" * 80)
    print(f"Tie-breaker triggered: {tie_breakers} times ({(tie_breakers/num_sims)*100:.2f}%)")
    
    # Game balance analysis
    print(f"\n{'─' * 80}")
    print("GAME BALANCE ANALYSIS")
    print("─" * 80)
    
    win_pcts = [(bot, (wins / num_sims) * 100) for bot, wins in wins_by_bot.items()]
    avg_win_pct = sum(pct for _, pct in win_pcts) / len(win_pcts)
    max_deviation = max(abs(pct - avg_win_pct) for _, pct in win_pcts)
    
    print(f"\nExpected win rate per bot: {avg_win_pct:.2f}%")
    print(f"Max deviation from average:   {max_deviation:.2f}%")
    
    if max_deviation < 5:
        balance = "EXCELLENT - Very balanced"
    elif max_deviation < 10:
        balance = "GOOD - Reasonably balanced"
    elif max_deviation < 15:
        balance = "FAIR - Some balance issues"
    else:
        balance = "POOR - Significant imbalance"
    
    print(f"Balance Assessment:           {balance}")
    
    # Footer
    print(f"\n{'='*80}\n")

def run_simulations(num_games, num_players):
    import time
    start_time = time.time()
    
    stats = {
        'total_turns': 0,
        'wins': Counter(),
        'tie_breakers': 0,
        'stolen': Counter(),
        'game_lengths': []
    }
    
    for _ in range(num_games):
        game = Game(num_players)
        winner, turns, tie, stolen = game.run_game()
        stats['total_turns'] += turns
        stats['game_lengths'].append(turns)
        if winner:
            stats['wins'][winner.bot_type] += 1
        stats['tie_breakers'] += 1 if tie else 0
        for s in stolen:
            stats['stolen'][s] += 1
    
    elapsed = time.time() - start_time
    
    results = {
        'num_sims': num_games,
        'num_players': num_players,
        'wins_by_bot': stats['wins'],
        'game_lengths': stats['game_lengths'],
        'tie_breakers': stats['tie_breakers'],
        'stolen': stats['stolen'],
        'elapsed_time': elapsed
    }
    
    print_statistics(results)

if __name__ == "__main__":
    run_simulations(1000, 2)