/* ============================================
   FGC BRACKET — App JavaScript
   ============================================ */

// ---- Criar Torneio: Dynamic Player Inputs ----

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
        // Update remove button visibility
        const rows = grid.querySelectorAll('.player-input-row');
        rows.forEach(row => {
            const removeBtn = row.querySelector('.btn-remove-player');
            if (removeBtn) {
                removeBtn.style.visibility = getPlayerCount() > MIN_PLAYERS ? 'visible' : 'hidden';
            }
        });
        // Update add buttons
        if (addBtn) addBtn.disabled = getPlayerCount() >= MAX_PLAYERS;
        if (add4Btn) add4Btn.disabled = getPlayerCount() + 4 > MAX_PLAYERS;
    }

    function addPlayer() {
        const count = getPlayerCount();
        if (count >= MAX_PLAYERS) return;

        const index = count + 1;
        const row = document.createElement('div');
        row.className = 'player-input-row';
        row.dataset.index = index;
        row.style.animation = 'slideUp 0.3s ease';
        row.innerHTML = `
            <span class="player-number">${index}</span>
            <input type="text" name="player_${index}" class="form-input player-input"
                   placeholder="Nome do Jogador ${index}" required maxlength="100">
            <button type="button" class="btn-remove-player" title="Removerr">✕</button>
        `;

        grid.appendChild(row);
        row.querySelector('.btn-remove-player').addEventListener('click', () => removePlayer(row));
        row.querySelector('input').focus();
        updateCounter();
    }

    function removePlayer(row) {
        if (getPlayerCount() <= MIN_PLAYERS) return;
        row.style.animation = 'fadeIn 0.2s ease reverse';
        setTimeout(() => {
            row.remove();
            renumberPlayers();
            updateCounter();
        }, 150);
    }

    function renumberPlayers() {
        const rows = grid.querySelectorAll('.player-input-row');
        rows.forEach((row, i) => {
            const num = i + 1;
            row.dataset.index = num;
            row.querySelector('.player-number').textContent = num;
            const input = row.querySelector('input');
            input.name = `player_${num}`;
            input.placeholder = `Nome do Jogador ${num}`;
        });
    }

    addBtn.addEventListener('click', addPlayer);

    if (add4Btn) {
        add4Btn.addEventListener('click', () => {
            for (let i = 0; i < 4 && getPlayerCount() < MAX_PLAYERS; i++) {
                addPlayer();
            }
        });
    }

    // Attach remove listeners to existing rows
    grid.querySelectorAll('.btn-remove-player').forEach(btn => {
        btn.addEventListener('click', () => removePlayer(btn.closest('.player-input-row')));
    });

    updateCounter();
}


// ---- Bracket Tabs ----

function initBracketTabs() {
    const tabs = document.querySelectorAll('.bracket-tab');
    if (!tabs.length) return;

    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            // Remover active from all tabs and sections
            tabs.forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.bracket-section').forEach(s => s.classList.remove('active'));

            // Activate clicked tab and its section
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
    document.getElementById('modal-p1-score').value = '0';
    document.getElementById('modal-p2-score').value = '0';
    document.getElementById('modal-error').style.display = 'none';

    // Build score buttons
    buildScoreButtons('p1-score-buttons', 'modal-p1-score', maxWins);
    buildScoreButtons('p2-score-buttons', 'modal-p2-score', maxWins);

    document.getElementById('score-modal').style.display = 'flex';
}

function buildScoreButtons(containerId, hiddenInputId, maxWins) {
    const container = document.getElementById(containerId);
    container.innerHTML = '';

    for (let i = 0; i <= maxWins; i++) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'score-btn' + (i === 0 ? ' selected' : '');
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

    // Client-side validation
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
    submitBtn.innerHTML = '<span class="btn-icon">⏳</span> Enviando...';

    try {
        const response = await fetch(`/match/${currentMatchId}/result/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': CSRF_TOKEN,
            },
            body: JSON.stringify({
                player1_score: p1Score,
                player2_score: p2Score,
            }),
        });

        const data = await response.json();

        if (data.success) {
            closeScoreModal();
            // Reload to show updated bracket
            window.location.reload();
        } else {
            errorEl.textContent = data.error || 'Ocorreu um erro';
            errorEl.style.display = 'block';
        }
    } catch (err) {
        errorEl.textContent = 'Erro de rede. Por favor, tente novamente.';
        errorEl.style.display = 'block';
    } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<span class="btn-icon">✓</span> Confirmar Resultado';
    }
}

// Close modal on overlay click
document.addEventListener('click', (e) => {
    if (e.target.id === 'score-modal') {
        closeScoreModal();
    }
});

// Close modal on Escape key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeScoreModal();
});
