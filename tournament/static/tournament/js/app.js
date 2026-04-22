/* ============================================
   FGC BRACKET — App JavaScript
   ============================================ */

document.addEventListener('DOMContentLoaded', () => {
    initPlayerForm();
    initBracketTabs();
});

function initPlayerForm() {
    const addBtn = document.getElementById('add-player-btn');
    const add4Btn = document.getElementById('add-4-jogadores-btn');
    const grid = document.getElementById('jogadores-grid');
    const counter = document.getElementById('player-count');

    if (!addBtn || !grid) return;

    const MIN_PLAYERS = 4;
    const MAX_PLAYERS = 32;

    function getPlayerCount() {
        return grid.querySelectorAll('.player-input-row').length;
    }

    function updateCounter() {
        if (counter) counter.textContent = getPlayerCount();
        const rows = grid.querySelectorAll('.player-input-row');
        rows.forEach(row => {
            const removeBtn = row.querySelector('.btn-remove-player');
            if (removeBtn) removeBtn.style.visibility = getPlayerCount() > MIN_PLAYERS ? 'visible' : 'hidden';
        });
        if (addBtn) addBtn.disabled = getPlayerCount() >= MAX_PLAYERS;
        if (add4Btn) add4Btn.disabled = getPlayerCount() + 4 > MAX_PLAYERS;
    }

    function addPlayer() {
        const count = getPlayerCount();
        if (count >= MAX_PLAYERS) return;
        const index = count + 1;
        const row = document.createElement('div');
        row.className = 'player-input-row';
        row.innerHTML = `
            <span class="player-number">${index}</span>
            <input type="text" name="player_${index}" class="form-input player-input" placeholder="Nome do Jogador ${index}" required maxlength="100">
            <button type="button" class="btn-remove-player" title="Remover">✕</button>
        `;
        grid.appendChild(row);
        row.querySelector('.btn-remove-player').addEventListener('click', () => {
            row.remove();
            renumberPlayers();
            updateCounter();
        });
        updateCounter();
    }

    function renumberPlayers() {
        grid.querySelectorAll('.player-input-row').forEach((row, i) => {
            const num = i + 1;
            row.querySelector('.player-number').textContent = num;
            row.querySelector('input').name = `player_${num}`;
        });
    }

    if (addBtn) addBtn.addEventListener('click', addPlayer);
    if (add4Btn) add4Btn.addEventListener('click', () => {
        for (let i = 0; i < 4 && getPlayerCount() < MAX_PLAYERS; i++) addPlayer();
    });
    updateCounter();
}

function initBracketTabs() {
    const tabs = document.querySelectorAll('.bracket-tab');
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.bracket-section').forEach(s => s.classList.remove('active'));
            tab.classList.add('active');
            const target = document.getElementById(tab.dataset.target);
            if (target) target.classList.add('active');
        });
    });
}

// ---- Score Modal ----
let currentMatchId = null;
let currentMaxWins = 2;

function openScoreModal(matchId, p1Name, p2Name, bestOf, maxWins) {
    currentMatchId = matchId;
    currentMaxWins = maxWins;
    document.getElementById('modal-p1-name').textContent = p1Name;
    document.getElementById('modal-p2-name').textContent = p2Name;
    document.getElementById('modal-format').textContent = `Formato FT${maxWins}`;
    
    const matchEl = document.getElementById(`match-${matchId}`);
    const p1Current = matchEl ? matchEl.querySelectorAll('.player-score')[0].textContent.trim() : '0';
    const p2Current = matchEl ? matchEl.querySelectorAll('.player-score')[1].textContent.trim() : '0';

    document.getElementById('modal-p1-score').value = p1Current || '0';
    document.getElementById('modal-p2-score').value = p2Current || '0';
    document.getElementById('modal-error').style.display = 'none';

    buildScoreButtons('p1-score-buttons', 'modal-p1-score', maxWins);
    buildScoreButtons('p2-score-buttons', 'modal-p2-score', maxWins);
    document.getElementById('score-modal').style.display = 'flex';
}

function buildScoreButtons(containerId, hiddenInputId, maxWins) {
    const container = document.getElementById(containerId);
    const currentVal = parseInt(document.getElementById(hiddenInputId).value) || 0;
    container.innerHTML = '';
    for (let i = 0; i <= maxWins; i++) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'score-btn' + (i === currentVal ? ' selected' : '');
        btn.textContent = i;
        btn.addEventListener('click', () => {
            container.querySelectorAll('.score-btn').forEach(b => b.classList.remove('selected'));
            btn.classList.add('selected');
            document.getElementById(hiddenInputId).value = i;
        });
        container.appendChild(btn);
    }
}

function closeScoreModal() {
    document.getElementById('score-modal').style.display = 'none';
    currentMatchId = null;
}

async function submitScore() {
    const p1Score = parseInt(document.getElementById('modal-p1-score').value);
    const p2Score = parseInt(document.getElementById('modal-p2-score').value);
    const errorEl = document.getElementById('modal-error');

    if (p1Score === p2Score) {
        errorEl.textContent = 'Os placares não podem terminar empatados!';
        errorEl.style.display = 'block';
        return;
    }
    if (Math.max(p1Score, p2Score) !== currentMaxWins) {
        errorEl.textContent = `O vencedor deve ter exatamente ${currentMaxWins} vitórias!`;
        errorEl.style.display = 'block';
        return;
    }

    const submitBtn = document.getElementById('modal-submit-btn');
    submitBtn.disabled = true;
    submitBtn.innerHTML = '⏳ Enviando...';

    try {
        const response = await fetch(`/match/${currentMatchId}/result/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': window.CSRF_TOKEN },
            body: JSON.stringify({ player1_score: p1Score, player2_score: p2Score }),
        });
        const data = await response.json();
        if (data.success) {
            window.location.reload();
        } else {
            errorEl.textContent = data.error || 'Erro ao salvar';
            errorEl.style.display = 'block';
            submitBtn.disabled = false;
        }
    } catch (err) {
        errorEl.textContent = 'Erro de rede.';
        errorEl.style.display = 'block';
        submitBtn.disabled = false;
    }
}

async function updateLiveScore() {
    if (!currentMatchId) return;
    const p1Score = document.getElementById('modal-p1-score').value;
    const p2Score = document.getElementById('modal-p2-score').value;
    const updateBtn = document.getElementById('modal-update-btn');
    const originalText = updateBtn.innerHTML;

    updateBtn.disabled = true;
    updateBtn.innerHTML = '⏳...';

    try {
        const response = await fetch(`/tournament/${window.tournamentId}/update-score/${currentMatchId}/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': window.CSRF_TOKEN },
            body: JSON.stringify({ player1_score: p1Score, player2_score: p2Score })
        });
        const data = await response.json();
        if (data.status === 'ok') {
            const matchCard = document.getElementById(`match-${currentMatchId}`);
            if (matchCard) {
                const scores = matchCard.querySelectorAll('.player-score');
                if (scores.length >= 2) {
                    scores[0].textContent = p1Score;
                    scores[1].textContent = p2Score;
                }
            }
            updateBtn.innerHTML = '✅ OK!';
            setTimeout(() => {
                updateBtn.innerHTML = originalText;
                updateBtn.disabled = false;
            }, 1000);
        }
    } catch (error) {
        alert("Erro ao atualizar.");
        updateBtn.disabled = false;
    }
}

document.addEventListener('click', (e) => { if (e.target.id === 'score-modal') closeScoreModal(); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeScoreModal(); });
