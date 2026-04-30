from otree.api import *
import random


doc = """
Experiment: Incentive size and contract framing.
Participants choose effort under bonus or penalty contracts across 10 rounds.
"""


class C(BaseConstants):
    NAME_IN_URL = 'incentive_size'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 10

    BASE_WAGE = 10
    INCENTIVE_SIZES = [2, 6, 10]


class Subsession(BaseSubsession):
    pass


def creating_session(subsession):
    for player in subsession.get_players():

        # Randomly assign contract frame once per participant
        if 'frame' not in player.participant.vars:
            player.participant.vars['frame'] = random.choice(['bonus', 'penalty'])

        player.frame = player.participant.vars['frame']

        # Randomly assign incentive size each round
        player.incentive_size = random.choice(C.INCENTIVE_SIZES)

        # Set wages
        player.base_wage = C.BASE_WAGE
        player.starting_wage = C.BASE_WAGE


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    frame = models.StringField()
    incentive_size = models.IntegerField()
    base_wage = models.IntegerField()
    starting_wage = models.IntegerField()

    effort = models.IntegerField(
        label="Choose your effort level:",
        choices=list(range(1, 14)),
        widget=widgets.RadioSelect,
    )

    expected_disappointment = models.IntegerField(
        label="How disappointed would you feel if the outcome is LOW?",
        choices=list(range(1, 14)),
        widget=widgets.RadioSelect,
    )

    fairness = models.IntegerField(
        label="How fair is this employment contract?",
        choices=list(range(1, 14)),
        widget=widgets.RadioSelect,
    )

    effort_cost = models.FloatField()
    success_probability = models.IntegerField()
    outcome = models.StringField()
    draw = models.IntegerField()
    round_earnings = models.FloatField()


class MyPage(Page):
    form_model = 'player'
    form_fields = ['effort', 'expected_disappointment', 'fairness']

    @staticmethod
    def vars_for_template(player):
        effort_table = []
        for effort in range(1, 14):
            high_prob = 25 + effort * 5
            effort_table.append(
                dict(
                    level=effort,
                    cost=effort * 0.50,
                    high_prob=high_prob,
                    low_prob=100 - high_prob,
                )
            )

        return dict(
            effort_table=effort_table,
        )

    @staticmethod
    def before_next_page(player, timeout_happened):
        player.effort_cost = player.effort * 0.50
        player.success_probability = 25 + player.effort * 5

        player.draw = random.randint(1, 100)

        if player.draw <= player.success_probability:
            player.outcome = 'HIGH'
        else:
            player.outcome = 'LOW'

        if player.frame == 'bonus':
            if player.outcome == 'HIGH':
                player.round_earnings = (
                        player.base_wage
                        + player.incentive_size
                        - player.effort_cost
                )
            else:
                player.round_earnings = (
                        player.base_wage
                        - player.effort_cost
                )

        if player.frame == 'penalty':
            if player.outcome == 'HIGH':
                player.round_earnings = (
                        player.starting_wage
                        - player.effort_cost
                )
            else:
                player.round_earnings = (
                        player.starting_wage
                        - player.incentive_size
                        - player.effort_cost
                )

        # Pay only one randomly selected round at the end
        if player.round_number == C.NUM_ROUNDS:
            pay_round = random.randint(1, C.NUM_ROUNDS)
            player.participant.vars['pay_round'] = pay_round

            selected_round = player.in_round(pay_round)
            player.payoff = cu(selected_round.round_earnings)


class Results(Page):
    pass


class FinalResults(Page):
    @staticmethod
    def is_displayed(player):
        return player.round_number == C.NUM_ROUNDS

    @staticmethod
    def vars_for_template(player):
        pay_round = player.participant.vars['pay_round']
        paid_round = player.in_round(pay_round)

        total_earnings = sum(
            p.round_earnings for p in player.in_all_rounds()
        )

        return dict(
            pay_round=pay_round,
            paid_round=paid_round,
            total_earnings=total_earnings,
            final_payment=player.payoff,
        )


page_sequence = [MyPage, Results, FinalResults]
