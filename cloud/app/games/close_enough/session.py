import asyncio
from game import CloseEnoughGame
from models import Phase

class GameSession:
    def __init__(self, manager, players):
        
        self.manager = manager       # WebSocket manager
        self.game = CloseEnoughGame(players)  # game logic
        self.round = 1

    async def start(self):
        """Start the game loop"""
        self.game.phase = Phase.START
        await self.run_loop()

    async def run_loop(self):
        """Main async game loop"""
        while not self.game.game_over:
            if self.game.phase == Phase.START:
                await self.start_phase()
            elif self.game.phase == Phase.LABEL:
                await self.label_phase()
            elif self.game.phase == Phase.DRAW:
                await self.draw_phase()
            elif self.game.phase == Phase.VOTING:
                await self.voting_phase()
            elif self.game.phase == Phase.RESULTS:
                await self.results_phase()
            elif self.game.phase == Phase.END:
                await self.end_phase()

    # --- Phase handlers ---
    async def start_phase(self):
        # players can start the first phase (labeling or drawing)
        if self.game.start_labels:
            self.game.phase = Phase.LABEL
        else:
            self.game.phase = Phase.DRAW

    async def label_phase(self):
        # LABEL to DRAW or VOTE
        if not self.game.start_labels and self.game.round == self.game.num_rounds:
            self.game.phase = Phase.VOTING
        else:
            self.game.phase = Phase.DRAW
            
    async def draw_phase(self):
        # DRAW TO LABEL or VOTE
        if self.game.start_labels and self.game.round == self.game.num_rounds:
            self.game.phase = Phase.VOTING
        else:
            self.game.phase = Phase.DRAW

    async def voting_phase(self):
        self.game.phase = Phase.VOTING
        await self.manager.broadcast({
            "type": "phase",
            "phase": "VOTING"
        })

        for entry in self.game.entries:
            # vote_on(entry)
            pass

        self.game.phase = Phase.RESULTS

    async def results_phase(self):
        # Show voting results
        self.round += 1
        self.game.phase = Phase.END

    async def end_phase(self):
        # End game panel
        self.game.game_over = True
        await self.manager.broadcast({"type": "end"})
