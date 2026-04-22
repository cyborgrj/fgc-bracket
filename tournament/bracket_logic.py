"""
Double elimination bracket generation logic.

Supports 4-32 players with proper seeding, byes, winners bracket,
losers bracket, and grand final (with reset).
"""
import math
import random
from django.db import models as db_models
from .models import Tournament, Player, Match


def next_power_of_2(n):
    """Return the smallest power of 2 >= n."""
    return 1 << (n - 1).bit_length()


def generate_seeded_positions(size):
    """
    Generate standard tournament seeding for a bracket of given size.
    Returns a list of (seed1, seed2) tuples for each match in round 1.
    E.g. for size=8: [(1,8), (4,5), (2,7), (3,6)]
    """
    if size == 1:
        return [1]
    if size == 2:
        return [(1, 2)]

    # Recursively build the bracket
    half = size // 2
    top_half = generate_seeded_positions(half)

    result = []
    for match in top_half:
        if isinstance(match, tuple):
            s1, s2 = match
        else:
            s1 = match
            s2 = size + 1 - s1

        # Each seed in upper bracket is paired with its complement
        result.append((s1, size + 1 - s1))
        result.append((s2, size + 1 - s2))

    return result


def generate_bracket(tournament, randomize_seeding=True):
    """
    Main entry point for generating the entire double-elimination bracket.
    randomize_seeding: if True, shuffles players. If False, keeps order as created.
    """
    players = list(tournament.players.all())
    num_players = len(players)

    if num_players < 4:
        raise ValueError("São necessários pelo menos 4 jogadores")
    if num_players > 32:
        raise ValueError("Máximo de 32 jogadores permitidos")

    # Shuffle for random seeding if requested
    if randomize_seeding:
        random.shuffle(players)

    # Assign seeds
    for i, player in enumerate(players):
        player.seed = i + 1
        player.save()

    bracket_size = next_power_of_2(num_players)
    num_byes = bracket_size - num_players
    num_winners_rounds = int(math.log2(bracket_size))

    # =========================================================
    # STEP 1: Create Winners Bracket matches
    # =========================================================
    winners_matches = {}  # (round, position) -> Match

    # Generate seeded matchups for round 1
    seeded_matchups = generate_seeded_positions(bracket_size)

    # Round 1 of winners
    for pos, (seed1, seed2) in enumerate(seeded_matchups):
        p1 = players[seed1 - 1] if seed1 <= num_players else None
        p2 = players[seed2 - 1] if seed2 <= num_players else None

        match = Match.objects.create(
            tournament=tournament,
            bracket_side='winners',
            round_number=1,
            position=pos,
            player1=p1,
            player2=p2,
            match_label=f"WR1-M{pos + 1}",
        )
        winners_matches[(1, pos)] = match

    # Create remaining winners rounds
    for rnd in range(2, num_winners_rounds + 1):
        matches_in_round = bracket_size // (2 ** rnd)
        for pos in range(matches_in_round):
            label = f"WR{rnd}-M{pos + 1}"
            if rnd == num_winners_rounds:
                label = "Final da Winners"

            match = Match.objects.create(
                tournament=tournament,
                bracket_side='winners',
                round_number=rnd,
                position=pos,
                match_label=label,
            )
            winners_matches[(rnd, pos)] = match

    # Link winners bracket matches (winner advances)
    for rnd in range(1, num_winners_rounds):
        matches_in_round = bracket_size // (2 ** rnd)
        for pos in range(matches_in_round):
            current = winners_matches[(rnd, pos)]
            next_match = winners_matches[(rnd + 1, pos // 2)]
            current.winner_next_match = next_match
            current.winner_next_slot = 'player1' if pos % 2 == 0 else 'player2'
            current.save()

    # =========================================================
    # STEP 2: Create Losers Bracket matches
    # =========================================================
    losers_matches = {}  # (round, position) -> Match

    # Losers bracket has (num_winners_rounds - 1) * 2 rounds
    # Pattern: odd rounds are "reduction" (losers play losers), 
    #          even rounds are "dropout" (survivors face new dropouts from winners)
    # But the first losers round receives dropouts from WR1
    
    num_losers_rounds = (num_winners_rounds - 1) * 2

    for lr in range(1, num_losers_rounds + 1):
        # Calculate matches in this losers round
        if lr == 1:
            matches_in_round = bracket_size // 4  # Half of WR1 losers pair up
        elif lr == 2:
            matches_in_round = bracket_size // 4  # LR1 winners vs WR2 losers
        else:
            # After LR2, the pattern continues:
            # Odd rounds: halve the previous round
            # Even rounds: same count (new dropouts come in)
            prev_count = len([k for k in losers_matches if k[0] == lr - 1])
            if lr % 2 == 1:
                matches_in_round = prev_count // 2
            else:
                matches_in_round = prev_count  # same as previous odd round... 
                # Actually dropouts from winners match the count
                matches_in_round = prev_count

        for pos in range(matches_in_round):
            label = f"LR{lr}-M{pos + 1}"
            if lr == num_losers_rounds:
                label = "Final da Losers"

            match = Match.objects.create(
                tournament=tournament,
                bracket_side='losers',
                round_number=lr,
                position=pos,
                match_label=label,
            )
            losers_matches[(lr, pos)] = match

    # Link losers bracket internally (winner advances within losers)
    for lr in range(1, num_losers_rounds):
        current_matches = [(k, v) for k, v in losers_matches.items() if k[0] == lr]
        next_matches = [(k, v) for k, v in losers_matches.items() if k[0] == lr + 1]

        if lr % 2 == 1 and lr < num_losers_rounds:
            # Odd round → next even round: winner goes to same position (paired with dropout)
            for (_, pos), match in current_matches:
                if (lr + 1, pos) in losers_matches:
                    next_match = losers_matches[(lr + 1, pos)]
                    match.winner_next_match = next_match
                    match.winner_next_slot = 'player1'
                    match.save()
        elif lr % 2 == 0 and lr < num_losers_rounds:
            # Even round → next odd round: pairs of winners face each other
            for (_, pos), match in current_matches:
                next_pos = pos // 2
                if (lr + 1, next_pos) in losers_matches:
                    next_match = losers_matches[(lr + 1, next_pos)]
                    match.winner_next_match = next_match
                    match.winner_next_slot = 'player1' if pos % 2 == 0 else 'player2'
                    match.save()

    # =========================================================
    # STEP 3: Link Winners losers to Losers bracket (dropout mapping)
    # =========================================================
    
    # WR1 losers → LR1 (pair them up)
    wr1_matches = sorted(
        [(k, v) for k, v in winners_matches.items() if k[0] == 1],
        key=lambda x: x[0][1]
    )
    for i in range(0, len(wr1_matches), 2):
        lr_pos = i // 2
        if (1, lr_pos) in losers_matches:
            wr1_matches[i][1].loser_next_match = losers_matches[(1, lr_pos)]
            wr1_matches[i][1].loser_next_slot = 'player1'
            wr1_matches[i][1].save()

            if i + 1 < len(wr1_matches):
                wr1_matches[i + 1][1].loser_next_match = losers_matches[(1, lr_pos)]
                wr1_matches[i + 1][1].loser_next_slot = 'player2'
                wr1_matches[i + 1][1].save()

    # WR2+ losers → LR even rounds (dropout rounds)
    # WR2 losers → LR2, WR3 losers → LR4, WR4 losers → LR6, etc.
    for wr_rnd in range(2, num_winners_rounds + 1):
        lr_rnd = (wr_rnd - 1) * 2  # WR2→LR2, WR3→LR4, WR4→LR6
        wr_round_matches = sorted(
            [(k, v) for k, v in winners_matches.items() if k[0] == wr_rnd],
            key=lambda x: x[0][1]
        )
        for (_, pos), match in wr_round_matches:
            # Reverse the mapping for dropout rounds to create crossover
            # This prevents rematches: use reverse order
            reversed_pos = len(wr_round_matches) - 1 - pos
            if (lr_rnd, reversed_pos) in losers_matches:
                match.loser_next_match = losers_matches[(lr_rnd, reversed_pos)]
                match.loser_next_slot = 'player2'
                match.save()

    # =========================================================
    # STEP 4: Grand Final
    # =========================================================
    gf = Match.objects.create(
        tournament=tournament,
        bracket_side='grand_final',
        round_number=1,
        position=0,
        match_label='Grande Final',
    )

    gf_reset = Match.objects.create(
        tournament=tournament,
        bracket_side='grand_final',
        round_number=2,
        position=0,
        match_label='Reset da Grande Final',
        is_reset=True,
    )

    # Link Winners Final winner → GF player1
    winners_final = winners_matches[(num_winners_rounds, 0)]
    winners_final.winner_next_match = gf
    winners_final.winner_next_slot = 'player1'
    winners_final.save()

    # Link Losers Final winner → GF player2
    if (num_losers_rounds, 0) in losers_matches:
        losers_final = losers_matches[(num_losers_rounds, 0)]
        losers_final.winner_next_match = gf
        losers_final.winner_next_slot = 'player2'
        losers_final.save()

    # Link Winners Final loser → Losers bracket
    # Winners Final loser goes to Losers Final
    if (num_losers_rounds, 0) in losers_matches:
        losers_final = losers_matches[(num_losers_rounds, 0)]
        winners_final.loser_next_match = losers_final
        winners_final.loser_next_slot = 'player2'
        winners_final.save()

    # GF → GF Reset
    gf.winner_next_match = gf_reset
    gf.winner_next_slot = 'player1'  # Will be used only if losers side wins
    gf.save()

    # =========================================================
    # STEP 5: Process byes (auto-advance players with no opponent)
    # =========================================================
    process_byes(tournament)

    # Update tournament status
    tournament.status = 'in_progress'
    tournament.save()

    # Update match statuses
    update_match_statuses(tournament)


def process_byes(tournament):
    """Auto-advance players who got a bye in round 1."""
    bye_matches = Match.objects.filter(
        tournament=tournament,
        bracket_side='winners',
        round_number=1,
    )

    for match in bye_matches:
        if match.player1 and not match.player2:
            # Player 1 gets a bye
            match.winner = match.player1
            match.player1_score = 0
            match.player2_score = 0
            match.status = 'completed'
            match.save()
            advance_winner(match)
        elif match.player2 and not match.player1:
            # Player 2 gets a bye
            match.winner = match.player2
            match.player1_score = 0
            match.player2_score = 0
            match.status = 'completed'
            match.save()
            advance_winner(match)
        elif not match.player1 and not match.player2:
            # Double bye - just mark completed
            match.status = 'completed'
            match.save()


def advance_winner(match):
    """Advance the winner to the next match and send loser to losers bracket."""
    if not match.winner:
        return

    # Advance winner
    if match.winner_next_match:
        next_match = match.winner_next_match
        if match.winner_next_slot == 'player1':
            next_match.player1 = match.winner
        else:
            next_match.player2 = match.winner
        next_match.save()

    # Send loser to losers bracket
    loser = match.player1 if match.winner == match.player2 else match.player2

    if loser and match.loser_next_match:
        next_match = match.loser_next_match
        if match.loser_next_slot == 'player1':
            next_match.player1 = loser
        else:
            next_match.player2 = loser
        next_match.save()


def submit_match_result(match, player1_score, player2_score):
    """Submit a result for a match and advance players."""
    if match.status == 'completed':
        raise ValueError("A partida já foi concluída")

    if not match.player1 or not match.player2:
        raise ValueError("Ambos os jogadores devem estar definidos antes de informar um resultado")

    max_wins = match.max_wins

    # Validate scores
    if player1_score == player2_score:
        raise ValueError("Os placares não podem terminar empatados")
    if max(player1_score, player2_score) != max_wins:
        raise ValueError(f"O vencedor deve ter exatamente {max_wins} vitórias (Formato FT{match.max_wins})")
    if min(player1_score, player2_score) < 0:
        raise ValueError("Os placares não podem ser negativos")
    if min(player1_score, player2_score) >= max_wins:
        raise ValueError(f"Ambos os jogadores não podem atingir {max_wins} vitórias")

    match.player1_score = player1_score
    match.player2_score = player2_score

    if player1_score > player2_score:
        match.winner = match.player1
    else:
        match.winner = match.player2

    match.status = 'completed'
    match.save()

    # Handle Grand Final special logic
    if match.bracket_side == 'grand_final' and not match.is_reset:
        # Check if the losers side player won (player2 is from losers bracket)
        if match.winner == match.player2:
            # Losers side won → need reset match
            reset_match = Match.objects.get(
                tournament=match.tournament,
                bracket_side='grand_final',
                is_reset=True,
            )
            reset_match.player1 = match.player1  # Winners side player
            reset_match.player2 = match.player2  # Losers side player
            reset_match.status = 'ready'
            reset_match.save()
        else:
            # Winners side won → tournament over
            match.tournament.status = 'completed'
            match.tournament.save()
            # Mark reset match as not needed
            try:
                reset_match = Match.objects.get(
                    tournament=match.tournament,
                    bracket_side='grand_final',
                    is_reset=True,
                )
                reset_match.status = 'completed'
                reset_match.match_label = 'Reset da Grande Final (Não Necessário)'
                reset_match.save()
            except Match.DoesNotExist:
                pass
        return

    if match.bracket_side == 'grand_final' and match.is_reset:
        # Reset match completed → tournament over
        match.tournament.status = 'completed'
        match.tournament.save()
        return

    # Standard advancement
    advance_winner(match)

    # Check for auto-advances in losers bracket (when opponent had a bye/no opponent)
    check_auto_advances(match.tournament)

    # Update statuses
    update_match_statuses(match.tournament)


def check_auto_advances(tournament):
    """Check for matches where one player has advanced but the other slot will never be filled."""
    changed = True
    while changed:
        changed = False
        pending_matches = Match.objects.filter(
            tournament=tournament,
            status__in=['pending', 'ready'],
        )
        for match in pending_matches:
            # Check if this match has exactly one player and all feeder matches are complete
            if match.player1 and not match.player2:
                feeders = Match.objects.filter(
                    tournament=tournament,
                    winner_next_match=match,
                    winner_next_slot='player2',
                    status__in=['pending', 'ready'],
                )
                loser_feeders = Match.objects.filter(
                    tournament=tournament,
                    loser_next_match=match,
                    loser_next_slot='player2',
                    status__in=['pending', 'ready'],
                )
                if not feeders.exists() and not loser_feeders.exists():
                    # Check if all feeders for player2 are completed
                    all_feeders_done = not Match.objects.filter(
                        tournament=tournament,
                    ).filter(
                        db_models.Q(winner_next_match=match, winner_next_slot='player2') |
                        db_models.Q(loser_next_match=match, loser_next_slot='player2')
                    ).filter(status__in=['pending', 'ready']).exists()

                    if all_feeders_done:
                        # Auto-advance
                        match.winner = match.player1
                        match.status = 'completed'
                        match.save()
                        advance_winner(match)
                        changed = True

            elif match.player2 and not match.player1:
                all_feeders_done = not Match.objects.filter(
                    tournament=tournament,
                ).filter(
                    db_models.Q(winner_next_match=match, winner_next_slot='player1') |
                    db_models.Q(loser_next_match=match, loser_next_slot='player1')
                ).filter(status__in=['pending', 'ready']).exists()

                if all_feeders_done:
                    match.winner = match.player2
                    match.status = 'completed'
                    match.save()
                    advance_winner(match)
                    changed = True


def update_match_statuses(tournament):
    """Update match statuses based on player availability."""
    from django.db import models as db_models

    matches = Match.objects.filter(tournament=tournament)
    for match in matches:
        if match.status == 'completed':
            continue
        if match.player1 and match.player2:
            match.status = 'ready'
        else:
            match.status = 'pending'
        match.save()
