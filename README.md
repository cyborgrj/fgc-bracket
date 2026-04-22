# FGC Bracket Manager 🏆

Um sistema de gerenciamento de torneios de jogos de luta (FGC) construído com **Django** (Python) e **Vanilla JS**, focado em organização local, velocidade e estética moderna.

## 🌟 Funcionalidades

- **Chaves de Dupla Eliminação (Double Elimination):** Suporte nativo para Winners Bracket, Losers Bracket e Grande Final com possibilidade de Reset.
- **Suporte Flexível de Jogadores:** Funciona perfeitamente com qualquer quantidade de jogadores entre 4 e 32, gerando _Byes_ automaticamente quando necessário.
- **Opções de Formato de Jogo (FT2 / FT3):**
  - **Misto:** Inicia em "First to 2" (FT2) e transita automaticamente para "First to 3" (FT3) nas finais (Final da Winners, Final da Losers, Grande Final).
  - **Tudo FT2 / Tudo FT3:** Possibilidade de forçar o formato global do torneio logo na criação.
- **Interface Dinâmica (Sem recarregamento chato):** Relatório de placares via modal com validação instantânea em JavaScript, limitando inputs inválidos (como placares empatados ou vitórias a mais).
- **Estética Vibrante e Moderna:** Layout responsivo focado na imersão gamer com tema escuro (Dark Mode) acentuado.

## 🛠 Tecnologias Utilizadas

- **Backend:** Python 3.12, Django 6.0.4, SQLite3.
- **Frontend:** HTML5, CSS3 Vanilla (Custom Properties/Vars, Flexbox, Animations), Vanilla JavaScript.
- **Ferramentas:** `fetch` API para envios assíncronos (AJAX), CSRF Protection integrada do Django.

## 🚀 Como Rodar Localmente

Siga os passos abaixo para instalar e rodar o FGC Bracket na sua máquina.

### Pré-requisitos

- Ter o **Python 3.12+** instalado na sua máquina.

### Passo a Passo

1. **Clone o repositório:**

   ```bash
   git clone https://github.com/cyborgrj/fgc-bracket.git
   cd fgc-bracket
   ```

2. **Crie e ative um ambiente virtual:**

   ```bash
   # Criar o ambiente virtual (venv)
   python -m venv .venv

   # Ativar no Windows (PowerShell)
   .\.venv\Scripts\Activate.ps1
   # (No Mac/Linux, use: source .venv/bin/activate)
   ```

3. **Instale as dependências:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Prepare o Banco de Dados:**

   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Inicie o Servidor:**

   ```bash
   python manage.py runserver
   ```

6. **Acesse no navegador:**
   Abra `http://127.0.0.1:8000` e comece a criar o seu torneio!

---

_Desenvolvido com foco na cena de Fighting Games do Brasil, por Eduardo Rossini (CyborgRJ)._ 🎮🔥
