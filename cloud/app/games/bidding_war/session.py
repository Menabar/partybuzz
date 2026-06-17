import asyncio
import json
import time
from .game import BiddingWarGame, VEHICLES, VEHICLE_EMOJIS, PEA_SHOOTER
from .models import Player, Phase
from phone_ui.screens import send_screen, send_data


class GameSession:
    def __init__(self, manager, players):
        self.manager = manager
        self.game = BiddingWarGame(players)
        self.started = False

    async def start(self):
        if self.started:
            print("[bidding_war] start() called but already started, ignoring")
            return
        self.started = True
        print(f"[bidding_war] Game starting with {len(self.game.players)} players")
        await self.run_loop()

    async def run_loop(self):
        print("[bidding_war] Entering game loop")

        # Phase 1: Auction (6 rounds)
        while not self.game.auction_complete:
            self.game.start_round()
            print(f"[bidding_war] === ROUND {self.game.round} ===")

            await self.card_reveal_phase()
            await self.insider_claim_phase()
            await self.bidding_phase()
            result = await self.bid_reveal_phase()
            await self.card_flip_phase(result)

            self.game.check_auction_over()

        # Phase 2: Vehicle Select
        await self.vehicle_select_phase()

        # Phase 3: Battle
        self.game.init_battle()
        await self.battle_phase()

        await self.end_phase()
        print("[bidding_war] Game loop ended")

    # --- Auction Phase Methods ---

    async def card_reveal_phase(self):
        self.game.phase = Phase.CARD_REVEAL
        card = self.game.current_card
        insider = self.game.select_insider()
        print(f"[bidding_war] Weapon: {card['name']} ({card['face_value']}pts, real={card['is_real']}), Insider: {insider.name}")

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "CARD_REVEAL",
            "round": self.game.round,
            "total_rounds": self.game.num_rounds,
            "card_value": card["face_value"],
            "weapon_name": card["name"],
            "weapon_emoji": card.get("emoji", "?"),
            "players": [p.to_dict() for p in self.game.players],
        })

        is_real = card["is_real"]
        if is_real:
            truth_text = f"REAL — {card['name']} ({card['face_value']}pts)"
        else:
            truth_text = f"DUD — This {card['name']} is fake!"
        truth_class = "real" if is_real else "bomb"
        await send_screen(self.manager, insider.id, "bidding_war/insider", {
            "round": str(self.game.round),
            "truth_text": truth_text,
            "truth_class": truth_class,
        })

        for player in self.game.players:
            if player.id == insider.id:
                continue
            await send_screen(self.manager, player.id, "bidding_war/waiting", {
                "round": str(self.game.round),
                "total_rounds": str(self.game.num_rounds),
                "card_value": str(card["face_value"]),
                "coins": str(player.coins),
                "points": str(player.points),
                "status_text": "The Insider is deciding...",
            })

        await asyncio.sleep(2)

    async def insider_claim_phase(self):
        self.game.phase = Phase.INSIDER_CLAIM
        insider = self.game.get_insider()
        print(f"[bidding_war] Waiting for Insider claim from {insider.name}...")

        timeout = 150
        while self.game.insider_claim is None and timeout > 0:
            await asyncio.sleep(0.1)
            timeout -= 1

        if self.game.insider_claim is None:
            default_claim = "REAL" if self.game.current_card["is_real"] else "BOMB"
            self.game.insider_claim = default_claim
            print(f"[bidding_war] Insider timed out, defaulting to truth: {default_claim}")
        else:
            print(f"[bidding_war] Insider claimed: {self.game.insider_claim}")

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "INSIDER_CLAIM",
            "round": self.game.round,
            "insider_name": insider.name,
            "insider_avatar": insider.avatar,
            "claim": self.game.insider_claim,
            "players": [p.to_dict() for p in self.game.players],
        })

        await asyncio.sleep(3)

    async def bidding_phase(self):
        self.game.phase = Phase.BIDDING
        insider = self.game.get_insider()
        claim_color = "#4cff4c" if self.game.insider_claim == "REAL" else "#ff4c4c"

        for player in self.game.players:
            await send_screen(self.manager, player.id, "bidding_war/bidding", {
                "round": str(self.game.round),
                "card_value": str(self.game.current_card["face_value"]),
                "insider_name": insider.name,
                "insider_claim": self.game.insider_claim,
                "claim_color": claim_color,
                "coins": str(player.coins),
                "points": str(player.points),
                "max_bid": str(player.coins),
            })

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "BIDDING",
            "round": self.game.round,
            "card_value": self.game.current_card["face_value"],
            "insider_name": insider.name,
            "insider_claim": self.game.insider_claim,
            "players": [p.to_dict() for p in self.game.players],
        })

        print(f"[bidding_war] Waiting for {len(self.game.players)} bids...")
        timeout = 150
        while not self.game.all_bids_in() and timeout > 0:
            await asyncio.sleep(0.1)
            timeout -= 1

        for p in self.game.players:
            if p.current_bid is None:
                self.game.place_bid(p.id, 0)
                print(f"[bidding_war] {p.name} timed out, defaulting to 0")

        bids_in = sum(1 for p in self.game.players if p.current_bid is not None)
        print(f"[bidding_war] All bids in: {bids_in}/{len(self.game.players)}")

    async def bid_reveal_phase(self):
        self.game.phase = Phase.BID_REVEAL
        result = self.game.resolve_bids()

        bids = [
            {
                "name": p.name,
                "avatar": p.avatar,
                "bid": p.current_bid,
                "is_insider": p.is_insider,
            }
            for p in self.game.players
        ]
        bids.sort(key=lambda b: b["bid"], reverse=True)

        print(f"[bidding_war] Bids: {[(b['name'], b['bid']) for b in bids]}")
        print(f"[bidding_war] Winner: {result['winner_name']} with bid {result['bid']}")

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "BID_REVEAL",
            "round": self.game.round,
            "bids": bids,
            "winner_name": result["winner_name"],
            "winner_bid": result["bid"],
            "players": [p.to_dict() for p in self.game.players],
        })

        await asyncio.sleep(3)
        return result

    async def card_flip_phase(self, result):
        self.game.phase = Phase.CARD_FLIP

        print(f"[bidding_war] Card flip: is_real={result['is_real']}, "
              f"{result['winner_name']} gets {result['weapon_name']}")

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "CARD_FLIP",
            "round": self.game.round,
            "is_real": result["is_real"],
            "card_value": result["card_value"],
            "weapon_name": result["weapon_name"],
            "winner_name": result["winner_name"],
            "points_change": result["points_change"],
            "players": [p.to_dict() for p in self.game.players],
        })

        standings = self.game.get_standings()
        standings_json = json.dumps([
            {"name": p.name, "avatar": p.avatar, "inventory_size": len(p.inventory), "coins": p.coins}
            for p in standings
        ])
        result_class = "prize" if result["is_real"] else "bomb"
        if result["is_real"]:
            result_text = f"Won: {result['weapon_name']}!"
        else:
            result_text = f"Won a DUD {result['weapon_name']}!"

        for player in self.game.players:
            await send_screen(self.manager, player.id, "bidding_war/result", {
                "round": str(self.game.round),
                "winner_name": result["winner_name"],
                "winner_bid": str(result["bid"]),
                "result_class": result_class,
                "result_text": result_text,
                "standings_json": standings_json,
            })

        await asyncio.sleep(4)

    # --- Vehicle Select Phase ---

    async def vehicle_select_phase(self):
        self.game.phase = Phase.VEHICLE_SELECT
        print("[bidding_war] === VEHICLE SELECT ===")

        vehicles_json = json.dumps([
            {
                "key": k,
                "hp": v["hp"],
                "speed": v["speed"],
                "desc": v["desc"],
                "emoji": VEHICLE_EMOJIS.get(k, "?"),
            }
            for k, v in VEHICLES.items()
        ])

        for player in self.game.players:
            inventory_json = json.dumps([
                {"name": w["name"], "emoji": w.get("emoji", "?")}
                for w in player.inventory
            ])
            await send_screen(self.manager, player.id, "bidding_war/vehicle_select", {
                "vehicles_json": vehicles_json,
                "inventory_json": inventory_json,
            })

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "VEHICLE_SELECT",
            "players": [p.to_dict() for p in self.game.players],
        })

        timeout = 150
        while not self.game.all_vehicles_in() and timeout > 0:
            await asyncio.sleep(0.1)
            timeout -= 1

        for p in self.game.players:
            if p.vehicle is None:
                p.vehicle = "tank"
                print(f"[bidding_war] {p.name} timed out, defaulting to tank")
            else:
                print(f"[bidding_war] {p.name} chose: {p.vehicle}")

        await asyncio.sleep(2)

    # --- Battle Phase ---

    async def battle_phase(self):
        self.game.phase = Phase.BATTLE
        print("[bidding_war] === BATTLE START ===")

        for player in self.game.players:
            weapons_for_phone = []
            for i, w in enumerate(player.inventory):
                weapons_for_phone.append({
                    "index": i,
                    "name": w["name"],
                    "emoji": w.get("emoji", "?"),
                    "used": False,
                })
            await send_screen(self.manager, player.id, "bidding_war/battle", {
                "weapons_json": json.dumps(weapons_for_phone),
                "vehicle": player.vehicle,
                "vehicle_emoji": VEHICLE_EMOJIS.get(player.vehicle, "?"),
                "hp": str(player.hp),
                "max_hp": str(player.max_hp),
            })

        while not self.game.game_over:
            events = self.game.tick()
            self.game.check_battle_over()
            state = self.game.get_battle_state()

            await self.manager.send("tv", {
                "type": "game_state",
                **state,
            })

            for player in self.game.players:
                await send_data(self.manager, player.id, {
                    "hp": round(player.hp),
                    "max_hp": player.max_hp,
                    "alive": player.alive,
                    "time_left": round(self.game.time_left(), 1),
                    "shield": player.shield_active,
                    "stunned": time.time() < player.stunned_until,
                    "inventory": [
                        {"index": i, "used": w.get("used", False)}
                        for i, w in enumerate(player.inventory)
                    ],
                })

            for event in events:
                if event.get("event") == "dud_fired":
                    print(f"[bidding_war] DUD! Player {event['player_id']} took {event['damage']} self-damage!")
                elif event.get("event") == "mine_triggered":
                    print(f"[bidding_war] MINE! Player {event['player_id']} hit a mine!")

            await asyncio.sleep(0.15)

        print(f"[bidding_war] Battle over! Winner: {self.game.winner}")

    # --- End Phase ---

    async def end_phase(self):
        print(f"[bidding_war] === GAME END ===")
        print(f"[bidding_war] Winner: {self.game.winner}")

        all_players = []
        for p in self.game.players:
            pd = p.to_dict()
            pd["weapons_used"] = p.weapons_used
            print(f"[bidding_war]   {p.name}: {round(p.hp)}hp, {p.weapons_used} weapons used, vehicle={p.vehicle}")
            all_players.append(pd)

        all_players.sort(key=lambda p: (p["alive"], p["hp"]), reverse=True)

        await self.manager.send("tv", {
            "type": "game_end",
            "winner": self.game.winner,
            "players": all_players,
        })

        players_json = json.dumps(all_players)
        for player in self.game.players:
            await send_screen(self.manager, player.id, "end", {
                "winner": self.game.winner,
                "players_json": players_json,
            })

        print("[bidding_war] Game complete")

    # --- Message Handler ---

    async def handle_player_message(self, player_id, msg):
        msg_type = msg.get("type")

        if msg_type == "claim":
            claim = msg.get("claim")
            try:
                self.game.set_claim(player_id, claim)
                print(f"[bidding_war] Insider claim received: {claim}")
            except ValueError as e:
                print(f"[bidding_war] Invalid claim from {player_id}: {e}")

        elif msg_type == "bid":
            amount = msg.get("amount", 0)
            try:
                self.game.place_bid(player_id, amount)
                player = next(p for p in self.game.players if p.id == player_id)
                print(f"[bidding_war] Bid: {player.name} -> {amount} coins")

                await send_screen(self.manager, player_id, "bidding_war/waiting", {
                    "round": str(self.game.round),
                    "total_rounds": str(self.game.num_rounds),
                    "card_value": str(self.game.current_card["face_value"]),
                    "coins": str(player.coins),
                    "points": str(player.points),
                    "status_text": f"Bid placed: {amount} coins. Waiting for others...",
                })
            except ValueError as e:
                print(f"[bidding_war] Invalid bid from {player_id}: {e}")

        elif msg_type == "select_vehicle":
            vehicle = msg.get("vehicle", "tank")
            try:
                self.game.set_vehicle(player_id, vehicle)
                player = next(p for p in self.game.players if p.id == player_id)
                print(f"[bidding_war] Vehicle select: {player.name} -> {vehicle}")
            except ValueError as e:
                print(f"[bidding_war] Invalid vehicle from {player_id}: {e}")

        elif msg_type == "direction":
            player = next((p for p in self.game.players if p.id == player_id), None)
            if player and player.alive:
                direction = msg.get("dir", "")
                self.game.set_direction(player, direction)

        elif msg_type == "fire":
            weapon_index = msg.get("weapon_index", -1)
            result = self.game.fire_weapon(player_id, weapon_index)
            if result:
                event_type = result.get("event")
                player = next((p for p in self.game.players if p.id == player_id), None)
                if event_type == "dud_fired" and player:
                    print(f"[bidding_war] DUD! {player.name} fired a dud weapon!")
