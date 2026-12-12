# EMBERHOLD — versão Python / Windows

[English](README.md) · **Português**

O jogo tem três versões. Cada uma é um único arquivo Python, e o inicializador permite escolher qual rodar.

| Arquivo | Versão |
|---------|--------|
| `emberhold_v1.py` | Primeira versão |
| `emberhold_v2.py` | Seleção de herói, personagens de desenho animado, paredes transparentes |
| `emberhold_v3.py` | Corpos que giram, goblins, múmias, orcs, corredores mais largos (mais recente) |

## Executar (Windows 10 ou superior)

1. Mantenha esta pasta com todos os arquivos juntos (tudo dentro de `python/`).
2. Abra o PowerShell nesta pasta e execute:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-emberhold.ps1
   ```

   Ou clique com o botão direito em `run-emberhold.ps1` e escolha **Executar com o PowerShell**.

3. Digite o número da versão que você quer e pressione Enter.

Na primeira execução, o script cria uma pasta `venv` e instala o Python 3.12 e o pygame. Isso pode levar alguns minutos. As próximas execuções começam na hora.

### Executar por conta própria (qualquer sistema com Python 3.12)

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt     # no Windows: venv\Scripts\pip install -r requirements.txt
venv/bin/python emberhold_v3.py              # no Windows: venv\Scripts\python emberhold_v3.py
```

Use Python 3.10 ou superior. O inicializador usa o 3.12 porque o pygame tem pacotes prontos para essa versão.

## Gerar um único exe

Isto cria `dist\EMBERHOLD.exe`. O arquivo inclui o Python e o pygame, então roda no Windows 10 ou superior (64 bits) sem instalar nada.

1. Execute `run-emberhold.ps1` uma vez, para que a pasta `venv` exista.
2. Execute:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\build-emberhold-exe.ps1
   ```

3. Copie `dist\EMBERHOLD.exe` para onde quiser e dê dois cliques nele.

O script de build empacota o `emberhold_v3.py`. Para empacotar outra versão, troque o nome do arquivo no início de `build-emberhold-exe.ps1`.

## Controles

| Ação | Teclas |
|------|--------|
| Mover | Setas ou WASD |
| Atacar | Espaço ou J |
| Menu de heróis | Esc |
| Escolher herói | Esquerda / direita (ou A / D), Enter ou Espaço para começar |
| Tentar de novo após morrer | R |

## Solução de problemas

- **"a execução de scripts está desabilitada"**: abra o PowerShell com `-ExecutionPolicy Bypass`, como mostrado acima.
- **A instalação das dependências falha**: verifique se há conexão com a internet. O inicializador instala apenas pacotes prontos, então uma falha geralmente significa que a rede bloqueou o download.
- **A janela abre e fecha na hora**: execute `venv\Scripts\python emberhold_v3.py` no PowerShell para ver a mensagem de erro.
