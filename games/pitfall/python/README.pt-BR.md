# PITFALL REINVENTED — versão Python / Windows

[English](README.md) · **Português**

Uma corrida pela selva em vista isométrica. Chegue ao objetivo de cada uma das três fases, desvie de pedras, árvores, cobras, jaguares e pássaros, pule sobre lagos e rios e atravesse a água balançando em cipós.

## Como executar (Windows 10 ou superior)

1. Mantenha os arquivos desta pasta juntos.
2. Abra o PowerShell nesta pasta e execute:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-pitfall.ps1
   ```

   Ou clique com o botão direito em `run-pitfall.ps1` e escolha **Executar com o PowerShell**.

A primeira execução cria uma pasta `venv` e instala o Python 3.12 e o pygame. Isso pode levar alguns minutos. As próximas execuções começam imediatamente.

### Executar manualmente (qualquer sistema com Python 3.10+)

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt     # Windows: venv\Scripts\pip install -r requirements.txt
venv/bin/python pitfall.py                   # Windows: venv\Scripts\python pitfall.py
```

## Controles

| Tecla | Ação |
|-------|------|
| Esquerda / Direita | Desloca-se pelo caminho da selva. |
| Espaço | Pular. Pressione de novo no ar, ao alcance de um cipó, para agarrá-lo. Pressione Espaço de novo no cipó para soltar. |
| Enter | Começar, ou voltar das telas de fim de jogo e vitória. |
| Esc | Voltar ao menu. |

## Arquivos

- `pitfall.py`: o jogo.
- `run-pitfall.ps1`: prepara o Python e o pygame e inicia o jogo.
- `requirements.txt`: pygame.
