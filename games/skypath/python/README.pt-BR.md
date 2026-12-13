# SKY PATH — versão Python / Windows

[English](README.md) · **Português**

Um jogo de tiro de voo no estilo River Raid, em vista isométrica. Voe pelo caminho diagonal, troque entre dois andares, reabasteça nos depósitos no andar certo, abata MiGs, mísseis e bombardeiros, e pouse na pista ou no porta-aviões.

## Executar (Windows 10 ou superior)

1. Mantenha os arquivos desta pasta juntos.
2. Abra o PowerShell nesta pasta e execute:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-skypath.ps1
   ```

   Ou clique com o botão direito em `run-skypath.ps1` e escolha **Executar com o PowerShell**.

A primeira execução cria uma pasta `venv` e instala Python 3.12 e pygame. Isso pode levar alguns minutos. As próximas execuções começam na hora.

### Executar manualmente (qualquer sistema com Python 3.10+)

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt     # Windows: venv\Scripts\pip install -r requirements.txt
venv/bin/python skypath.py                   # Windows: venv\Scripts\python skypath.py
```

## Controles

| Tecla | Ação |
|-------|------|
| Esquerda / Direita | Escolher o avião no menu. No jogo, deslizar para a esquerda ou direita. |
| Cima / Baixo | Mudar para o andar alto ou baixo. |
| Espaço | Canhão (segure para atirar). |
| X | Míssil teleguiado (munição limitada). |
| Enter | Começar, ou voltar das telas de fim de jogo e vitória. |
| Esc | Voltar ao menu. |

## Arquivos

- `skypath.py`: o jogo.
- `run-skypath.ps1`: prepara o Python e o pygame e inicia o jogo.
- `requirements.txt`: pygame.
