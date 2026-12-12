# SLIPSTREAM — versão Python / Windows

[English](README.md) · **Português**

Um jogo de corrida isométrico com dez carros, cinco equipes e quatro circuitos: Interlagos, Monza, Suzuka e Silverstone.

## Executar (Windows 10 ou superior)

1. Mantenha os arquivos desta pasta juntos.
2. Abra o PowerShell nesta pasta e execute:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-slipstream.ps1
   ```

   Ou clique com o botão direito em `run-slipstream.ps1` e escolha **Executar com o PowerShell**.

Na primeira execução, o script cria uma pasta `venv` e instala o Python 3.12 e o pygame. Isso pode levar alguns minutos. As próximas execuções começam na hora.

### Executar por conta própria (qualquer sistema com Python 3.10+)

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt     # Windows: venv\Scripts\pip install -r requirements.txt
venv/bin/python slipstream.py                # Windows: venv\Scripts\python slipstream.py
```

## Gerar um único exe

1. Execute `run-slipstream.ps1` uma vez, para que a pasta `venv` exista.
2. Execute:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\build-slipstream-exe.ps1
   ```

3. Copie `dist\SLIPSTREAM.exe` para onde quiser e dê dois cliques nele.

## Controles

| Ação | Teclas |
|------|--------|
| Esterçar | Esquerda / direita, ou A / D |
| Acelerador | Seta para cima, ou W. Soltar o acelerador freia o carro. |
| Menu (durante a corrida) | Esc |
| Escolher no menu | Cima / baixo para mover, esquerda / direita para mudar, Enter para começar |
| Depois da corrida | Enter para o menu, R para correr de novo |

## Arquivos

- `slipstream.py`: o jogo (física, IA, lógica da corrida, desenho, menus).
- `tracks_data.py`: traçados dos circuitos. Edite-os para mudar ou adicionar pistas.
- `run-slipstream.ps1`, `build-slipstream-exe.ps1`, `requirements.txt`: instalação e empacotamento.

## Solução de problemas

- **"a execução de scripts está desabilitada"**: abra o PowerShell com `-ExecutionPolicy Bypass`, como mostrado acima.
- **A janela abre e fecha na hora**: execute `venv\Scripts\python slipstream.py` no PowerShell para ver o erro.
