from django.db import models
import math


class Tournament(models.Model):
    STATUS_CHOICES = [
        ('setup', 'Configuração'),
        ('in_progress', 'Em Andamento'),
        ('completed', 'Concluído'),
    ]

    FORMAT_CHOICES = [
        ('mixed', 'Misto (FT2 iniciais, FT3 finais)'),
        ('ft2', 'Tudo FT2'),
        ('ft3', 'Tudo FT3'),
    ]

    name = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='setup')
    format_type = models.CharField(max_length=20, choices=FORMAT_CHOICES, default='mixed')
    active_stream_match = models.ForeignKey('Match', on_delete=models.SET_NULL, null=True, blank=True, related_name='active_in_tournaments')
    stream_is_inverted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-created_at']


class Player(models.Model):
    name = models.CharField(max_length=100)
    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='players')
    seed = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.name} (Seed {self.seed})"

    class Meta:
        ordering = ['seed']


class Match(models.Model):
    BRACKET_CHOICES = [
        ('winners', 'Vencedores'),
        ('losers', 'Perdedores'),
        ('grand_final', 'Grande Final'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('ready', 'Pronto'),
        ('completed', 'Concluído'),
    ]

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='matches')
    bracket_side = models.CharField(max_length=20, choices=BRACKET_CHOICES)
    round_number = models.IntegerField()
    position = models.IntegerField()
    match_label = models.CharField(max_length=100, blank=True, default='')

    player1 = models.ForeignKey(Player, on_delete=models.SET_NULL, null=True, blank=True, related_name='matches_as_p1')
    player2 = models.ForeignKey(Player, on_delete=models.SET_NULL, null=True, blank=True, related_name='matches_as_p2')
    player1_score = models.IntegerField(null=True, blank=True)
    player2_score = models.IntegerField(null=True, blank=True)
    winner = models.ForeignKey(Player, on_delete=models.SET_NULL, null=True, blank=True, related_name='matches_won')

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Navigation links
    winner_next_match = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='feeds_winner_from')
    winner_next_slot = models.CharField(max_length=10, blank=True, default='')  # 'player1' or 'player2'
    loser_next_match = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='feeds_loser_from')
    loser_next_slot = models.CharField(max_length=10, blank=True, default='')

    is_reset = models.BooleanField(default=False)

    def __str__(self):
        p1 = self.player1.name if self.player1 else 'TBD'
        p2 = self.player2.name if self.player2 else 'TBD'
        return f"[{self.get_bracket_side_display()} R{self.round_number}] {p1} vs {p2}"

    @property
    def is_finals(self):
        """Verifica se essa partida é do tipo final (FT3)."""
        if self.bracket_side == 'grand_final':
            return True
        if self.bracket_side == 'winners' and self.winner_next_match and self.winner_next_match.bracket_side == 'grand_final':
            return True  # Winners Final
        if self.bracket_side == 'losers' and self.winner_next_match and self.winner_next_match.bracket_side == 'grand_final':
            return True  # Losers Final
        return False

    @property
    def max_wins(self):
        """FT2 = 2 vitórias, FT3 = 3 vitórias."""
        fmt = self.tournament.format_type
        if fmt == 'ft2': return 2
        if fmt == 'ft3': return 3
        return 3 if self.is_finals else 2

    @property
    def best_of(self):
        fmt = self.tournament.format_type
        if fmt == 'ft2': return 3
        if fmt == 'ft3': return 5
        return 5 if self.is_finals else 3

    @property
    def is_ready(self):
        return self.player1 is not None and self.player2 is not None and self.status != 'completed'

    class Meta:
        ordering = ['bracket_side', 'round_number', 'position']
        verbose_name_plural = 'Matches'
