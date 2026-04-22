from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Tournament, Player, Match
from .bracket_logic import generate_bracket, submit_match_result
import json


def index(request):
    """Homepage — list all tournaments."""
    tournaments = Tournament.objects.all()
    return render(request, 'tournament/index.html', {'tournaments': tournaments})


def create_tournament(request):
    """Create a new tournament with player names."""
    if request.method == 'POST':
        name = request.POST.get('tournament_name', '').strip()
        if not name:
            return render(request, 'tournament/create.html', {
                'error': 'O nome do torneio é obrigatório',
                'min_players': 4,
                'max_players': 32,
            })

        # Collect player names
        player_names = []
        for key, value in request.POST.items():
            if key.startswith('player_') and value.strip():
                player_names.append(value.strip())

        if len(player_names) < 4:
            return render(request, 'tournament/create.html', {
                'error': 'São necessários pelo menos 4 jogadores',
                'tournament_name': name,
                'min_players': 4,
                'max_players': 32,
            })

        if len(player_names) > 32:
            return render(request, 'tournament/create.html', {
                'error': 'Máximo de 32 jogadores permitidos',
                'tournament_name': name,
                'min_players': 4,
                'max_players': 32,
            })

        # Check for duplicate names
        if len(player_names) != len(set(player_names)):
            return render(request, 'tournament/create.html', {
                'error': 'Os nomes dos jogadores devem ser únicos',
                'tournament_name': name,
                'min_players': 4,
                'max_players': 32,
            })

        # Create tournament and players
        format_type = request.POST.get('format_type', 'mixed')
        tournament = Tournament.objects.create(name=name, format_type=format_type)
        for pname in player_names:
            Player.objects.create(name=pname, tournament=tournament)

        # Create bracket
        seeding_type = request.POST.get('seeding_type', 'manual')
        randomize = (seeding_type == 'random')
        generate_bracket(tournament, randomize_seeding=randomize)

        return redirect('tournament_detail', tournament_id=tournament.id)

    return render(request, 'tournament/create.html', {
        'min_players': 4,
        'max_players': 32,
    })


def tournament_detail(request, tournament_id):
    """Full bracket view."""
    tournament = get_object_or_404(Tournament, id=tournament_id)
    matches = Match.objects.filter(tournament=tournament).select_related(
        'player1', 'player2', 'winner', 'winner_next_match', 'loser_next_match'
    )

    # Organize matches by bracket side and round
    winners_bracket = {}
    losers_bracket = {}
    grand_final = []

    for match in matches:
        if match.bracket_side == 'winners':
            if match.round_number not in winners_bracket:
                winners_bracket[match.round_number] = []
            winners_bracket[match.round_number].append(match)
        elif match.bracket_side == 'losers':
            if match.round_number not in losers_bracket:
                losers_bracket[match.round_number] = []
            losers_bracket[match.round_number].append(match)
        elif match.bracket_side == 'grand_final':
            grand_final.append(match)

    # Sort matches within each round by position
    for rnd in winners_bracket:
        winners_bracket[rnd].sort(key=lambda m: m.position)
    for rnd in losers_bracket:
        losers_bracket[rnd].sort(key=lambda m: m.position)
    grand_final.sort(key=lambda m: m.round_number)

    # Convert to sorted list of tuples for template
    winners_rounds = sorted(winners_bracket.items())
    losers_rounds = sorted(losers_bracket.items())

    # Find champion
    champion = None
    if tournament.status == 'completed':
        # Find the last completed grand final match
        for gf_match in reversed(grand_final):
            if gf_match.status == 'completed' and gf_match.winner:
                champion = gf_match.winner
                break

    context = {
        'tournament': tournament,
        'winners_rounds': winners_rounds,
        'losers_rounds': losers_rounds,
        'grand_final': grand_final,
        'champion': champion,
    }
    return render(request, 'tournament/detail.html', context)


@require_POST
def submit_result(request, match_id):
    """Submit a match result via AJAX."""
    match = get_object_or_404(Match, id=match_id)

    try:
        data = json.loads(request.body)
        p1_score = int(data.get('player1_score', 0))
        p2_score = int(data.get('player2_score', 0))

        submit_match_result(match, p1_score, p2_score)

        return JsonResponse({
            'success': True,
            'winner': match.winner.name if match.winner else None,
            'tournament_status': match.tournament.status,
        })
    except (ValueError, TypeError) as e:
        return JsonResponse({
            'success': False,
            'error': str(e),
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e),
        }, status=500)


@require_POST
def update_live_score(request, tournament_id, match_id):
    """Update match score for stream without completing the match."""
    match = get_object_or_404(Match, id=match_id)
    try:
        data = json.loads(request.body)
        match.player1_score = int(data.get('player1_score', 0))
        match.player2_score = int(data.get('player2_score', 0))
        match.save()
        return JsonResponse({'status': 'ok'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)


def delete_tournament(request, tournament_id):
    """Delete a tournament."""
    tournament = get_object_or_404(Tournament, id=tournament_id)
    tournament.delete()
    return redirect('index')


def tournament_overlay(request, tournament_id):
    """Display a transparent overlay for OBS."""
    tournament = get_object_or_404(Tournament, id=tournament_id)
    return render(request, 'tournament/overlay.html', {'tournament': tournament})


def set_stream_match(request, tournament_id, match_id):
    """Set a specific match to be displayed on the stream overlay."""
    tournament = get_object_or_404(Tournament, id=tournament_id)
    match = get_object_or_404(Match, id=match_id)
    tournament.active_stream_match = match
    tournament.save()
    return JsonResponse({'status': 'ok', 'match_id': match_id})


def stream_data(request, tournament_id):
    """API endpoint to fetch the current stream match data."""
    tournament = get_object_or_404(Tournament, id=tournament_id)
    match = tournament.active_stream_match
    
    if not match:
        return JsonResponse({'active': False})
    
    return JsonResponse({
        'active': True,
        'p1_name': match.player1.name if match.player1 else "TBD",
        'p2_name': match.player2.name if match.player2 else "TBD",
        'p1_score': match.player1_score if match.player1_score is not None else 0,
        'p2_score': match.player2_score if match.player2_score is not None else 0,
        'format': f"FT{match.max_wins}",
        'round_name': match.match_label, # Corrigido de round_name para match_label
        'is_inverted': tournament.stream_is_inverted
    })


def toggle_stream_invert(request, tournament_id):
    """Toggle the player order inversion for the stream overlay."""
    tournament = get_object_or_404(Tournament, id=tournament_id)
    tournament.stream_is_inverted = not tournament.stream_is_inverted
    tournament.save()
    return JsonResponse({'status': 'ok', 'is_inverted': tournament.stream_is_inverted})
