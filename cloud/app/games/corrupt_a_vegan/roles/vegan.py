from roles_base import RoleLogicBase

class VeganLogic(RoleLogicBase):
    def public_action(self, game):
        game.veto_votes()
